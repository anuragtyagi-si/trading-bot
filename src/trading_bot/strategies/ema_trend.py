"""EMA crossover trend-following strategy with ATR stop and ATR trailing stop."""

from __future__ import annotations

import pandas as pd

from trading_bot.strategies.base import HOLD, Side, Signal, Strategy
from trading_bot.strategies.indicators import atr, ema


class EmaTrendStrategy(Strategy):
    """Buy when the fast EMA crosses above the slow EMA, sell on the opposite cross.

    The initial stop sits ``atr_stop_mult`` ATRs from the signal close and trails at
    ``atr_trail_mult`` ATRs (set to 0 to disable trailing).
    """

    name = "ema_trend"

    def __init__(
        self,
        fast_period: int = 20,
        slow_period: int = 50,
        atr_period: int = 14,
        atr_stop_mult: float = 2.0,
        atr_trail_mult: float = 3.0,
    ) -> None:
        if not 0 < fast_period < slow_period:
            raise ValueError("ema_trend: need 0 < fast_period < slow_period")
        if atr_period < 1 or atr_stop_mult <= 0 or atr_trail_mult < 0:
            raise ValueError("ema_trend: atr_period >= 1, atr_stop_mult > 0, atr_trail_mult >= 0 required")
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult
        self.atr_trail_mult = atr_trail_mult

    @property
    def warmup(self) -> int:
        return max(self.slow_period, self.atr_period) + 1

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return HOLD
        close = candles["close"]
        spread = ema(close, self.fast_period) - ema(close, self.slow_period)
        previous, current = spread.iloc[-2], spread.iloc[-1]
        crossed_up = previous <= 0 < current
        crossed_down = previous >= 0 > current
        if not (crossed_up or crossed_down):
            return HOLD
        volatility = float(atr(candles, self.atr_period).iloc[-1])
        if not volatility > 0:
            return HOLD
        last_close = float(close.iloc[-1])
        direction = 1 if crossed_up else -1
        return Signal(
            side=Side.BUY if crossed_up else Side.SELL,
            stop=last_close - direction * self.atr_stop_mult * volatility,
            trail_distance=self.atr_trail_mult * volatility if self.atr_trail_mult > 0 else None,
            reason=f"ema{self.fast_period} crossed {'above' if crossed_up else 'below'} ema{self.slow_period}",
        )
