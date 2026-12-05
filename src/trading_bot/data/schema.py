"""Unified OHLCV schema: ``timestamp`` (UTC candle open), open, high, low, close, volume.

Perpetual-futures series may carry one extra column, ``funding_rate``: the funding rate
in percent per funding interval that applied during the candle.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

OHLCV_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]
PRICE_COLUMNS = ["open", "high", "low", "close"]
FUNDING_COLUMN = "funding_rate"

_TIMEFRAME_UNITS = {"m": "min", "h": "h", "d": "D", "w": "W"}


class SchemaError(ValueError):
    """Raised when data cannot be coerced into the unified OHLCV schema."""


def timeframe_to_timedelta(timeframe: str) -> pd.Timedelta:
    """Convert a CCXT-style timeframe such as ``15m``, ``1h`` or ``1d`` to a Timedelta."""
    unit = _TIMEFRAME_UNITS.get(timeframe[-1:])
    if unit is None or not timeframe[:-1].isdigit():
        raise SchemaError(f"Unsupported timeframe '{timeframe}' (expected e.g. 1m, 15m, 1h, 1d)")
    return pd.Timedelta(int(timeframe[:-1]), unit=unit)


def normalize_ohlcv(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate and coerce ``frame`` into the unified schema.

    The result has exactly :data:`OHLCV_COLUMNS` (plus ``funding_rate`` when the input
    has it), a tz-aware UTC ``timestamp``, float prices, no duplicate timestamps, and is
    sorted ascending with a fresh integer index. Naive timestamps are assumed to already
    be UTC. A missing ``volume`` becomes 0; missing funding values become 0.
    """
    data = frame.copy()
    if "volume" not in data.columns:
        data["volume"] = 0.0
    missing = [column for column in OHLCV_COLUMNS if column not in data.columns]
    if missing:
        raise SchemaError(f"OHLCV data is missing column(s): {', '.join(missing)}")
    columns = [*OHLCV_COLUMNS, FUNDING_COLUMN] if FUNDING_COLUMN in data.columns else OHLCV_COLUMNS
    data = data[columns]
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    for column in columns[1:]:
        data[column] = pd.to_numeric(data[column], errors="coerce").astype("float64")
    data["volume"] = data["volume"].fillna(0.0)
    if FUNDING_COLUMN in data.columns:
        data[FUNDING_COLUMN] = data[FUNDING_COLUMN].fillna(0.0)
    if data[PRICE_COLUMNS].isna().any().any():
        raise SchemaError("OHLCV data contains non-numeric or missing prices")
    if (data[PRICE_COLUMNS] <= 0).any().any():
        raise SchemaError("OHLCV data contains non-positive prices")
    highest = data[PRICE_COLUMNS].max(axis=1)
    lowest = data[PRICE_COLUMNS].min(axis=1)
    if (data["high"] < highest).any() or (data["low"] > lowest).any():
        raise SchemaError("OHLCV data has candles whose high/low do not bound open/close")
    data = data.drop_duplicates(subset="timestamp", keep="last").sort_values("timestamp")
    return data.reset_index(drop=True)


def resample_closed(candles: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Aggregate closed candles into completed higher-timeframe candles.

    Buckets are aligned to UTC. The bucket holding the newest candle is included only if
    that candle is its final slot, so a still-forming higher-timeframe bar is never
    exposed. If ``timeframe`` is not coarser than the data, the input is returned as is.
    """
    step = timeframe_to_timedelta(timeframe)
    if len(candles) < 2:
        return candles
    stamps = candles["timestamp"].to_numpy(dtype="datetime64[ns]").astype("int64")
    step_ns = step.value
    base_step_ns = int(np.diff(stamps).min())
    if step_ns <= base_step_ns:
        return candles
    buckets = stamps // step_ns
    starts = np.concatenate([[0], np.flatnonzero(np.diff(buckets)) + 1])
    ends = np.concatenate([starts[1:], [len(stamps)]]) - 1
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(buckets[starts] * step_ns, utc=True),
            "open": candles["open"].to_numpy()[starts],
            "high": np.maximum.reduceat(candles["high"].to_numpy(), starts),
            "low": np.minimum.reduceat(candles["low"].to_numpy(), starts),
            "close": candles["close"].to_numpy()[ends],
            "volume": np.add.reduceat(candles["volume"].to_numpy(), starts),
        }
    )
    last_bucket_complete = stamps[-1] + base_step_ns >= (buckets[-1] + 1) * step_ns
    return frame if last_bucket_complete else frame.iloc[:-1]
