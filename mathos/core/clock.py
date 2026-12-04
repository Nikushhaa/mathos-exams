"""Time source. Everything that depends on "now" or "today" goes through a Clock,
so streaks, due dates and day boundaries are testable with a fake clock.

Study day: the local calendar day, but it starts at 04:00 — studying at 01:30
still counts for the previous evening, so a late session never breaks a streak.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

DAY_BOUNDARY_HOURS = 4


class Clock:
    def now(self) -> datetime:
        """Current local time, timezone-aware."""
        return datetime.now().astimezone()

    def now_iso(self) -> str:
        return self.now().astimezone(timezone.utc).isoformat(timespec="seconds")

    def study_day(self, moment: datetime | None = None) -> date:
        moment = moment or self.now()
        return (moment - timedelta(hours=DAY_BOUNDARY_HOURS)).date()


class FixedClock(Clock):
    """Test clock: starts at a given local time and can be advanced."""

    def __init__(self, start: datetime) -> None:
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone(timedelta(hours=4)))
        self._now = start

    def now(self) -> datetime:
        return self._now

    def advance(self, **kwargs: float) -> None:
        self._now += timedelta(**kwargs)

    def set(self, moment: datetime) -> None:
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=self._now.tzinfo)
        self._now = moment
