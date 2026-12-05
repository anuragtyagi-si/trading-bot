"""Market-regime filter: trend, range or neutral.

Shared by the starter strategies (``docs/research/strategy-research-grok.md`` section 6):
trend strategies trade only in ``TREND``, the mean-reversion strategy only in ``RANGE``
and nothing opens in ``NEUTRAL``. The filter uses explicit, testable rules only and is
itself a hypothesis: report results with and without it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

import pandas as pd

from trading_bot.data.schema import resample_closed
from trading_bot.strategies.indicators import adx, atr, ema, percentile_rank, realised_volatility


class Regime(str, Enum):
    """Market state used to gate entries."""

    TREND = "TREND"
    RANGE = "RANGE"
    NEUTRAL = "NEUTRAL"


@dataclass(frozen=True)
class RegimeState:
    """A regime call with the three readings behind it. ``direction`` is the slope sign."""

    regime: Regime
    direction: int
    adx: float
    volatility_percentile: float
    slope_atr: float


@dataclass(frozen=True)
class RegimeFilter:
    """Scores three readings on closed candles and takes a 2-of-3 vote.

    * ADX: ``>= adx_trend`` votes trend, ``<= adx_range`` votes range.
    * Realised-volatility percentile against its own history: ``>= vol_trend_percentile``
      votes trend (expansion), ``<= vol_range_percentile`` votes range.
    * Slope: the move of ``EMA(slope_period)`` over ``slope_lookback`` candles in ATRs;
      ``>= slope_min_atr`` in absolute value votes trend, less votes range.

    ``timeframe`` optionally evaluates the filter on a higher timeframe built from
    completed candles only.
    """

    timeframe: str | None = None
    adx_period: int = 14
    adx_trend: float = 25.0
    adx_range: float = 20.0
    vol_period: int = 20
    vol_lookback: int = 100
    vol_trend_percentile: float = 60.0
    vol_range_percentile: float = 40.0
    slope_period: int = 50
    slope_lookback: int = 10
    slope_min_atr: float = 1.0

    def __post_init__(self) -> None:
        if min(self.adx_period, self.vol_period, self.vol_lookback, self.slope_period, self.slope_lookback) < 2:
            raise ValueError("regime: all periods must be >= 2")
        if not 0 <= self.adx_range <= self.adx_trend <= 100:
            raise ValueError("regime: need 0 <= adx_range <= adx_trend <= 100")
        if not 0 <= self.vol_range_percentile <= self.vol_trend_percentile <= 100:
            raise ValueError("regime: need 0 <= vol_range_percentile <= vol_trend_percentile <= 100")

    @property
    def warmup(self) -> int:
        """Candles of the filter's own timeframe needed for a call."""
        return max(2 * self.adx_period, self.vol_period + self.vol_lookback, self.slope_period + self.slope_lookback) + 1

    def classify(self, candles: pd.DataFrame) -> RegimeState:
        """Return the regime as of the last closed candle (``NEUTRAL`` during warm-up)."""
        frame = resample_closed(candles, self.timeframe) if self.timeframe else candles
        if len(frame) < self.warmup:
            return RegimeState(Regime.NEUTRAL, 0, math.nan, math.nan, math.nan)
        close = frame["close"]
        adx_now = float(adx(frame, self.adx_period).iloc[-1])
        vol_percentile = percentile_rank(realised_volatility(close, self.vol_period), self.vol_lookback)
        trend_line = ema(close, self.slope_period)
        atr_now = float(atr(frame, self.adx_period).iloc[-1])
        move = float(trend_line.iloc[-1] - trend_line.iloc[-1 - self.slope_lookback])
        slope_atr = move / atr_now if atr_now > 0 else 0.0

        trend_votes = (
            (adx_now >= self.adx_trend) + (vol_percentile >= self.vol_trend_percentile) + (abs(slope_atr) >= self.slope_min_atr)
        )
        range_votes = (
            (adx_now <= self.adx_range) + (vol_percentile <= self.vol_range_percentile) + (abs(slope_atr) < self.slope_min_atr)
        )
        if trend_votes >= 2:
            regime = Regime.TREND
        elif range_votes >= 2:
            regime = Regime.RANGE
        else:
            regime = Regime.NEUTRAL
        direction = (slope_atr > 0) - (slope_atr < 0)
        return RegimeState(regime, direction, adx_now, vol_percentile, slope_atr)
