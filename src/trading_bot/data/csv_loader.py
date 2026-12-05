"""CSV loader for the unified schema, Stooq daily files and MCX bhavcopy archives."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from trading_bot.data.schema import SchemaError, normalize_ohlcv

FORMATS = ("auto", "generic", "stooq", "mcx_bhavcopy")
MCX_SESSION_OPEN = pd.Timedelta(hours=9)
MCX_TIMEZONE = "Asia/Kolkata"


def load_csv(path: str | Path, fmt: str = "auto", symbol: str | None = None) -> pd.DataFrame:
    """Load a CSV file into the unified OHLCV schema.

    Supported formats:

    * ``generic`` - columns ``timestamp, open, high, low, close[, volume]``; the timestamp
      may be ISO-8601 or epoch milliseconds/seconds.
    * ``stooq`` - Stooq daily export (``Date, Open, High, Low, Close[, Volume]``), e.g. XAUUSD.
    * ``mcx_bhavcopy`` - concatenated MCX bhavcopy rows; ``symbol`` (e.g. ``GOLD``) selects
      the commodity and the nearest expiry per day forms a naive front-month series.
    * ``auto`` - detect one of the above from the header.
    """
    if fmt not in FORMATS:
        raise SchemaError(f"Unknown CSV format '{fmt}' (expected one of {FORMATS})")
    raw = pd.read_csv(path)
    raw.columns = [str(column).strip() for column in raw.columns]
    detected = _detect_format(raw) if fmt == "auto" else fmt
    if detected == "mcx_bhavcopy":
        return _from_mcx_bhavcopy(raw, symbol)
    if detected == "stooq":
        return _from_stooq(raw)
    return _from_generic(raw)


def _lower_map(frame: pd.DataFrame) -> dict[str, str]:
    return {column.lower(): column for column in frame.columns}


def _detect_format(frame: pd.DataFrame) -> str:
    columns = _lower_map(frame)
    if "expiry date" in columns and "symbol" in columns:
        return "mcx_bhavcopy"
    if "date" in columns and "timestamp" not in columns:
        return "stooq"
    return "generic"


def _from_generic(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.rename(columns={original: lower for lower, original in _lower_map(frame).items()})
    if "timestamp" not in data.columns:
        raise SchemaError("Generic CSV needs a 'timestamp' column")
    if pd.api.types.is_numeric_dtype(data["timestamp"]):
        unit = "ms" if data["timestamp"].max() > 1e11 else "s"
        data["timestamp"] = pd.to_datetime(data["timestamp"], unit=unit, utc=True)
    return normalize_ohlcv(data)


def _from_stooq(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.rename(columns={original: lower for lower, original in _lower_map(frame).items()})
    data = data.rename(columns={"date": "timestamp"})
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    return normalize_ohlcv(data)


def _from_mcx_bhavcopy(frame: pd.DataFrame, symbol: str | None) -> pd.DataFrame:
    """Build a front-month daily series from MCX bhavcopy rows.

    Daily candles are stamped at the 09:00 IST session open. Rollover is naive (nearest
    expiry each day) with no back-adjustment, so roll gaps remain in the series.
    """
    columns = _lower_map(frame)
    data = frame.rename(columns={original: lower for lower, original in columns.items()})
    if symbol is None:
        raise SchemaError("MCX bhavcopy files need a symbol (e.g. GOLD or GOLDM) to select the commodity")
    data = data[data["symbol"].astype(str).str.strip().str.upper() == symbol.upper()]
    if "instrument name" in data.columns:
        data = data[data["instrument name"].astype(str).str.strip().str.upper().str.startswith("FUT")]
    if data.empty:
        raise SchemaError(f"No futures rows for symbol '{symbol}' in the bhavcopy file")
    volume_column = next((name for name in data.columns if name.startswith("volume")), None)
    data = data.assign(
        trade_date=pd.to_datetime(data["date"].astype(str).str.strip(), dayfirst=True, format="mixed"),
        expiry=pd.to_datetime(data["expiry date"].astype(str).str.strip(), dayfirst=True, format="mixed"),
        volume=data[volume_column] if volume_column else 0.0,
    )
    front = data.sort_values(["trade_date", "expiry"]).drop_duplicates(subset="trade_date", keep="first")
    session_open = (front["trade_date"] + MCX_SESSION_OPEN).dt.tz_localize(MCX_TIMEZONE).dt.tz_convert("UTC")
    return normalize_ohlcv(front.assign(timestamp=session_open))
