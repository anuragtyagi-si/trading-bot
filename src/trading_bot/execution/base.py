"""Thin exchange adapter interface.

Every venue implements the same five calls. In this scaffold only public market data is
implemented anywhere; all order and balance methods raise ``NotImplementedError`` so no
code path can reach a real order endpoint.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class OrderRequest:
    """Venue-neutral order description."""

    symbol: str
    side: str
    quantity: float
    order_type: str = "market"
    price: float | None = None
    client_order_id: str | None = None


class ExchangeAdapter(ABC):
    """Interface every exchange/broker adapter conforms to."""

    name: str

    @abstractmethod
    def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int = 500, since: pd.Timestamp | None = None
    ) -> pd.DataFrame:
        """Return up to ``limit`` candles in the unified OHLCV schema (public data)."""

    @abstractmethod
    def get_balance(self) -> dict[str, float]:
        """Return free balances keyed by currency."""

    @abstractmethod
    def create_order(self, order: OrderRequest) -> str:
        """Submit ``order`` and return the venue order id."""

    @abstractmethod
    def cancel_order(self, order_id: str, symbol: str) -> None:
        """Cancel an open order."""

    @abstractmethod
    def fetch_order_status(self, order_id: str, symbol: str) -> dict[str, Any]:
        """Return the venue's view of an order (status, filled quantity, average price)."""


class StubAdapter(ExchangeAdapter):
    """Interface-conforming placeholder: every call explains why it is unavailable."""

    venue: str
    notes: str

    def _unavailable(self, operation: str) -> NotImplementedError:
        return NotImplementedError(f"{self.venue} adapter: {operation} is not implemented. {self.notes}")

    def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int = 500, since: pd.Timestamp | None = None
    ) -> pd.DataFrame:
        raise self._unavailable("fetch_ohlcv")

    def get_balance(self) -> dict[str, float]:
        raise self._unavailable("get_balance")

    def create_order(self, order: OrderRequest) -> str:
        raise self._unavailable("create_order")

    def cancel_order(self, order_id: str, symbol: str) -> None:
        raise self._unavailable("cancel_order")

    def fetch_order_status(self, order_id: str, symbol: str) -> dict[str, Any]:
        raise self._unavailable("fetch_order_status")
