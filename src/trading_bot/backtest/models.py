"""Value objects shared by the backtester and the paper engine."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import pandas as pd


class OrderAction(str, Enum):
    """What a queued order does when it fills at the next open."""

    OPEN = "OPEN"
    CLOSE = "CLOSE"


@dataclass
class PendingOrder:
    """An order decided on a closed candle, waiting for the next tradable open."""

    symbol: str
    action: OrderAction
    side: int
    quantity: float
    reason: str
    created_at: pd.Timestamp
    stop: float | None = None
    target: float | None = None
    trail_distance: float | None = None
    max_bars: int | None = None


@dataclass
class Position:
    """An open position. ``side`` is +1 (long) or -1 (short); quantity is always positive."""

    symbol: str
    side: int
    quantity: float
    entry_price: float
    entry_time: pd.Timestamp
    entry_fee: float
    entry_tds: float
    stop: float | None
    target: float | None
    trail_distance: float | None
    strategy: str
    entry_gst: float = 0.0
    entry_slippage: float = 0.0
    initial_risk: float = 0.0
    funding: float = 0.0
    max_bars: int | None = None
    bars_held: int = 0


@dataclass(frozen=True)
class Fill:
    """A single simulated execution."""

    order_id: str
    timestamp: pd.Timestamp
    symbol: str
    side: str
    quantity: float
    price: float
    fee: float
    tds: float
    is_entry: bool
    reason: str
    strategy: str
    mode: str
    gst: float = 0.0
    slippage: float = 0.0


@dataclass(frozen=True)
class Trade:
    """A closed round trip.

    ``net_pnl`` (Ledger A, pre-tax) is gross PnL minus fees, GST, funding paid and any TDS
    charged to equity. ``post_tax_pnl`` (Ledger B) replaces the creditable TDS with the
    estimated income tax: gross minus fees, GST, funding and ``estimated_tax``.
    ``slippage`` is the cost of slippage and tick rounding already inside ``gross_pnl``.
    ``initial_risk`` is the planned loss to the initial stop, the unit of R multiples.
    """

    symbol: str
    side: str
    quantity: float
    entry_time: pd.Timestamp
    entry_price: float
    exit_time: pd.Timestamp
    exit_price: float
    gross_pnl: float
    fees: float
    tds: float
    net_pnl: float
    exit_reason: str
    strategy: str
    gst: float = 0.0
    funding: float = 0.0
    slippage: float = 0.0
    initial_risk: float = 0.0
    estimated_tax: float = 0.0
    post_tax_pnl: float = 0.0

    @property
    def r_multiple(self) -> float:
        """Net PnL in units of initial risk (0 when the initial risk is unknown)."""
        return self.net_pnl / self.initial_risk if self.initial_risk > 0 else 0.0
