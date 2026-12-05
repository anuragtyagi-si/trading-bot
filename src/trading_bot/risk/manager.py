"""Risk manager: ATR-stop position sizing, pre-trade checks and circuit breakers.

Sizing is a function of current equity and stop distance, and can only be scaled *down*
(drawdown ladder, fractional-Kelly ceiling, strategy size hint). Nothing here scales size
up after a loss: there is no martingale, averaging down or loss-doubling.

The behavioural limits (trade-frequency caps, minimum spacing, loss-streak cooldown,
daily and weekly stops) turn trader-psychology failure modes into hard rules; see
``docs/research/risk-architecture-chatgpt.md`` sections 1.7, 4 and 6.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import date
from statistics import fmean
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from trading_bot.config.loader import RiskConfig
from trading_bot.instruments.specs import ContractSpec

logger = logging.getLogger(__name__)

KILL_SWITCH_ENV = "TRADING_BOT_KILL"
_TRUTHY = {"1", "true", "yes", "on"}
_TOLERANCE = 1e-9
BPS = 10_000


class KillSwitch:
    """File- or flag-based kill switch.

    Active when the configured file exists, when ``TRADING_BOT_KILL`` is truthy, or after
    :meth:`engage` has been called in-process.
    """

    def __init__(self, file_path: str | Path | None = None) -> None:
        self.file_path = Path(file_path) if file_path else None
        self._engaged = False

    def engage(self) -> None:
        """Activate the switch for the lifetime of this process."""
        self._engaged = True

    def is_active(self) -> bool:
        """Return True if any kill-switch source is set."""
        if self._engaged:
            return True
        if os.environ.get(KILL_SWITCH_ENV, "").strip().lower() in _TRUTHY:
            return True
        return self.file_path is not None and self.file_path.exists()


@dataclass(frozen=True)
class TradeProposal:
    """A new entry submitted for approval. ``side`` is +1 for long and -1 for short."""

    symbol: str
    side: int
    quantity: float
    entry_price: float
    stop_price: float | None
    target_price: float | None = None


@dataclass(frozen=True)
class RiskDecision:
    """Outcome of a pre-trade check."""

    approved: bool
    reason: str


class RiskManager:
    """Sizes positions and vetoes entries that breach any limit.

    Exits are never blocked: limits only stop new risk from being added.
    """

    def __init__(self, config: RiskConfig, starting_equity: float, kill_switch: KillSwitch | None = None) -> None:
        self.config = config
        self.kill_switch = kill_switch or KillSwitch(config.kill_switch_file)
        self._timezone = ZoneInfo(config.timezone)
        self._equity = starting_equity
        self._peak_equity = starting_equity
        self._day: date | None = None
        self._day_start_equity = starting_equity
        self._daily_limit_hit = False
        self._week: tuple[int, int] | None = None
        self._week_start_equity = starting_equity
        self._weekly_limit_hit = False
        self._halted = False
        self._halt_reason = ""
        self._entries_today: list[str] = []
        self._last_entry_time: pd.Timestamp | None = None
        self._consecutive_losses = 0
        self._cooldown_until: pd.Timestamp | None = None
        self._r_multiples: list[float] = []

    @property
    def halted(self) -> bool:
        """True once the hard drawdown circuit breaker has tripped."""
        return self._halted

    @property
    def halt_reason(self) -> str:
        """Why trading was halted (empty when not halted)."""
        return self._halt_reason

    @property
    def daily_limit_hit(self) -> bool:
        """True while the daily-loss limit blocks new entries."""
        return self._daily_limit_hit

    @property
    def weekly_limit_hit(self) -> bool:
        """True while the weekly-loss limit blocks new entries."""
        return self._weekly_limit_hit

    @property
    def drawdown_pct(self) -> float:
        """Current drawdown from peak equity, in percent."""
        return 100 * (self._peak_equity - self._equity) / self._peak_equity

    def reset_halt(self) -> None:
        """Manually clear the drawdown halt and restart drawdown tracking from current equity."""
        self._halted = False
        self._halt_reason = ""
        self._peak_equity = self._equity

    def update(self, equity: float, timestamp: pd.Timestamp) -> None:
        """Record mark-to-market ``equity`` at ``timestamp`` and trip breakers if breached."""
        self._equity = equity
        local = timestamp.tz_convert(self._timezone)
        local_day = local.date()
        if local_day != self._day:
            self._day = local_day
            self._day_start_equity = equity
            self._daily_limit_hit = False
            self._entries_today = []
        week = tuple(local.isocalendar()[:2])
        if week != self._week:
            self._week = week
            self._week_start_equity = equity
            self._weekly_limit_hit = False
        self._peak_equity = max(self._peak_equity, equity)

        daily_loss_pct = 100 * (self._day_start_equity - equity) / self._day_start_equity
        if not self._daily_limit_hit and daily_loss_pct >= self.config.max_daily_loss_pct - _TOLERANCE:
            self._daily_limit_hit = True
            logger.warning(
                "daily loss limit hit; new entries blocked until next day",
                extra={"event": "risk_daily_loss", "daily_loss_pct": round(daily_loss_pct, 4), "day": str(local_day)},
            )
        weekly_loss_pct = 100 * (self._week_start_equity - equity) / self._week_start_equity
        weekly_limit = self.config.max_weekly_loss_pct
        if weekly_limit > 0 and not self._weekly_limit_hit and weekly_loss_pct >= weekly_limit - _TOLERANCE:
            self._weekly_limit_hit = True
            logger.warning(
                "weekly loss limit hit; new entries blocked until next week",
                extra={"event": "risk_weekly_loss", "weekly_loss_pct": round(weekly_loss_pct, 4)},
            )
        if not self._halted and self.drawdown_pct >= self.config.max_drawdown_pct - _TOLERANCE:
            self._halted = True
            self._halt_reason = (
                f"max drawdown breached: {self.drawdown_pct:.2f}% >= {self.config.max_drawdown_pct:.2f}%"
            )
            logger.error("drawdown circuit breaker tripped; trading halted", extra={"event": "risk_halt"})

    def record_entry(self, symbol: str, timestamp: pd.Timestamp) -> None:
        """Count an approved entry towards the trade-frequency limits."""
        self._entries_today.append(symbol)
        self._last_entry_time = timestamp

    def record_trade(self, net_pnl: float, initial_risk: float, timestamp: pd.Timestamp) -> None:
        """Feed a closed trade into the loss-streak cooldown and the Kelly estimate."""
        if initial_risk > 0:
            self._r_multiples.append(net_pnl / initial_risk)
        if net_pnl >= 0:
            self._consecutive_losses = 0
            return
        self._consecutive_losses += 1
        streak = self.config.cooldown_consecutive_losses
        if streak > 0 and self._consecutive_losses >= streak:
            self._cooldown_until = timestamp + pd.Timedelta(minutes=self.config.cooldown_minutes)
            self._consecutive_losses = 0
            logger.warning(
                "loss-streak cooldown started",
                extra={"event": "risk_cooldown", "losses": streak, "until": str(self._cooldown_until)},
            )

    def drawdown_multiplier(self) -> float:
        """Risk scale from the staged drawdown response (1.0 when no step is reached)."""
        multiplier = 1.0
        for step in self.config.drawdown_response:
            if self.drawdown_pct >= step.drawdown_pct - _TOLERANCE:
                multiplier = step.risk_multiplier
        return multiplier

    def kelly_cap_pct(self) -> float | None:
        """Fractional-Kelly ceiling on per-trade risk in percent of equity, or None if unknown.

        Uses realised R multiples: ``f* = p - (1 - p) / b`` with win rate ``p`` and payoff
        ratio ``b``. The ceiling is ``kelly_fraction * f*``; it is 0 when the measured edge
        is not positive, and None until ``kelly_min_trades`` trades have closed.
        """
        if self.config.kelly_fraction <= 0 or len(self._r_multiples) < max(1, self.config.kelly_min_trades):
            return None
        wins = [r for r in self._r_multiples if r > 0]
        losses = [-r for r in self._r_multiples if r < 0]
        if not wins:
            return 0.0
        if not losses:
            return None
        win_rate = len(wins) / len(self._r_multiples)
        payoff = fmean(wins) / fmean(losses)
        return max(0.0, 100 * self.config.kelly_fraction * (win_rate - (1 - win_rate) / payoff))

    def risk_budget_pct(self) -> float:
        """Per-trade risk in percent after the drawdown ladder and the Kelly ceiling."""
        budget = self.config.risk_per_trade_pct * self.drawdown_multiplier()
        kelly_cap = self.kelly_cap_pct()
        return budget if kelly_cap is None else min(budget, kelly_cap)

    def leverage_cap(self, spec: ContractSpec) -> float:
        """Maximum notional/equity ratio for ``spec`` (instrument override, else global)."""
        return spec.max_leverage if spec.max_leverage is not None else self.config.max_leverage

    def size_position(
        self, equity: float, entry_price: float, stop_price: float, spec: ContractSpec, cost_bps: float = 0.0
    ) -> float:
        """Return the quantity that risks the current risk budget down to the stop.

        ``quantity = equity * risk% / (loss per unit * multiplier)`` where the loss per unit
        is the stop distance plus, when ``include_costs_in_risk`` is set, the round-trip
        cost ``entry_price * cost_bps / 10000``. The result is capped by the leverage limit
        and rounded down to the quantity step; 0 when the stop distance is not positive or
        the result is below the minimum quantity.
        """
        stop_distance = abs(entry_price - stop_price)
        if equity <= 0 or entry_price <= 0 or stop_distance <= 0:
            return 0.0
        loss_per_unit = stop_distance
        if self.config.include_costs_in_risk:
            loss_per_unit += entry_price * cost_bps / BPS
        risk_budget = equity * self.risk_budget_pct() / 100
        quantity = risk_budget / (loss_per_unit * spec.contract_multiplier)
        max_quantity = equity * self.leverage_cap(spec) / (entry_price * spec.contract_multiplier)
        quantity = spec.round_quantity(min(quantity, max_quantity))
        return quantity if quantity >= spec.min_qty else 0.0

    def pre_trade_check(
        self,
        proposal: TradeProposal,
        spec: ContractSpec,
        equity: float,
        open_positions: int,
        timestamp: pd.Timestamp | None = None,
        open_risk: float = 0.0,
        cluster_risk: float = 0.0,
    ) -> RiskDecision:
        """Approve or reject a new entry, returning the first violated rule as the reason.

        ``open_risk`` and ``cluster_risk`` are the planned loss (in currency) still at risk
        in all open positions and in those sharing ``spec.risk_cluster``. Time-based rules
        are skipped when ``timestamp`` is None.
        """
        decision = self._evaluate(proposal, spec, equity, open_positions, timestamp, open_risk, cluster_risk)
        logger.info(
            "pre-trade check %s",
            "approved" if decision.approved else "rejected",
            extra={
                "event": "risk_check",
                "symbol": proposal.symbol,
                "side": "long" if proposal.side > 0 else "short",
                "quantity": proposal.quantity,
                "approved": decision.approved,
                "reason": decision.reason,
            },
        )
        return decision

    def _evaluate(
        self,
        proposal: TradeProposal,
        spec: ContractSpec,
        equity: float,
        open_positions: int,
        timestamp: pd.Timestamp | None,
        open_risk: float,
        cluster_risk: float,
    ) -> RiskDecision:
        config = self.config
        if self.kill_switch.is_active():
            return RiskDecision(False, "kill switch active")
        if self._halted:
            return RiskDecision(False, f"trading halted: {self._halt_reason}")
        stop_new = config.stop_new_trades_drawdown_pct
        if stop_new > 0 and self.drawdown_pct >= stop_new - _TOLERANCE:
            return RiskDecision(False, f"drawdown {self.drawdown_pct:.2f}% >= {stop_new:g}%: no new positions")
        if self._daily_limit_hit:
            return RiskDecision(False, f"daily loss limit of {config.max_daily_loss_pct:g}% reached")
        if self._weekly_limit_hit:
            return RiskDecision(False, f"weekly loss limit of {config.max_weekly_loss_pct:g}% reached")
        if self.kelly_cap_pct() == 0:
            return RiskDecision(False, "fractional-Kelly ceiling is zero: realised edge is not positive")
        frequency = self._frequency_violation(proposal.symbol, timestamp)
        if frequency:
            return RiskDecision(False, frequency)
        if open_positions >= config.max_concurrent_positions:
            return RiskDecision(False, f"max concurrent positions ({config.max_concurrent_positions}) reached")
        if proposal.side < 0 and not spec.allow_short:
            return RiskDecision(False, f"short selling not allowed for {spec.symbol}")
        if proposal.stop_price is None:
            return RiskDecision(False, "no stop-loss supplied")
        if proposal.quantity < spec.min_qty:
            return RiskDecision(False, f"quantity below minimum ({spec.min_qty:g}) for the risk budget")
        stop_distance = (proposal.entry_price - proposal.stop_price) * proposal.side
        if stop_distance <= 0:
            return RiskDecision(False, "stop-loss is on the wrong side of the entry price")
        if proposal.target_price is not None and config.min_reward_to_risk > 0:
            reward = (proposal.target_price - proposal.entry_price) * proposal.side
            if reward < config.min_reward_to_risk * stop_distance - _TOLERANCE:
                return RiskDecision(
                    False, f"reward-to-risk {reward / stop_distance:.2f} below minimum {config.min_reward_to_risk:g}"
                )
        trade_risk = proposal.quantity * stop_distance * spec.contract_multiplier
        risk_pct = 100 * trade_risk / equity
        if risk_pct > config.max_risk_per_trade_pct + _TOLERANCE:
            return RiskDecision(
                False, f"trade risk {risk_pct:.2f}% exceeds per-trade cap {config.max_risk_per_trade_pct:g}%"
            )
        aggregate_pct = 100 * (open_risk + trade_risk) / equity
        if config.max_aggregate_open_risk_pct > 0 and aggregate_pct > config.max_aggregate_open_risk_pct + _TOLERANCE:
            return RiskDecision(
                False,
                f"aggregate open risk {aggregate_pct:.2f}% would exceed {config.max_aggregate_open_risk_pct:g}%",
            )
        cluster_pct = 100 * (cluster_risk + trade_risk) / equity
        if spec.risk_cluster and config.max_cluster_risk_pct > 0 and cluster_pct > config.max_cluster_risk_pct + _TOLERANCE:
            return RiskDecision(
                False,
                f"'{spec.risk_cluster}' cluster risk {cluster_pct:.2f}% would exceed {config.max_cluster_risk_pct:g}%",
            )
        leverage = spec.notional(proposal.quantity, proposal.entry_price) / equity
        if leverage > self.leverage_cap(spec) + _TOLERANCE:
            return RiskDecision(False, f"notional {leverage:.2f}x equity exceeds leverage cap")
        return RiskDecision(True, "within limits")

    def _frequency_violation(self, symbol: str, timestamp: pd.Timestamp | None) -> str:
        """Return the overtrading / revenge-trading rule that blocks an entry, if any."""
        config = self.config
        if 0 < config.max_trades_per_day <= len(self._entries_today):
            return f"max trades per day ({config.max_trades_per_day}) reached"
        if 0 < config.max_trades_per_instrument_per_day <= self._entries_today.count(symbol):
            return f"max trades per instrument per day ({config.max_trades_per_instrument_per_day}) reached"
        if timestamp is None:
            return ""
        if self._cooldown_until is not None and timestamp < self._cooldown_until:
            return f"cooldown after consecutive losses until {self._cooldown_until:%Y-%m-%d %H:%M} UTC"
        if self._last_entry_time is not None and config.min_minutes_between_trades > 0:
            elapsed = (timestamp - self._last_entry_time).total_seconds() / 60
            if elapsed < config.min_minutes_between_trades:
                return f"only {elapsed:.0f} min since the last entry (minimum {config.min_minutes_between_trades:g})"
        return ""
