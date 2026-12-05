"""Local CSV cache for OHLCV candles (``data/cache/<exchange>/<symbol>_<timeframe>.csv``)."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from trading_bot.data.schema import OHLCV_COLUMNS, normalize_ohlcv


class CandleCache:
    """Reads and merges cached candles. The cache directory is gitignored."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def path(self, exchange: str, symbol: str, timeframe: str) -> Path:
        """Return the cache file path for a series."""
        safe_symbol = re.sub(r"[^A-Za-z0-9]+", "-", symbol).strip("-")
        return self.root / exchange / f"{safe_symbol}_{timeframe}.csv"

    def load(self, exchange: str, symbol: str, timeframe: str) -> pd.DataFrame | None:
        """Return cached candles in the unified schema, or None if nothing is cached."""
        path = self.path(exchange, symbol, timeframe)
        if not path.is_file():
            return None
        return normalize_ohlcv(pd.read_csv(path))

    def save(self, exchange: str, symbol: str, timeframe: str, candles: pd.DataFrame) -> Path:
        """Merge ``candles`` into the cached series (new rows win) and return the file path."""
        path = self.path(exchange, symbol, timeframe)
        existing = self.load(exchange, symbol, timeframe)
        merged = normalize_ohlcv(candles if existing is None else pd.concat([existing, candles]))
        path.parent.mkdir(parents=True, exist_ok=True)
        merged.to_csv(path, index=False, columns=OHLCV_COLUMNS)
        return path
