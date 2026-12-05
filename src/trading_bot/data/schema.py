"""Unified OHLCV schema: ``timestamp`` (UTC candle open), open, high, low, close, volume."""

from __future__ import annotations

import pandas as pd

OHLCV_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]
PRICE_COLUMNS = ["open", "high", "low", "close"]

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

    The result has exactly :data:`OHLCV_COLUMNS`, a tz-aware UTC ``timestamp``, float
    prices, no duplicate timestamps, and is sorted ascending with a fresh integer index.
    Naive timestamps are assumed to already be UTC. A missing ``volume`` becomes 0.
    """
    data = frame.copy()
    if "volume" not in data.columns:
        data["volume"] = 0.0
    missing = [column for column in OHLCV_COLUMNS if column not in data.columns]
    if missing:
        raise SchemaError(f"OHLCV data is missing column(s): {', '.join(missing)}")
    data = data[OHLCV_COLUMNS]
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    for column in OHLCV_COLUMNS[1:]:
        data[column] = pd.to_numeric(data[column], errors="coerce").astype("float64")
    data["volume"] = data["volume"].fillna(0.0)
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
