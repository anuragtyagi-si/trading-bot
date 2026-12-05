"""S3: mean reversion on extremes, traded only in a range regime."""

from __future__ import annotations

from typing import Any

import pandas as pd

from trading_bot.strategies.base import HOLD, Side, Signal, Strategy
from trading_bot.strategies.indicators import atr, sma, zscore
from trading_bot.strategies.regime import Regime, RegimeFilter


class RangeMeanReversionStrategy(Strategy):
    """Fade a z-score extreme back to the mean, only when the regime filter says ``RANGE``.

    An entry fires when the ``lookback`` z-score of the close crosses beyond ``entry_z``.
    The target is the moving average at signal time, or ``atr_target_mult`` ATRs when
    that is set. Every trade has a hard ATR stop and a time stop of ``max_bars`` candles,
    and is sized at ``size_fraction`` of the normal risk budget because this family's
    losses are fat-tailed. A z-score back through zero exits early.
    """

    name = "range_mean_reversion"

    def __init__(
        self,
        lookback: int = 20,
        entry_z: float = 2.0,
        atr_period: int = 14,
        atr_stop_mult: float = 1.5,
        atr_target_mult: float = 0.0,
        max_bars: int = 12,
        size_fraction: float = 0.5,
        regime_filter: bool = True,
        regime: dict[str, Any] | None = None,
    ) -> None:
        if lookback < 2 or atr_period < 1 or max_bars < 1:
            raise ValueError("range_mean_reversion: lookback >= 2, atr_period >= 1, max_bars >= 1 required")
        if entry_z <= 0 or atr_stop_mult <= 0 or atr_target_mult < 0 or not 0 < size_fraction <= 1:
            raise ValueError("range_mean_reversion: invalid entry_z, ATR multiple or size_fraction")
        self.lookback = lookback
        self.entry_z = entry_z
        self.atr_period = atr_period
        self.atr_stop_mult = atr_stop_mult
        self.atr_target_mult = atr_target_mult
        self.max_bars = max_bars
        self.size_fraction = size_fraction
        self.regime = RegimeFilter(**(regime or {})) if regime_filter else None

    @property
    def warmup(self) -> int:
        return max(self.lookback, self.atr_period) + 2

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        if len(candles) < self.warmup:
            return HOLD
        close = candles["close"]
        scores = zscore(close, self.lookback)
        previous, current = float(scores.iloc[-2]), float(scores.iloc[-1])
        if previous != previous or current != current:
            return HOLD
        direction = (previous >= -self.entry_z > current) - (previous <= self.entry_z < current)
        if direction != 0:
            entry = self._entry(candles, direction, current)
            if entry is not None:
                return entry
        if previous < 0 <= current:
            return Signal(side=Side.EXIT_LONG, reason="z-score back at the mean")
        if previous > 0 >= current:
            return Signal(side=Side.EXIT_SHORT, reason="z-score back at the mean")
        return HOLD

    def _entry(self, candles: pd.DataFrame, direction: int, score: float) -> Signal | None:
        if self.regime is not None and self.regime.classify(candles).regime is not Regime.RANGE:
            return None
        volatility = float(atr(candles, self.atr_period).iloc[-1])
        if not volatility > 0:
            return None
        close = candles["close"]
        last_close = float(close.iloc[-1])
        if self.atr_target_mult > 0:
            target = last_close + direction * self.atr_target_mult * volatility
        else:
            target = float(sma(close, self.lookback).iloc[-1])
        return Signal(
            side=Side.BUY if direction > 0 else Side.SELL,
            size_hint=self.size_fraction,
            stop=last_close - direction * self.atr_stop_mult * volatility,
            target=target,
            max_bars=self.max_bars,
            reason=f"z-score {score:.2f} beyond {self.entry_z:g} in a range regime",
        )
