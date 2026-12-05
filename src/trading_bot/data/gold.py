"""Gold market-data adapters.

Backtesting works today from CSV files (MCX bhavcopy archives or Stooq XAUUSD daily
data). The live route is MCX gold through Zerodha Kite Connect, which is a paid API and
is deliberately left unimplemented until keys and a subscription exist.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from trading_bot.data.csv_loader import load_csv


class GoldDataAdapter(ABC):
    """Source of gold candles in the unified OHLCV schema."""

    @abstractmethod
    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        start: pd.Timestamp | None = None,
        end: pd.Timestamp | None = None,
    ) -> pd.DataFrame:
        """Return candles for ``symbol`` between ``start`` and ``end`` (inclusive, UTC)."""


class CsvGoldAdapter(GoldDataAdapter):
    """Serves gold candles from a local CSV (Stooq XAUUSD or MCX bhavcopy)."""

    def __init__(self, path: str | Path, fmt: str = "auto") -> None:
        self.path = Path(path)
        self.fmt = fmt

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        start: pd.Timestamp | None = None,
        end: pd.Timestamp | None = None,
    ) -> pd.DataFrame:
        """Load the CSV and slice it; ``timeframe`` is whatever the file contains."""
        commodity = symbol.split(":")[-1]
        candles = load_csv(self.path, fmt=self.fmt, symbol=commodity)
        if start is not None:
            candles = candles[candles["timestamp"] >= start]
        if end is not None:
            candles = candles[candles["timestamp"] <= end]
        return candles.reset_index(drop=True)


class KiteMcxGoldDataAdapter(GoldDataAdapter):
    """Placeholder for MCX gold historical/live candles via Zerodha Kite Connect."""

    def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        start: pd.Timestamp | None = None,
        end: pd.Timestamp | None = None,
    ) -> pd.DataFrame:
        raise NotImplementedError(
            "MCX gold data via Zerodha Kite Connect is not implemented: Kite Connect is a paid "
            "API and no keys are configured. Use CsvGoldAdapter with MCX bhavcopy or Stooq "
            "XAUUSD CSV files for backtesting."
        )
