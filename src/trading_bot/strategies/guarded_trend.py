"""S4: trend strategy with a scheduled-event guard (gold) and a funding guard (crypto perpetuals).

The guards are overlays, not signals: they can only block or shrink entries of the base
strategy and never touch exits. Each guard must show incremental out-of-sample value
over the unguarded base strategy, otherwise it should be switched off.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pandas as pd

from trading_bot.data.schema import FUNDING_COLUMN
from trading_bot.strategies.base import HOLD, Side, Signal, Strategy

ENTRY_SIDES = (Side.BUY, Side.SELL)


class EventGuard:
    """Blocks or shrinks entries whose fill candle overlaps a scheduled-event window.

    ``events`` are UTC timestamps of releases such as US CPI, NFP and FOMC decisions.
    The list is a stub maintained by hand, like the exchange holiday list.
    """

    def __init__(
        self,
        events: list[str] | None = None,
        minutes_before: float = 30.0,
        minutes_after: float = 30.0,
        size_scalar: float = 0.0,
        asset_classes: list[str] | None = None,
    ) -> None:
        if minutes_before < 0 or minutes_after < 0 or not 0 <= size_scalar <= 1:
            raise ValueError("event_guard: minutes must be >= 0 and size_scalar within [0, 1]")
        self.events = sorted(pd.Timestamp(event, tz="UTC") for event in events or [])
        self.before = pd.Timedelta(minutes=minutes_before)
        self.after = pd.Timedelta(minutes=minutes_after)
        self.size_scalar = size_scalar
        self.asset_classes = tuple(asset_classes) if asset_classes is not None else ("gold",)

    def applies_to(self, asset_class: str) -> bool:
        """True if this guard covers instruments of ``asset_class``."""
        return asset_class in self.asset_classes

    def event_in(self, start: pd.Timestamp, end: pd.Timestamp) -> pd.Timestamp | None:
        """Return the first event whose guard window overlaps ``[start, end)``."""
        for event in self.events:
            if event - self.before < end and event + self.after > start:
                return event
        return None


class FundingGuard:
    """Blocks or shrinks entries when funding is extreme against the trade direction.

    A long is guarded when the latest funding rate exceeds ``max_adverse_rate_pct``
    (percent per funding interval), a short when it is below the negative of it.
    Inactive when the candles carry no ``funding_rate`` column.
    """

    def __init__(self, max_adverse_rate_pct: float = 0.05, size_scalar: float = 0.0) -> None:
        if max_adverse_rate_pct <= 0 or not 0 <= size_scalar <= 1:
            raise ValueError("funding_guard: max_adverse_rate_pct > 0 and size_scalar within [0, 1] required")
        self.max_adverse_rate_pct = max_adverse_rate_pct
        self.size_scalar = size_scalar

    def adverse_rate(self, candles: pd.DataFrame, direction: int) -> float | None:
        """Return the latest funding rate if it is extreme against ``direction``."""
        if FUNDING_COLUMN not in candles.columns:
            return None
        rate = float(candles[FUNDING_COLUMN].iloc[-1])
        return rate if rate * direction > self.max_adverse_rate_pct else None


class GuardedTrendStrategy(Strategy):
    """Wraps a base strategy and applies the event and funding guards to its entries."""

    name = "guarded_trend"

    def __init__(
        self,
        base: Strategy,
        asset_class: str,
        event_guard: dict[str, Any] | None = None,
        funding_guard: dict[str, Any] | None = None,
    ) -> None:
        self.base = base
        guard = EventGuard(**event_guard) if event_guard is not None else None
        self.event_guard = guard if guard is not None and guard.applies_to(asset_class) else None
        self.funding_guard = FundingGuard(**funding_guard) if funding_guard is not None else None

    @property
    def warmup(self) -> int:
        return self.base.warmup

    def on_candle(self, candles: pd.DataFrame) -> Signal:
        signal = self.base.on_candle(candles)
        if signal.side not in ENTRY_SIDES:
            return signal
        direction = 1 if signal.side is Side.BUY else -1
        scalar, notes = 1.0, []
        if self.event_guard is not None and len(candles) >= 2:
            stamps = candles["timestamp"]
            step = stamps.diff().min()
            fill_open = stamps.iloc[-1] + step
            event = self.event_guard.event_in(fill_open, fill_open + step)
            if event is not None:
                scalar *= self.event_guard.size_scalar
                notes.append(f"event guard ({event:%Y-%m-%d %H:%M} UTC)")
        if self.funding_guard is not None:
            rate = self.funding_guard.adverse_rate(candles, direction)
            if rate is not None:
                scalar *= self.funding_guard.size_scalar
                notes.append(f"funding guard ({rate:+.4f}% per interval)")
        if not notes:
            return signal
        if scalar <= 0:
            return HOLD
        return replace(signal, size_hint=signal.size_hint * scalar, reason=f"{signal.reason}; reduced by {', '.join(notes)}")
