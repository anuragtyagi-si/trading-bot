"""Delta Exchange India adapter: public market data only (paper adapter).

Delta Exchange India is the primary crypto leg in the research packs: perpetual futures
on BTC and ETH that are margined and settled through INR. Contracts are *quoted* in USD
(``BTCUSD``, ``ETHUSD``); the exchange converts margin and PnL to INR at its own fixed
rate, which this scaffold does not model.

Public candles and funding history are fetched from the documented REST endpoint with no
credentials. Balance and order methods are intentionally not implemented: all execution
is simulated by the paper engine.
"""

from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request
from typing import Any

import pandas as pd

from trading_bot.data.schema import FUNDING_COLUMN, OHLCV_COLUMNS, normalize_ohlcv, timeframe_to_timedelta
from trading_bot.execution.base import ExchangeAdapter, OrderRequest

logger = logging.getLogger(__name__)

CANDLES_URL = "https://api.india.delta.exchange/v2/history/candles"
SUPPORTED_TIMEFRAMES = ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "1d", "1w")
MAX_CANDLES_PER_REQUEST = 2000
FUNDING_PREFIX = "FUNDING:"
TRADING_DISABLED = (
    "Delta Exchange India adapter: private endpoints are not implemented. This scaffold is paper-only; "
    "use the paper engine and complete the README roadmap gates before adding live order routing."
)


class DeltaIndiaAdapter(ExchangeAdapter):
    """Public candles (with funding rates) for Delta Exchange India perpetuals."""

    name = "delta_india"

    def __init__(self, timeout_seconds: float = 20.0) -> None:
        self.timeout_seconds = timeout_seconds

    def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int = 500, since: pd.Timestamp | None = None
    ) -> pd.DataFrame:
        """Return candles for e.g. ``BTC/USD:PERP`` with a ``funding_rate`` column.

        ``funding_rate`` is the venue's funding series (percent per funding interval)
        sampled at the same resolution; candles without a funding print carry the last
        known rate.
        """
        if timeframe not in SUPPORTED_TIMEFRAMES:
            raise ValueError(f"Delta Exchange India candles support {SUPPORTED_TIMEFRAMES}, not '{timeframe}'")
        product = self.product_symbol(symbol)
        step = timeframe_to_timedelta(timeframe)
        end = pd.Timestamp.now(tz="UTC") if since is None else min(pd.Timestamp.now(tz="UTC"), since + step * limit)
        start = since if since is not None else end - step * limit
        prices = self._fetch_series(product, timeframe, start, end, step)
        if prices.empty:
            return normalize_ohlcv(prices)
        funding = self._fetch_series(FUNDING_PREFIX + product, timeframe, start, end, step)
        candles = prices.merge(
            funding[["timestamp", "close"]].rename(columns={"close": FUNDING_COLUMN}), on="timestamp", how="left"
        )
        candles[FUNDING_COLUMN] = candles.sort_values("timestamp")[FUNDING_COLUMN].ffill()
        logger.info("fetched candles via Delta India REST", extra={"symbol": symbol, "rows": len(candles)})
        return normalize_ohlcv(candles).tail(limit).reset_index(drop=True)

    def get_balance(self) -> dict[str, float]:
        raise NotImplementedError(TRADING_DISABLED)

    def create_order(self, order: OrderRequest) -> str:
        raise NotImplementedError(TRADING_DISABLED)

    def cancel_order(self, order_id: str, symbol: str) -> None:
        raise NotImplementedError(TRADING_DISABLED)

    def fetch_order_status(self, order_id: str, symbol: str) -> dict[str, Any]:
        raise NotImplementedError(TRADING_DISABLED)

    @staticmethod
    def product_symbol(symbol: str) -> str:
        """Translate ``BASE/QUOTE:PERP`` into Delta's product symbol, e.g. ``BTCUSD``."""
        pair, _, kind = symbol.partition(":")
        base, _, quote = pair.partition("/")
        if kind != "PERP" or not base or not quote:
            raise ValueError(f"Delta Exchange India symbols look like 'BTC/USD:PERP', got '{symbol}'")
        return f"{base}{quote}"

    def _fetch_series(
        self, product: str, timeframe: str, start: pd.Timestamp, end: pd.Timestamp, step: pd.Timedelta
    ) -> pd.DataFrame:
        """Page forward through ``[start, end]`` in windows the endpoint can serve in one call."""
        rows: list[dict[str, float]] = []
        cursor = start
        while cursor < end:
            window_end = min(end, cursor + step * MAX_CANDLES_PER_REQUEST)
            query = {
                "resolution": timeframe,
                "symbol": product,
                "start": int(cursor.timestamp()),
                "end": int(window_end.timestamp()),
            }
            rows.extend(self._get_json(f"{CANDLES_URL}?{urllib.parse.urlencode(query)}"))
            cursor = window_end
        frame = pd.DataFrame(rows, columns=["time", *OHLCV_COLUMNS[1:]]).rename(columns={"time": "timestamp"})
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], unit="s", utc=True)
        return frame.drop_duplicates(subset="timestamp")

    def _get_json(self, url: str) -> list[dict[str, float]]:
        request = urllib.request.Request(url, headers={"User-Agent": "trading-bot/0.1", "Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not payload.get("success"):
            raise RuntimeError(f"Delta Exchange India API error: {payload.get('error', payload)}")
        return payload["result"]
