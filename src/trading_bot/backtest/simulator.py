"""Candle-driven execution simulator shared by the backtester and the paper engine.

Timeline for a candle ``t`` of one symbol:

1. Orders queued on candle ``t-1`` fill at the open of ``t`` (slippage, fees, tick rounding).
2. Stops and targets of open positions are checked against the range of ``t``.
3. The position is marked at the close of ``t``; risk limits are updated.
4. The strategy sees candles up to and including ``t`` and may queue an order for ``t+1``.

Steps 1-2 are skipped when the instrument's session calendar says ``t`` is not tradable,
so nothing fills outside e.g. MCX hours; queued orders simply wait for the next session.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import pandas as pd

from trading_bot.backtest.models import Fill, OrderAction, PendingOrder, Position, Trade
from trading_bot.config.loader import Config, ConfigError
from trading_bot.data.schema import timeframe_to_timedelta
from trading_bot.instruments.specs import ContractSpec
from trading_bot.risk.manager import RiskManager, TradeProposal
from trading_bot.strategies.base import Side, Signal, Strategy

logger = logging.getLogger(__name__)

FillListener = Callable[[Fill], None]
BPS = 10_000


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
        self._trail_stop(symbol)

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
        if signal.side is Side.FLAT:
            if position is not None:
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
            sized = self.risk.size_position(equity, entry_estimate, signal.stop, spec)
            quantity = spec.round_quantity(sized * signal.size_hint)
        proposal = TradeProposal(spec.symbol, direction, quantity, entry_estimate, signal.stop)
        decision = self.risk.pre_trade_check(proposal, spec, equity, self._positions_staying_open())
        if not decision.approved:
            return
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
        )
        self._pending.setdefault(spec.symbol, []).append(order)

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
        fill = self._record_fill(spec, timestamp, order.side, order.quantity, price, True, order.reason)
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
        fill = self._record_fill(spec, timestamp, -position.side, position.quantity, price, False, reason)
        gross = (price - position.entry_price) * position.quantity * spec.contract_multiplier * position.side
        self.cash += gross
        fees = position.entry_fee + fill.fee
        tds = position.entry_tds + fill.tds
        charged_tds = tds if self.config.backtest.tds_reduces_equity else 0.0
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
            net_pnl=gross - fees - charged_tds,
            exit_reason=reason,
            strategy=position.strategy,
        )
        self.trades.append(trade)
        del self.positions[spec.symbol]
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
    ) -> Fill:
        notional = spec.notional(quantity, price)
        fee = notional * self.config.backtest.fee_bps / BPS
        tds = notional * spec.tds_bps / BPS if side < 0 else 0.0
        self.cash -= fee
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
            shift = self.config.backtest.slippage_bps / BPS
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
