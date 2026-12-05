"""Deterministic synthetic OHLCV generator for offline tests and demo datasets."""

from __future__ import annotations

import numpy as np
import pandas as pd

from trading_bot.data.schema import normalize_ohlcv, timeframe_to_timedelta
from trading_bot.instruments.sessions import SessionCalendar


def generate_synthetic_ohlcv(
    periods: int,
    start: str = "2024-01-01T00:00:00Z",
    timeframe: str = "1h",
    start_price: float = 100.0,
    drift: float = 0.0002,
    volatility: float = 0.01,
    cycle_periods: int = 400,
    cycle_amplitude: float = 0.25,
    tick_size: float = 0.01,
    seed: int = 7,
    calendar: SessionCalendar | None = None,
) -> pd.DataFrame:
    """Generate a seeded random walk with drift plus a slow cycle, as OHLCV candles.

    The cycle produces alternating trending regimes so that trend and mean-reversion
    strategies both have something to trade. When ``calendar`` is given, only candles
    inside its sessions are emitted (e.g. MCX hours). This is NOT market data.
    """
    step = timeframe_to_timedelta(timeframe)
    first = pd.Timestamp(start)
    stamps: list[pd.Timestamp] = []
    cursor = first
    while len(stamps) < periods:
        if calendar is None or calendar.is_open(cursor, step):
            stamps.append(cursor)
        cursor += step

    rng = np.random.default_rng(seed)
    index = np.arange(periods)
    cycle = cycle_amplitude * np.sin(2 * np.pi * index / cycle_periods)
    log_close = np.log(start_price) + np.cumsum(rng.normal(drift, volatility, periods)) + cycle
    close = np.exp(log_close)
    open_ = np.concatenate([[start_price], close[:-1]])
    wick = np.abs(rng.normal(0.0, volatility / 2, (2, periods)))
    high = np.maximum(open_, close) * (1 + wick[0])
    low = np.minimum(open_, close) * (1 - wick[1])
    frame = pd.DataFrame(
        {
            "timestamp": stamps,
            "open": np.round(open_ / tick_size) * tick_size,
            "high": np.ceil(high / tick_size) * tick_size,
            "low": np.floor(low / tick_size) * tick_size,
            "close": np.round(close / tick_size) * tick_size,
            "volume": np.round(rng.uniform(1.0, 50.0, periods), 4),
        }
    )
    decimals = max(0, -int(np.floor(np.log10(tick_size))))
    frame[["open", "high", "low", "close"]] = frame[["open", "high", "low", "close"]].round(decimals)
    return normalize_ohlcv(frame)
