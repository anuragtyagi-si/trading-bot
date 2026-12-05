"""Trading-session calendars used to gate simulated fills."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, time
from zoneinfo import ZoneInfo

import pandas as pd

DAILY_OR_LONGER = pd.Timedelta(days=1)


class SessionCalendar(ABC):
    """Decides whether a candle starting at a given instant is tradable."""

    @abstractmethod
    def is_open(self, timestamp: pd.Timestamp, timeframe: pd.Timedelta) -> bool:
        """Return True if a candle opening at ``timestamp`` (UTC) may be filled against."""


class AlwaysOpenCalendar(SessionCalendar):
    """24x7 markets such as spot crypto."""

    def is_open(self, timestamp: pd.Timestamp, timeframe: pd.Timedelta) -> bool:
        return True


@dataclass(frozen=True)
class WeeklySessionCalendar(SessionCalendar):
    """Fixed daily session on given weekdays, e.g. MCX 09:00-23:30 IST Monday-Friday.

    This is a stub calendar: ``holidays`` must be maintained by hand from exchange
    circulars, and special sessions (Muhurat trading, DST-driven close changes) are
    not modelled.
    """

    timezone: str
    open_time: time
    close_time: time
    weekdays: frozenset[int] = frozenset({0, 1, 2, 3, 4})
    holidays: frozenset[date] = field(default_factory=frozenset)

    def is_trading_day(self, day: date) -> bool:
        """Return True if the exchange trades on local calendar date ``day``."""
        return day.weekday() in self.weekdays and day not in self.holidays

    def is_open(self, timestamp: pd.Timestamp, timeframe: pd.Timedelta) -> bool:
        local = timestamp.tz_convert(ZoneInfo(self.timezone))
        if not self.is_trading_day(local.date()):
            return False
        if timeframe >= DAILY_OR_LONGER:
            return True
        return self.open_time <= local.time() < self.close_time
