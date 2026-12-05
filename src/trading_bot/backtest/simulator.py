"""Candle-driven execution simulator shared by the backtester and the paper engine.

Timeline for a candle ``t`` of one symbol:

1. Orders queued on candle ``t-1`` fill at the open of ``t`` (slippage, fees, tick rounding).
2. Stops and targets of open positions are checked against the range of ``t``.
3. Perpetuals accrue funding for ``t``; the position is marked at the close of ``t`` and
   risk limits are updated.
4. The strategy sees candles up to and including ``t`` and may queue an order for ``t+1``.

Steps 1-2 are skipped when the instrument's session calendar says ``t`` is not tradable,
so nothing fills outside e.g. MCX hours; queued orders simply wait for the next session.

Cost model (``docs/research/quant-methodology-gemini.md`` section 1.6): per-venue fees plus
GST, adverse slippage that widens after a high-range candle, funding on perpetuals, 1%
TDS on VDA sells, and an estimated VDA income tax per winning trade for the post-tax
ledger. ``backtest.cost_multiplier`` scales fees and slippage for cost-stress runs.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import pandas as pd

from trading_bot.backtest.models import Fill, OrderAction, PendingOrder, Position, Trade
from trading_bot.config.loader import Config, ConfigError
from trading_bot.data.schema import FUNDING_COLUMN, timeframe_to_timedelta
from trading_bot.instruments.specs import ContractSpec
from trading_bot.risk.manager import RiskManager, TradeProposal
from trading_bot.strategies.base import Side, Signal, Strategy

logger = logging.getLogger(__name__)

FillListener = Callable[[Fill], None]
BPS = 10_000
STRESS_LOOKBACK = 50
EXIT_SIDES: dict[Side, tuple[int, ...]] = {Side.FLAT: (1, -1), Side.EXIT_LONG: (1,), Side.EXIT_SHORT: (-1,)}


class Simulator:
    """Simulated account with next-open fills, fees, slippage and risk checks."""

    def __init__(
        self,
        config: Config,
        strategies: dict[str, Strategy],
        mode: str = "backtest",
        timeframe: str | None = None,
        risk_manager: RiskManager | None = None,
        fill_listeners: tuple[FillListener, ...] = (),
    ) -> None:
        if not strategies:
            raise ConfigError("At least one symbol is required")
        currencies = {config.spec(symbol).quote_currency for symbol in strategies}
        if len(currencies) > 1:
            raise ConfigError(
                f"All symbols in one run must share a quote currency, got {sorted(currencies)}. "
                "Run INR and USD(T) instruments separately."
            )
        self.config = config
        self.strategies = strategies
        self.mode = mode
        self.currency = currencies.pop()
        self.timeframe = timeframe_to_timedelta(timeframe or config.data.timeframe)
        self.starting_equity = config.account.starting_equity
        self.risk = risk_manager or RiskManager(config.risk, self.starting_equity)
        self.cash = self.starting_equity
        self.positions: dict[str, Position] = {}
        self.fills: list[Fill] = []
        self.trades: list[Trade] = []
        self._fill_listeners = fill_listeners
        self._pending: dict[str, list[PendingOrder]] = {}
        self._last_price: dict[str, float] = {}
        self._equity_points: dict[pd.Timestamp, float] = {}
        self._order_count = 0
        self._stressed: dict[str, bool] = {}

    @property
    def equity(self) -> float:
        """Cash plus unrealised PnL of open positions at their last close."""
        return self.cash + sum(self._unrealised(position) for position in self.positions.values())

    def equity_curve(self) -> pd.DataFrame:
        """Mark-to-market equity after each processed candle timestamp."""
        return pd.DataFrame(
            {"timestamp": list(self._equity_points), "equity": list(self._equity_points.values())}
        )

    def pending_orders(self, symbol: str) -> list[PendingOrder]:
        """Orders queued for ``symbol`` that have not filled yet."""
        return list(self._pending.get(symbol, []))

    def on_candle(self, symbol: str, history: pd.DataFrame) -> None:
        """Process the newly closed candle (last row of ``history``) for ``symbol``."""
        candle = history.iloc[-1]
        timestamp: pd.Timestamp = candle["timestamp"]
        spec = self.config.spec(symbol)
        if self.config.calendar(symbol).is_open(timestamp, self.timeframe):
            self._fill_pending(spec, candle)
            self._check_protective_exits(spec, candle)
        self._last_price[symbol] = float(candle["close"])
        self._accrue_funding(spec, candle)
        self._trail_stop(symbol)
        self._apply_time_stop(symbol, timestamp)
        self._stressed[symbol] = self._is_stressed(history)

        equity = self.equity
        self.risk.update(equity, timestamp)
        self._equity_points[timestamp] = equity
        if self.risk.halted and self.config.risk.flatten_on_halt:
            self._queue_flatten(timestamp)

        signal = self.strategies[symbol].on_candle(history)
        self._handle_signal(spec, signal, candle)

    # -- signal handling -------------------------------------------------------------

    def _handle_signal(self, spec: ContractSpec, signal: Signal, candle: pd.Series) -> None:
        symbol = spec.symbol
        if signal.side is Side.HOLD or self._pending.get(symbol):
            return
        timestamp: pd.Timestamp = candle["timestamp"]
        position = self.positions.get(symbol)
        if signal.side in EXIT_SIDES:
            if position is not None and position.side in EXIT_SIDES[signal.side]:
                self._queue_close(position, f"signal exit: {signal.reason}", timestamp)
            return
        direction = 1 if signal.side is Side.BUY else -1
        if position is not None:
            if position.side == direction:
                return
            self._queue_close(position, f"opposite signal: {signal.reason}", timestamp)
        if direction < 0 and not spec.allow_short:
            return
        self._propose_entry(spec, direction, signal, candle)

    def _propose_entry(self, spec: ContractSpec, direction: int, signal: Signal, candle: pd.Series) -> None:
        entry_estimate = float(candle["close"])
        equity = self.equity
        quantity = 0.0
        if signal.stop is not None:
            sized = self.risk.size_position(equity, entry_estimate, signal.stop, spec, self._round_trip_cost_bps(spec))
            quantity = spec.round_quantity(sized * signal.size_hint)
        proposal = TradeProposal(spec.symbol, direction, quantity, entry_estimate, signal.stop, signal.target)
        decision = self.risk.pre_trade_check(
            proposal,
            spec,
            equity,
            self._positions_staying_open(),
            timestamp=candle["timestamp"],
            open_risk=self._open_risk(),
            cluster_risk=self._open_risk(spec.risk_cluster) if spec.risk_cluster else 0.0,
        )
        if not decision.approved:
            return
        self.risk.record_entry(spec.symbol, candle["timestamp"])
        order = PendingOrder(
            symbol=spec.symbol,
            action=OrderAction.OPEN,
            side=direction,
            quantity=quantity,
            reason=signal.reason,
            created_at=candle["timestamp"],
            stop=signal.stop,
            target=signal.target,
            trail_distance=signal.trail_distance,
            max_bars=signal.max_bars,
        )
        self._pending.setdefault(spec.symbol, []).append(order)

    def _open_risk(self, cluster: str | None = None) -> float:
        """Planned loss still at risk in open positions and queued entries (optionally one cluster)."""
        total = 0.0
        for position in self.positions.values():
            spec = self.config.spec(position.symbol)
            if position.stop is not None and (cluster is None or spec.risk_cluster == cluster):
                distance = (position.entry_price - position.stop) * position.side
                total += max(0.0, distance) * position.quantity * spec.contract_multiplier
        for symbol, orders in self._pending.items():
            spec = self.config.spec(symbol)
            if cluster is not None and spec.risk_cluster != cluster:
                continue
            for order in orders:
                if order.action is OrderAction.OPEN and order.stop is not None:
                    distance = abs(self._last_price[symbol] - order.stop)
                    total += distance * order.quantity * spec.contract_multiplier
        return total

    def _round_trip_cost_bps(self, spec: ContractSpec) -> float:
        """Expected entry + exit cost in bps of notional (fees with GST, slippage, TDS on the sell leg)."""
        fee_with_gst = self._fee_bps(spec) * (1 + self.config.backtest.gst_pct_on_fees / 100)
        return 2 * (fee_with_gst + self._slippage_bps(spec, stressed=False)) + spec.tds_bps

    def _fee_bps(self, spec: ContractSpec) -> float:
        base = spec.fee_bps if spec.fee_bps is not None else self.config.backtest.fee_bps
        return base * self.config.backtest.cost_multiplier

    def _slippage_bps(self, spec: ContractSpec, stressed: bool) -> float:
        base = spec.slippage_bps if spec.slippage_bps is not None else self.config.backtest.slippage_bps
        stress = self.config.backtest.stress_slippage_mult if stressed else 1.0
        return base * self.config.backtest.cost_multiplier * stress

    def _is_stressed(self, history: pd.DataFrame) -> bool:
        """True when the just-closed candle's range exceeds a multiple of the recent median range."""
        ranges = (history["high"] - history["low"]).tail(STRESS_LOOKBACK + 1)
        if len(ranges) <= STRESS_LOOKBACK:
            return False
        median = float(ranges.iloc[:-1].median())
        return median > 0 and float(ranges.iloc[-1]) > self.config.backtest.stress_range_ratio * median

    def _positions_staying_open(self) -> int:
        closing = sum(
            1 for orders in self._pending.values() for order in orders if order.action is OrderAction.CLOSE
        )
        return len(self.positions) - closing

    def _queue_close(self, position: Position, reason: str, timestamp: pd.Timestamp) -> None:
        order = PendingOrder(position.symbol, OrderAction.CLOSE, -position.side, position.quantity, reason, timestamp)
        self._pending.setdefault(position.symbol, []).append(order)

    def _queue_flatten(self, timestamp: pd.Timestamp) -> None:
        for symbol, position in self.positions.items():
            orders = self._pending.get(symbol, [])
            if not any(order.action is OrderAction.CLOSE for order in orders):
                self._pending[symbol] = []
                self._queue_close(position, f"risk halt: {self.risk.halt_reason}", timestamp)

    # -- fills -------------------------------------------------------------------------

    def _fill_pending(self, spec: ContractSpec, candle: pd.Series) -> None:
        for order in self._pending.pop(spec.symbol, []):
            position = self.positions.get(spec.symbol)
            if order.action is OrderAction.CLOSE:
                if position is not None:
                    self._close(spec, position, float(candle["open"]), candle["timestamp"], order.reason, True)
            elif position is None:
                self._open(spec, order, candle)

    def _open(self, spec: ContractSpec, order: PendingOrder, candle: pd.Series) -> None:
        open_price = float(candle["open"])
        timestamp: pd.Timestamp = candle["timestamp"]
        cancel_reason = ""
        if self.risk.kill_switch.is_active():
            cancel_reason = "kill switch active"
        elif self.risk.halted:
            cancel_reason = "trading halted"
        elif order.stop is not None and (open_price - order.stop) * order.side <= 0:
            cancel_reason = "open gapped through the stop"
        if cancel_reason:
            logger.warning(
                "entry cancelled before fill",
                extra={"event": "order_cancelled", "symbol": spec.symbol, "reason": cancel_reason},
            )
            return
        price = self._execution_price(spec, open_price, buying=order.side > 0, slippage=True)
        fill = self._record_fill(spec, timestamp, order.side, order.quantity, price, True, order.reason, open_price)
        self.positions[spec.symbol] = Position(
            symbol=spec.symbol,
            side=order.side,
            quantity=order.quantity,
            entry_price=price,
            entry_time=timestamp,
            entry_fee=fill.fee,
            entry_tds=fill.tds,
            stop=order.stop,
            target=order.target,
            trail_distance=order.trail_distance,
            strategy=fill.strategy,
            entry_gst=fill.gst,
            entry_slippage=fill.slippage,
            max_bars=order.max_bars,
            initial_risk=(
                (price - order.stop) * order.side * order.quantity * spec.contract_multiplier
                if order.stop is not None
                else 0.0
            ),
        )

    def _close(
        self,
        spec: ContractSpec,
        position: Position,
        raw_price: float,
        timestamp: pd.Timestamp,
        reason: str,
        slippage: bool,
    ) -> None:
        price = self._execution_price(spec, raw_price, buying=position.side < 0, slippage=slippage)
        fill = self._record_fill(spec, timestamp, -position.side, position.quantity, price, False, reason, raw_price)
        gross = (price - position.entry_price) * position.quantity * spec.contract_multiplier * position.side
        self.cash += gross
        fees = position.entry_fee + fill.fee
        gst = position.entry_gst + fill.gst
        tds = position.entry_tds + fill.tds
        charged_tds = tds if self.config.backtest.tds_reduces_equity else 0.0
        before_tax = gross - fees - gst - position.funding
        estimated_tax = max(0.0, gross) * self.config.backtest.vda_tax_rate_pct / 100 if spec.is_vda else 0.0
        trade = Trade(
            symbol=spec.symbol,
            side="LONG" if position.side > 0 else "SHORT",
            quantity=position.quantity,
            entry_time=position.entry_time,
            entry_price=position.entry_price,
            exit_time=timestamp,
            exit_price=price,
            gross_pnl=gross,
            fees=fees,
            tds=tds,
            net_pnl=before_tax - charged_tds,
            exit_reason=reason,
            strategy=position.strategy,
            gst=gst,
            funding=position.funding,
            slippage=position.entry_slippage + fill.slippage,
            initial_risk=position.initial_risk,
            estimated_tax=estimated_tax,
            post_tax_pnl=before_tax - estimated_tax,
        )
        self.trades.append(trade)
        del self.positions[spec.symbol]
        self.risk.record_trade(trade.net_pnl, trade.initial_risk, timestamp)
        logger.info(
            "position closed",
            extra={
                "event": "trade_closed",
                "symbol": spec.symbol,
                "side": trade.side,
                "net_pnl": round(trade.net_pnl, 2),
                "reason": reason,
            },
        )

    def _record_fill(
        self,
        spec: ContractSpec,
        timestamp: pd.Timestamp,
        side: int,
        quantity: float,
        price: float,
        is_entry: bool,
        reason: str,
        raw_price: float,
    ) -> Fill:
        notional = spec.notional(quantity, price)
        fee = notional * self._fee_bps(spec) / BPS
        gst = fee * self.config.backtest.gst_pct_on_fees / 100
        tds = notional * spec.tds_bps / BPS if side < 0 else 0.0
        self.cash -= fee + gst
        if self.config.backtest.tds_reduces_equity:
            self.cash -= tds
        self._order_count += 1
        fill = Fill(
            order_id=f"{self.mode}-{self._order_count:06d}",
            timestamp=timestamp,
            symbol=spec.symbol,
            side="BUY" if side > 0 else "SELL",
            quantity=quantity,
            price=price,
            fee=fee,
            tds=tds,
            is_entry=is_entry,
            reason=reason,
            strategy=self.strategies[spec.symbol].name,
            mode=self.mode,
            gst=gst,
            slippage=spec.notional(quantity, abs(price - raw_price)),
        )
        self.fills.append(fill)
        logger.info(
            "order filled",
            extra={
                "event": "fill",
                "order_id": fill.order_id,
                "symbol": spec.symbol,
                "side": fill.side,
                "quantity": quantity,
                "price": price,
                "fee": round(fee, 4),
                "tds": round(tds, 4),
                "reason": reason,
            },
        )
        for listener in self._fill_listeners:
            listener(fill)
        return fill

    def _execution_price(self, spec: ContractSpec, raw_price: float, buying: bool, slippage: bool) -> float:
        """Apply adverse slippage, then round to the tick grid against the trader."""
        if slippage:
            shift = self._slippage_bps(spec, self._stressed.get(spec.symbol, False)) / BPS
            raw_price *= 1 + shift if buying else 1 - shift
        return spec.round_price(raw_price, adverse_for_buy=buying)

    # -- position maintenance ----------------------------------------------------------

    def _check_protective_exits(self, spec: ContractSpec, candle: pd.Series) -> None:
        """Exit on stop or target. If both trade in one candle the stop is assumed first."""
        position = self.positions.get(spec.symbol)
        if position is None:
            return
        open_price, high, low = float(candle["open"]), float(candle["high"]), float(candle["low"])
        timestamp: pd.Timestamp = candle["timestamp"]
        long = position.side > 0
        if position.stop is not None and (low <= position.stop if long else high >= position.stop):
            gapped = min(open_price, position.stop) if long else max(open_price, position.stop)
            self._close(spec, position, gapped, timestamp, "stop-loss", True)
        elif position.target is not None and (high >= position.target if long else low <= position.target):
            limit = max(open_price, position.target) if long else min(open_price, position.target)
            self._close(spec, position, limit, timestamp, "target", False)

    def _accrue_funding(self, spec: ContractSpec, candle: pd.Series) -> None:
        """Charge (or credit) perpetual funding for the candle: longs pay a positive rate."""
        position = self.positions.get(spec.symbol)
        if position is None or not spec.is_perpetual:
            return
        rate_pct = float(candle.get(FUNDING_COLUMN, spec.default_funding_rate_pct))
        intervals = self.timeframe / pd.Timedelta(hours=spec.funding_interval_hours)
        notional = spec.notional(position.quantity, float(candle["close"]))
        payment = position.side * notional * rate_pct / 100 * intervals
        position.funding += payment
        self.cash -= payment

    def _apply_time_stop(self, symbol: str, timestamp: pd.Timestamp) -> None:
        """Count the candle towards the position's time stop and queue an exit when it expires."""
        position = self.positions.get(symbol)
        if position is None or position.max_bars is None:
            return
        position.bars_held += 1
        if position.bars_held >= position.max_bars and not self._pending.get(symbol):
            self._queue_close(position, f"time stop: {position.max_bars} candles", timestamp)

    def _trail_stop(self, symbol: str) -> None:
        """Ratchet the trailing stop using the just-closed candle; it applies from the next one."""
        position = self.positions.get(symbol)
        if position is None or position.trail_distance is None or position.stop is None:
            return
        candidate = self._last_price[symbol] - position.side * position.trail_distance
        position.stop = max(position.stop, candidate) if position.side > 0 else min(position.stop, candidate)

    def _unrealised(self, position: Position) -> float:
        spec = self.config.spec(position.symbol)
        last = self._last_price.get(position.symbol, position.entry_price)
        return (last - position.entry_price) * position.quantity * spec.contract_multiplier * position.side
