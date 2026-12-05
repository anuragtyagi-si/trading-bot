"""Candle feeds: streams of closed candles consumed by the simulator."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class CandleEvent:
    """A newly closed candle for ``symbol``; it is the last row of ``history``."""

    symbol: str
    history: pd.DataFrame


def replay_feed(data: dict[str, pd.DataFrame], history_window: int) -> Iterator[CandleEvent]:
    """Replay stored candles in timestamp order across symbols.

    Each event exposes at most ``history_window`` candles ending at the current one, so
    consumers can never see a candle later than the one being delivered.
    """
    schedule = sorted(
        (timestamp, symbol, position)
        for symbol, candles in data.items()
        for position, timestamp in enumerate(candles["timestamp"])
    )
    for _, symbol, position in schedule:
        start = max(0, position + 1 - history_window)
        yield CandleEvent(symbol, data[symbol].iloc[start : position + 1])
