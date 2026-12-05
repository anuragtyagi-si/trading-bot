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


def sma(series: pd.Series, period: int) -> pd.Series:
    """Simple moving average."""
    return series.rolling(period).mean()


def adx(candles: pd.DataFrame, period: int) -> pd.Series:
    """Average directional index (0-100, Wilder): high values mean a directional market."""
    up_move = candles["high"].diff()
    down_move = -candles["low"].diff()
    plus_dm = up_move.where((up_move > down_move) & (up_move > 0), 0.0)
    minus_dm = down_move.where((down_move > up_move) & (down_move > 0), 0.0)
    smoothed_range = true_range(candles).ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    plus_di = 100 * plus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean() / smoothed_range
    minus_di = 100 * minus_dm.ewm(alpha=1 / period, adjust=False, min_periods=period).mean() / smoothed_range
    total = plus_di + minus_di
    dx = (100 * (plus_di - minus_di).abs() / total).where(total > 0, 0.0)
    return dx.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def donchian(candles: pd.DataFrame, period: int) -> tuple[pd.Series, pd.Series]:
    """Highest high and lowest low of the ``period`` candles *before* each candle."""
    upper = candles["high"].rolling(period).max().shift(1)
    lower = candles["low"].rolling(period).min().shift(1)
    return upper, lower


def zscore(series: pd.Series, period: int) -> pd.Series:
    """Distance of ``series`` from its moving average in rolling standard deviations."""
    deviation = series.rolling(period).std()
    return ((series - sma(series, period)) / deviation).where(deviation > 0)


def bollinger_bandwidth(series: pd.Series, period: int, num_std: float = 2.0) -> pd.Series:
    """Width of the Bollinger bands relative to their middle band."""
    return 2 * num_std * series.rolling(period).std() / sma(series, period)


def realised_volatility(series: pd.Series, period: int) -> pd.Series:
    """Rolling standard deviation of simple returns (per candle, not annualised)."""
    return series.pct_change().rolling(period).std()


def percentile_rank(series: pd.Series, lookback: int) -> float:
    """Percentile (0-100) of the latest value within the last ``lookback`` values; NaN if too short."""
    window = series.dropna().tail(lookback)
    if len(window) < lookback:
        return float("nan")
    return float(100 * (window <= window.iloc[-1]).mean())
