"""S2: Donchian-channel volatility breakout."""

from __future__ import annotations

from typing import Any

import pandas as pd

from trading_bot.data.schema import resample_closed
from trading_bot.strategies.base import HOLD, Side, Signal, Strategy
from trading_bot.strategies.indicators import atr, bollinger_bandwidth, donchian, percentile_rank, sma
from trading_bot.strategies.regime import Regime, RegimeFilter


class DonchianBreakoutStrategy(Strategy):
    """Enter on a close beyond the prior ``channel_period`` high/low.

    Filters, each optional:

    * compression: within the last ``compression_window`` candles the Bollinger bandwidth
      must have been at or below its ``compression_percentile`` (0 disables);
    * trend: with ``trend_timeframe`` set, only breakouts in the direction of that
      timeframe's close versus its ``trend_ma_period`` average are taken;
    * ``regime_filter``: only in a ``TREND`` regime.

    Exits: a close through the opposite ``exit_period`` channel, the ATR stop, or the
    ATR trailing stop (``atr_trail_mult``, 0 disables).
    """

    name = "donchian_breakout"

    def __init__(
        self,
        channel_period: int = 20,
        exit_period: int = 10,
        atr_period: int = 14,
        atr_stop_mult: float = 2.0,
        atr_trail_mult: float = 0.0,
        compression_percentile: float = 40.0,
        compression_period: int = 20,
        compression_lookback: int = 100,
        compression_window: int = 10,
        trend_timeframe: str | None = "1d",
        trend_ma_period: int = 50,
        regime_filter: bool = False,
        regime: dict[str, Any] | None = None,
    ) -> None:
        if min(channel_period, exit_period, atr_period, compression_period, compression_window, trend_ma_period) < 1:
            raise ValueError("donchian_breakout: periods must be >= 1")
        if atr_stop_mult <= 0 or atr_trail_mult < 0 or not 0 <= compression_percentile <= 100:
            raise ValueError("donchian_breakout: invalid ATR multiple or compression percentile")
        self.channel_period = channel_period
        self.exit_period = exit_period
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult
        self.atr_trail_mult = atr_trail_mult
        self.compression_percentile = compression_percentile
        self.compression_period = compression_period
        self.compression_lookback = compression_lookback
        self.compression_window = compression_window
        self.trend_timeframe = trend_timeframe
        self.trend_ma_period = trend_ma_period
        self.regime = RegimeFilter(**(regime or {})) if regime_filter else None

    @property
    def warmup(self) -> int:
        compression = self.compression_period + self.compression_lookback + self.compression_window
        return max(self.channel_period, self.exit_period, self.atr_period, compression if self.compression_percentile else 0) + 2

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return HOLD
        last_close = float(candles["close"].iloc[-1])
        upper, lower = donchian(candles, self.channel_period)
        direction = (last_close > float(upper.iloc[-1])) - (last_close < float(lower.iloc[-1]))
        if direction != 0 and self._filters_pass(candles, direction):
            volatility = float(atr(candles, self.atr_period).iloc[-1])
            if volatility > 0:
                return Signal(
                    side=Side.BUY if direction > 0 else Side.SELL,
                    stop=last_close - direction * self.atr_stop_mult * volatility,
                    trail_distance=self.atr_trail_mult * volatility if self.atr_trail_mult > 0 else None,
                    reason=f"close beyond {self.channel_period}-candle {'high' if direction > 0 else 'low'}",
                )
        exit_upper, exit_lower = donchian(candles, self.exit_period)
        if last_close < float(exit_lower.iloc[-1]):
            return Signal(side=Side.EXIT_LONG, reason=f"close below {self.exit_period}-candle low")
        if last_close > float(exit_upper.iloc[-1]):
            return Signal(side=Side.EXIT_SHORT, reason=f"close above {self.exit_period}-candle high")
        return HOLD

    def _filters_pass(self, candles: pd.DataFrame, direction: int) -> bool:
        if self.compression_percentile > 0 and not self._was_compressed(candles):
            return False
        if self.trend_timeframe and self._trend(candles) != direction:
            return False
        return self.regime is None or self.regime.classify(candles).regime is Regime.TREND

    def _was_compressed(self, candles: pd.DataFrame) -> bool:
        """True if bandwidth sat in its low percentile on any recent candle before the breakout."""
        bandwidth = bollinger_bandwidth(candles["close"], self.compression_period)
        for offset in range(1, self.compression_window + 1):
            rank = percentile_rank(bandwidth.iloc[:-offset], self.compression_lookback)
            if rank <= self.compression_percentile:
                return True
        return False

    def _trend(self, candles: pd.DataFrame) -> int:
        bars = resample_closed(candles, self.trend_timeframe)
        if len(bars) < self.trend_ma_period:
            return 0
        close = bars["close"]
        gap = float(close.iloc[-1] - sma(close, self.trend_ma_period).iloc[-1])
        return (gap > 0) - (gap < 0)
