"""CoinDCX adapter: public market data implemented, trading stubbed.

CoinDCX is the primary venue (India, FIU-registered). Market data prefers CCXT when the
installed build ships a ``coindcx`` exchange class and otherwise falls back to CoinDCX's
public REST API. No authenticated endpoint is called anywhere in this module.
"""

from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from typing import Any

import pandas as pd

from trading_bot.data.ccxt_fetcher import ccxt_supports, fetch_ohlcv_ccxt
from trading_bot.data.schema import OHLCV_COLUMNS, normalize_ohlcv, timeframe_to_timedelta
from trading_bot.execution.base import ExchangeAdapter, OrderRequest

logger = logging.getLogger(__name__)

MARKETS_URL = "https://api.coindcx.com/exchange/v1/markets_details"
CANDLES_URL = "https://public.coindcx.com/market_data/candles"
SUPPORTED_TIMEFRAMES = ("1m", "15m", "1h", "1d")
MAX_CANDLES_PER_REQUEST = 1000
TRADING_DISABLED = (
    "CoinDCX order placement is not implemented in this scaffold: trading is paper-only. "
    "Use the paper-trade command; live routing will be added behind live_trading.enabled."
)


class CoinDCXAdapter(ExchangeAdapter):
    """CoinDCX public market data (CCXT if available, else REST); orders are stubbed."""

    name = "coindcx"

    def __init__(self, timeout_seconds: float = 20.0) -> None:
        self.timeout_seconds = timeout_seconds
        self._pair_codes: dict[str, str] = {}

    @staticmethod
    def uses_ccxt() -> bool:
        """True if the installed CCXT build can serve CoinDCX market data."""
        return ccxt_supports("coindcx")

    def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int = 500, since: pd.Timestamp | None = None
    ) -> pd.DataFrame:
        """Return up to ``limit`` candles: the oldest ones from ``since``, else the most recent."""
        if self.uses_ccxt():
            return fetch_ohlcv_ccxt("coindcx", symbol, timeframe, limit=limit, since=since)
        if since is None:
            return self._fetch_rest(symbol, timeframe, limit, None, pd.Timestamp.now(tz="UTC"))
        span_end = min(since + timeframe_to_timedelta(timeframe) * limit, pd.Timestamp.now(tz="UTC"))
        return self._fetch_rest(symbol, timeframe, limit, since, span_end).head(limit)

    def get_balance(self) -> dict[str, float]:
        raise NotImplementedError(TRADING_DISABLED)

    def create_order(self, order: OrderRequest) -> str:
        raise NotImplementedError(TRADING_DISABLED)

    def cancel_order(self, order_id: str, symbol: str) -> None:
        raise NotImplementedError(TRADING_DISABLED)

    def fetch_order_status(self, order_id: str, symbol: str) -> dict[str, Any]:
        raise NotImplementedError(TRADING_DISABLED)

    def pair_code(self, symbol: str) -> str:
        """Translate ``BASE/QUOTE`` into CoinDCX's pair code via the public markets list."""
        if not self._pair_codes:
            for market in self._get_json(MARKETS_URL):
                unified = f"{market['target_currency_short_name']}/{market['base_currency_short_name']}"
                self._pair_codes[unified] = market["pair"]
        try:
            return self._pair_codes[symbol]
        except KeyError as exc:
            raise ValueError(f"CoinDCX does not list a market for '{symbol}'") from exc

    def _fetch_rest(
        self,
        symbol: str,
        timeframe: str,
        limit: int,
        start: pd.Timestamp | None,
        end: pd.Timestamp,
    ) -> pd.DataFrame:
        """Page backwards from ``end``: each request returns the newest candles in its window."""
        if timeframe not in SUPPORTED_TIMEFRAMES:
            raise ValueError(f"CoinDCX public candles support {SUPPORTED_TIMEFRAMES}, not '{timeframe}'")
        step = timeframe_to_timedelta(timeframe)
        pair = self.pair_code(symbol)
        window_start = start if start is not None else end - step * limit
        rows: list[dict[str, float]] = []
        cursor = end
        while len(rows) < limit and cursor > window_start:
            query = {
                "pair": pair,
                "interval": timeframe,
                "limit": min(limit - len(rows), MAX_CANDLES_PER_REQUEST),
                "startTime": int(window_start.timestamp() * 1000),
                "endTime": int(cursor.timestamp() * 1000),
            }
            batch = self._get_json(f"{CANDLES_URL}?{urllib.parse.urlencode(query)}")
            if not batch:
                break
            rows.extend(batch)
            cursor = pd.Timestamp(min(row["time"] for row in batch), unit="ms", tz="UTC") - step
        logger.info("fetched candles via CoinDCX REST", extra={"symbol": symbol, "pair": pair, "rows": len(rows)})
        frame = pd.DataFrame(rows, columns=["time", *OHLCV_COLUMNS[1:]]).rename(columns={"time": "timestamp"})
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="ms", utc=True)
        return normalize_ohlcv(frame)

    def _get_json(self, url: str) -> Any:
        request = urllib.request.Request(url, headers={"User-Agent": "trading-bot/0.1", "Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if isinstance(payload, dict) and payload.get("status") == "error":
            raise RuntimeError(f"CoinDCX API error: {payload.get('message', payload)}")
        return payload
