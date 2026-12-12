"""Time source. Services ask a Clock instead of datetime.now(), so tests can fix the date."""

from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo


class Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)

    def today_in(self, timezone: str) -> date:
        return self.now().astimezone(ZoneInfo(timezone)).date()


class FixedClock(Clock):
    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment
