"""Technical indicators computed with pandas. All are causal (no future data)."""

from __future__ import annotations

import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    """Exponential moving average with smoothing factor ``2 / (period + 1)``."""
    return series.ewm(span=period, adjust=False).mean()


def true_range(candles: pd.DataFrame) -> pd.Series:
    """True range: the largest of high-low and the gaps from the previous close."""
    previous_close = candles["close"].shift(1)
    ranges = pd.concat(
        [
            candles["high"] - candles["low"],
            (candles["high"] - previous_close).abs(),
            (candles["low"] - previous_close).abs(),
        ],
        axis=1,
    )
    return ranges.max(axis=1)


def atr(candles: pd.DataFrame, period: int) -> pd.Series:
    """Average true range using Wilder's smoothing."""
    return true_range(candles).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def rsi(series: pd.Series, period: int) -> pd.Series:
    """Relative strength index (0-100) using Wilder's smoothing."""
    delta = series.diff()
    average_gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    average_loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    total = average_gain + average_loss
    return (100 * average_gain / total).where(total > 0, 50.0).where(average_gain.notna())
