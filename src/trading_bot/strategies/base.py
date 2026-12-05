"""Strategy interface.

Strategies are pure functions of *closed* candles: the engine only ever passes history
up to and including the candle that just closed, and any resulting order is filled at
the next candle's open. A strategy therefore cannot look ahead.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

import pandas as pd


class Side(str, Enum):
    """Direction requested by a strategy."""

    BUY = "BUY"
    SELL = "SELL"
    FLAT = "FLAT"
    EXIT_LONG = "EXIT_LONG"
    EXIT_SHORT = "EXIT_SHORT"
    HOLD = "HOLD"


@dataclass(frozen=True)
class Signal:
    """Output of :meth:`Strategy.on_candle`.

    ``BUY``/``SELL`` open a position in that direction (or close an opposite one),
    ``FLAT`` closes any open position, ``EXIT_LONG``/``EXIT_SHORT`` close only a position
    on that side, and ``HOLD`` does nothing. ``size_hint`` scales the risk budget chosen by
    the risk manager and must lie in (0, 1]; it can only shrink a position, never enlarge
    it. ``stop`` and ``target`` are absolute prices, ``trail_distance`` is a price distance
    for a trailing stop and ``max_bars`` is a time stop in candles held.
    """

    side: Side = Side.HOLD
    size_hint: float = 1.0
    stop: float | None = None
    target: float | None = None
    trail_distance: float | None = None
    reason: str = ""
    max_bars: int | None = None

    def __post_init__(self) -> None:
        if not 0 < self.size_hint <= 1:
            raise ValueError("size_hint must be in (0, 1]")
        if self.max_bars is not None and self.max_bars < 1:
            raise ValueError("max_bars must be >= 1")


HOLD = Signal()


class Strategy(ABC):
    """Base class for strategies."""

    name: str

    @property
    @abstractmethod
    def warmup(self) -> int:
        """Minimum number of closed candles needed before a signal can be produced."""

    @abstractmethod
    def on_candle(self, candles: pd.DataFrame) -> Signal:
        """Return a signal given closed candles (unified schema, oldest first).

        The last row is the candle that just closed. Implementations must not mutate
        ``candles`` and must return :data:`HOLD` while fewer than ``warmup`` rows exist.
        """
