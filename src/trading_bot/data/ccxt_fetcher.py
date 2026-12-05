"""OHLCV fetching through CCXT public endpoints (no API keys are ever passed)."""

from __future__ import annotations

import logging

import ccxt
import pandas as pd

from trading_bot.data.schema import OHLCV_COLUMNS, normalize_ohlcv, timeframe_to_timedelta

logger = logging.getLogger(__name__)


def ccxt_supports(exchange_id: str) -> bool:
    """Return True if the installed CCXT build ships an exchange class called ``exchange_id``."""
    return exchange_id in ccxt.exchanges


def fetch_ohlcv_ccxt(
    exchange_id: str,
    symbol: str,
    timeframe: str,
    limit: int = 500,
    since: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Fetch up to ``limit`` candles from a CCXT exchange, paginating forward from ``since``.

    Without ``since`` the most recent ``limit`` candles are requested. The exchange is
    instantiated without credentials, so only public endpoints can be reached.
    """
    if not ccxt_supports(exchange_id):
        raise ValueError(f"CCXT {ccxt.__version__} has no exchange '{exchange_id}'")
    exchange = getattr(ccxt, exchange_id)({"enableRateLimit": True})
    step = timeframe_to_timedelta(timeframe)
    cursor = since if since is not None else pd.Timestamp.now(tz="UTC") - step * limit
    rows: list[list[float]] = []
    while len(rows) < limit:
        batch = exchange.fetch_ohlcv(
            symbol, timeframe=timeframe, since=int(cursor.timestamp() * 1000), limit=limit - len(rows)
        )
        if not batch:
            break
        rows.extend(batch)
        next_cursor = pd.Timestamp(batch[-1][0], unit="ms", tz="UTC") + step
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    logger.info("fetched candles via ccxt", extra={"exchange": exchange_id, "symbol": symbol, "rows": len(rows)})
    frame = pd.DataFrame(rows, columns=OHLCV_COLUMNS)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="ms", utc=True)
    return normalize_ohlcv(frame)
