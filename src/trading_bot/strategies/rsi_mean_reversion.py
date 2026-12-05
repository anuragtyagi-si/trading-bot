"""RSI mean-reversion strategy with ATR stop and optional trend filter."""

from __future__ import annotations

import pandas as pd

from trading_bot.strategies.base import HOLD, Side, Signal, Strategy
from trading_bot.strategies.indicators import atr, ema, rsi


class RsiMeanReversionStrategy(Strategy):
    """Buy oversold and sell overbought readings, exiting when RSI reverts to ``exit_level``.

    Entries fire when RSI crosses into the oversold/overbought zone. With
    ``trend_filter`` enabled, longs are only taken above the trend EMA and shorts only
    below it. Stops sit ``atr_stop_mult`` ATRs away; ``atr_target_mult`` adds an optional
    profit target (0 disables it).
    """

    name = "rsi_mean_reversion"

    def __init__(
        self,
        rsi_period: int = 14,
        oversold: float = 30.0,
        overbought: float = 70.0,
        exit_level: float = 50.0,
        atr_period: int = 14,
        atr_stop_mult: float = 2.0,
        atr_target_mult: float = 0.0,
        trend_filter: bool = False,
        trend_period: int = 200,
    ) -> None:
        if not 0 < oversold < exit_level < overbought < 100:
            raise ValueError("rsi_mean_reversion: need 0 < oversold < exit_level < overbought < 100")
        if rsi_period < 2 or atr_period < 1 or atr_stop_mult <= 0 or atr_target_mult < 0 or trend_period < 2:
            raise ValueError("rsi_mean_reversion: invalid period or ATR multiple")
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought
        self.exit_level = exit_level
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult
        self.atr_target_mult = atr_target_mult
        self.trend_filter = trend_filter
        self.trend_period = trend_period

    @property
    def warmup(self) -> int:
        periods = [self.rsi_period + 1, self.atr_period]
        if self.trend_filter:
            periods.append(self.trend_period)
        return max(periods) + 1

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return HOLD
        close = candles["close"]
        strength = rsi(close, self.rsi_period)
        previous, current = float(strength.iloc[-2]), float(strength.iloc[-1])
        entered_oversold = previous >= self.oversold > current
        entered_overbought = previous <= self.overbought < current
        if entered_oversold or entered_overbought:
            return self._entry(candles, long=entered_oversold, strength=current)
        crossed_exit = (previous < self.exit_level <= current) or (previous > self.exit_level >= current)
        if crossed_exit:
            return Signal(side=Side.FLAT, reason=f"rsi reverted to {self.exit_level:g}")
        return HOLD

    def _entry(self, candles: pd.DataFrame, long: bool, strength: float) -> Signal:
        close = candles["close"]
        last_close = float(close.iloc[-1])
        if self.trend_filter:
            trend = float(ema(close, self.trend_period).iloc[-1])
            if (long and last_close < trend) or (not long and last_close > trend):
                return HOLD
        volatility = float(atr(candles, self.atr_period).iloc[-1])
        if not volatility > 0:
            return HOLD
        direction = 1 if long else -1
        target = last_close + direction * self.atr_target_mult * volatility if self.atr_target_mult > 0 else None
        return Signal(
            side=Side.BUY if long else Side.SELL,
            stop=last_close - direction * self.atr_stop_mult * volatility,
            target=target,
            reason=f"rsi {strength:.1f} {'oversold' if long else 'overbought'}",
        )
