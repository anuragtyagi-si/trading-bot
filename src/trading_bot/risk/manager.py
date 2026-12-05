"""Risk manager: ATR-stop position sizing, pre-trade checks and circuit breakers.

Sizing is strictly a function of current equity and stop distance. Nothing here scales
size up after a loss: there is no martingale, averaging down or loss-doubling.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from trading_bot.config.loader import RiskConfig
from trading_bot.instruments.specs import ContractSpec

logger = logging.getLogger(__name__)

KILL_SWITCH_ENV = "TRADING_BOT_KILL"
_TRUTHY = {"1", "true", "yes", "on"}
_TOLERANCE = 1e-9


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
        self._halted = False
        self._halt_reason = ""

    @property
    def halted(self) -> bool:
        """True once the drawdown circuit breaker has tripped."""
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
        local_day = timestamp.tz_convert(self._timezone).date()
        if local_day != self._day:
            self._day = local_day
            self._day_start_equity = equity
            self._daily_limit_hit = False
        self._peak_equity = max(self._peak_equity, equity)

        daily_loss_pct = 100 * (self._day_start_equity - equity) / self._day_start_equity
        if not self._daily_limit_hit and daily_loss_pct >= self.config.max_daily_loss_pct - _TOLERANCE:
            self._daily_limit_hit = True
            logger.warning(
                "daily loss limit hit; new entries blocked until next day",
                extra={"event": "risk_daily_loss", "daily_loss_pct": round(daily_loss_pct, 4), "day": str(local_day)},
            )
        if not self._halted and self.drawdown_pct >= self.config.max_drawdown_pct - _TOLERANCE:
            self._halted = True
            self._halt_reason = (
                f"max drawdown breached: {self.drawdown_pct:.2f}% >= {self.config.max_drawdown_pct:.2f}%"
            )
            logger.error("drawdown circuit breaker tripped; trading halted", extra={"event": "risk_halt"})

    def leverage_cap(self, spec: ContractSpec) -> float:
        """Maximum notional/equity ratio for ``spec`` (instrument override, else global)."""
        return spec.max_leverage if spec.max_leverage is not None else self.config.max_leverage

    def size_position(self, equity: float, entry_price: float, stop_price: float, spec: ContractSpec) -> float:
        """Return the quantity that risks ``risk_per_trade_pct`` of equity down to the stop.

        ``quantity = equity * risk% / (|entry - stop| * multiplier)``, capped by the
        leverage limit and rounded down to the instrument's quantity step. Returns 0 when
        the stop distance is not positive or the result is below the minimum quantity.
        """
        stop_distance = abs(entry_price - stop_price)
        if equity <= 0 or entry_price <= 0 or stop_distance <= 0:
            return 0.0
        risk_budget = equity * self.config.risk_per_trade_pct / 100
        quantity = risk_budget / (stop_distance * spec.contract_multiplier)
        max_quantity = equity * self.leverage_cap(spec) / (entry_price * spec.contract_multiplier)
        quantity = spec.round_quantity(min(quantity, max_quantity))
        return quantity if quantity >= spec.min_qty else 0.0

    def pre_trade_check(
        self,
        proposal: TradeProposal,
        spec: ContractSpec,
        equity: float,
        open_positions: int,
    ) -> RiskDecision:
        """Approve or reject a new entry, returning the first violated rule as the reason."""
        decision = self._evaluate(proposal, spec, equity, open_positions)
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
        self, proposal: TradeProposal, spec: ContractSpec, equity: float, open_positions: int
    ) -> RiskDecision:
        if self.kill_switch.is_active():
            return RiskDecision(False, "kill switch active")
        if self._halted:
            return RiskDecision(False, f"trading halted: {self._halt_reason}")
        if self._daily_limit_hit:
            return RiskDecision(False, f"daily loss limit of {self.config.max_daily_loss_pct:g}% reached")
        if open_positions >= self.config.max_concurrent_positions:
            return RiskDecision(False, f"max concurrent positions ({self.config.max_concurrent_positions}) reached")
        if proposal.side < 0 and not spec.allow_short:
            return RiskDecision(False, f"short selling not allowed for {spec.symbol}")
        if proposal.stop_price is None:
            return RiskDecision(False, "no stop-loss supplied")
        if proposal.quantity < spec.min_qty:
            return RiskDecision(False, f"quantity below minimum ({spec.min_qty:g}) for the risk budget")
        stop_distance = (proposal.entry_price - proposal.stop_price) * proposal.side
        if stop_distance <= 0:
            return RiskDecision(False, "stop-loss is on the wrong side of the entry price")
        risk_pct = 100 * proposal.quantity * stop_distance * spec.contract_multiplier / equity
        if risk_pct > self.config.max_risk_per_trade_pct + _TOLERANCE:
            return RiskDecision(
                False, f"trade risk {risk_pct:.2f}% exceeds per-trade cap {self.config.max_risk_per_trade_pct:g}%"
            )
        leverage = spec.notional(proposal.quantity, proposal.entry_price) / equity
        if leverage > self.leverage_cap(spec) + _TOLERANCE:
            return RiskDecision(False, f"notional {leverage:.2f}x equity exceeds leverage cap")
        return RiskDecision(True, "within limits")
