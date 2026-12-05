"""S1: dual-timeframe time-series momentum (TSMOM) trend strategy."""

from __future__ import annotations

from typing import Any

import pandas as pd

from trading_bot.data.schema import resample_closed
from trading_bot.strategies.base import HOLD, Side, Signal, Strategy
from trading_bot.strategies.indicators import atr, ema, sma
from trading_bot.strategies.regime import Regime, RegimeFilter


class TsmomTrendStrategy(Strategy):
    """Trade in the direction of the instrument's own trailing return.

    Signal timeframe (``signal_timeframe``, daily by default, completed bars only): the
    bias is long when the ``lookback``-bar return is positive and the close is above its
    ``ma_period`` average, short when both are mirrored, otherwise flat.

    Entry timeframe (the candles the engine feeds): an entry fires on the candle where
    the bias and the entry trigger first agree; the trigger is the close being on the
    bias side of ``EMA(entry_ema_period)``. With ``regime_filter`` on, entries are taken
    only in a ``TREND`` regime. The stop sits ``atr_stop_mult`` ATRs away and trails at
    ``atr_trail_mult`` ATRs. Losing the bias exits the position.

    Hypothesis only: the published effect is at monthly horizons (Moskowitz, Ooi and
    Pedersen 2012); shorter horizons must earn their place in walk-forward tests.
    """

    name = "tsmom_trend"

    def __init__(
        self,
        signal_timeframe: str = "1d",
        lookback: int = 20,
        ma_period: int = 50,
        entry_ema_period: int = 20,
        atr_period: int = 14,
        atr_stop_mult: float = 2.0,
        atr_trail_mult: float = 3.0,
        regime_filter: bool = True,
        regime: dict[str, Any] | None = None,
    ) -> None:
        if min(lookback, ma_period, entry_ema_period, atr_period) < 1:
            raise ValueError("tsmom_trend: periods must be >= 1")
        if atr_stop_mult <= 0 or atr_trail_mult < 0:
            raise ValueError("tsmom_trend: atr_stop_mult > 0 and atr_trail_mult >= 0 required")
        self.signal_timeframe = signal_timeframe
        self.lookback = lookback
        self.ma_period = ma_period
        self.entry_ema_period = entry_ema_period
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult
        self.atr_trail_mult = atr_trail_mult
        self.regime = RegimeFilter(**(regime or {})) if regime_filter else None

    @property
    def warmup(self) -> int:
        return max(self.entry_ema_period, self.atr_period) + 2

    def bias(self, candles: pd.DataFrame) -> int:
        """Return +1, -1 or 0 from completed signal-timeframe bars."""
        bars = resample_closed(candles, self.signal_timeframe)
        if len(bars) <= max(self.lookback, self.ma_period):
            return 0
        close = bars["close"]
        trailing_return = float(close.iloc[-1] / close.iloc[-1 - self.lookback] - 1)
        average = float(sma(close, self.ma_period).iloc[-1])
        last = float(close.iloc[-1])
        if trailing_return > 0 and last > average:
            return 1
        if trailing_return < 0 and last < average:
            return -1
        return 0

    def _aligned(self, candles: pd.DataFrame, bias: int) -> int:
        """Return ``bias`` if the entry-timeframe close confirms it, else 0."""
        if bias == 0:
            return 0
        close = candles["close"]
        entry_line = float(ema(close, self.entry_ema_period).iloc[-1])
        return bias if (float(close.iloc[-1]) - entry_line) * bias > 0 else 0

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return HOLD
        previous = candles.iloc[:-1]
        bias, previous_bias = self.bias(candles), self.bias(previous)
        aligned = self._aligned(candles, bias)
        if aligned != 0 and aligned != self._aligned(previous, previous_bias):
            entry = self._entry(candles, aligned)
            if entry is not None:
                return entry
        if previous_bias != 0 and bias != previous_bias:
            return Signal(
                side=Side.EXIT_LONG if previous_bias > 0 else Side.EXIT_SHORT,
                reason=f"{self.signal_timeframe} momentum bias lost",
            )
        return HOLD

    def _entry(self, candles: pd.DataFrame, direction: int) -> Signal | None:
        if self.regime is not None and self.regime.classify(candles).regime is not Regime.TREND:
            return None
        volatility = float(atr(candles, self.atr_period).iloc[-1])
        if not volatility > 0:
            return None
        last_close = float(candles["close"].iloc[-1])
        return Signal(
            side=Side.BUY if direction > 0 else Side.SELL,
            stop=last_close - direction * self.atr_stop_mult * volatility,
            trail_distance=self.atr_trail_mult * volatility if self.atr_trail_mult > 0 else None,
            reason=(
                f"{self.signal_timeframe} {self.lookback}-bar return "
                f"{'positive' if direction > 0 else 'negative'}, trend regime"
            ),
        )
