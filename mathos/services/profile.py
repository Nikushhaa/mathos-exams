"""Local profile: identity, XP/level, daily goal, streak, study time, activity feed.

Streak rules
------------
* A study day counts when the student solves at least one problem **or**
  studies actively for at least 5 minutes (reading formulas/lessons counts).
* Consecutive study days increase the streak. Missing exactly one day can be
  covered by a *streak freeze*: one is earned for every 7 consecutive days
  (max 2 stored). Missing more than that resets the streak to 1.
* Study days start at 04:00 local time (see :mod:`mathos.core.clock`).
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError
from mathos.data.repositories import ActivityRepo, AttemptRepo, ProfileRepo, ProfileRow, SessionRepo
from mathos.services.progression import level_info

log = logging.getLogger(__name__)

MIN_STUDY_SECONDS = 5 * 60
MAX_HEARTBEAT_SECONDS = 60
MAX_FREEZES = 2


class ProfileError(MathOSError):
    code = "profile_error"


class NoProfileError(MathOSError):
    code = "no_profile"

    def __init__(self) -> None:
        super().__init__("profile not created", message_ka="ჯერ პროფილი შექმენი.")


def _validate_name(name: str) -> str:
    name = " ".join(str(name or "").split())
    if not 1 <= len(name) <= 40:
        raise ProfileError("bad name", message_ka="სახელი უნდა შედგებოდეს 1–40 სიმბოლოსგან.")
    return name


def _validate_goal(goal: Any) -> int:
    try:
        goal = int(goal)
    except (TypeError, ValueError):
        raise ProfileError("bad goal", message_ka="დღის მიზანი უნდა იყოს რიცხვი.") from None
    if not 1 <= goal <= 100:
        raise ProfileError("bad goal", message_ka="დღის მიზანი უნდა იყოს 1-დან 100-მდე.")
    return goal


class ProfileService:
    def __init__(self, profiles: ProfileRepo, sessions: SessionRepo, attempts: AttemptRepo,
                 activity: ActivityRepo, clock: Clock) -> None:
        self.profiles = profiles
        self.sessions = sessions
        self.attempts = attempts
        self.activity = activity
        self.clock = clock
        self._app_session_id: int | None = None
        self._app_session_day: str | None = None

    # ------------------------------------------------------------- basics
    def exists(self) -> bool:
        return self.profiles.get() is not None

    def require(self) -> ProfileRow:
        row = self.profiles.get()
        if row is None:
            raise NoProfileError()
        return row

    def create(self, name: str, daily_goal: Any = 10) -> dict[str, Any]:
        if self.exists():
            raise ProfileError("exists", message_ka="პროფილი უკვე არსებობს.")
        self.profiles.create(_validate_name(name), _validate_goal(daily_goal), self.clock.now_iso())
        self.log("profile_created")
        log.info("Profile created")
        return self.summary()

    def update(self, name: Any = None, daily_goal: Any = None) -> dict[str, Any]:
        self.require()
        fields: dict[str, Any] = {}
        if name is not None:
            fields["name"] = _validate_name(name)
        if daily_goal is not None:
            fields["daily_goal"] = _validate_goal(daily_goal)
        self.profiles.update(**fields)
        return self.summary()

    # -------------------------------------------------------------- XP
    def add_xp(self, amount: int) -> dict[str, Any]:
        """Add XP; returns level info plus ``leveled_up`` for the UI celebration."""
        row = self.require()
        before = level_info(row.xp).level
        new_xp = max(0, row.xp + int(amount))
        self.profiles.update(xp=new_xp)
        info = level_info(new_xp).to_dict()
        info["leveled_up"] = info["level"] > before
        if info["leveled_up"]:
            self.log("level_up", str(info["level"]))
        return info

    # ----------------------------------------------------------- streak
    def today(self) -> date:
        return self.clock.study_day()

    def register_study_day(self, day: date | None = None) -> None:
        """Mark ``day`` (default: today) as a study day and update the streak."""
        row = self.require()
        day = day or self.today()
        last = date.fromisoformat(row.last_study_day) if row.last_study_day else None
        if last is not None and day <= last:
            return  # already counted (or clock went backwards)

        streak, freezes = row.streak_current, row.streak_freezes
        gap = (day - last).days if last else None
        if gap == 1:
            streak += 1
        elif gap == 2 and freezes > 0:
            freezes -= 1
            streak += 1
            self.log("streak_freeze_used")
        else:
            streak = 1
        if streak > 0 and streak % 7 == 0:
            freezes = min(MAX_FREEZES, freezes + 1)
        best = max(row.streak_best, streak)
        self.profiles.update(streak_current=streak, streak_best=best, streak_freezes=freezes,
                             last_study_day=day.isoformat())
        if streak in (3, 7, 14, 30, 60, 100):
            self.log("streak_milestone", str(streak))

    def effective_streak(self, row: ProfileRow | None = None) -> int:
        """Streak as it stands today: 0 if it has already been broken."""
        row = row or self.require()
        if not row.last_study_day:
            return 0
        gap = (self.today() - date.fromisoformat(row.last_study_day)).days
        if gap <= 1:
            return row.streak_current
        if gap == 2 and row.streak_freezes > 0:
            return row.streak_current
        return 0

    def studied_today(self, row: ProfileRow | None = None) -> bool:
        row = row or self.require()
        return row.last_study_day == self.today().isoformat()

    # ------------------------------------------------------ study time
    def heartbeat(self, seconds: Any) -> dict[str, Any]:
        """Called by the UI while the window is visible and the student is active."""
        self.require()
        try:
            seconds = int(seconds)
        except (TypeError, ValueError):
            seconds = 0
        seconds = max(0, min(MAX_HEARTBEAT_SECONDS, seconds))
        day = self.today().isoformat()
        if self._app_session_id is None or self._app_session_day != day:
            self._app_session_id = self.sessions.open("app", day, self.clock.now_iso())
            self._app_session_day = day
        if seconds:
            self.sessions.add_active(self._app_session_id, seconds, self.clock.now_iso())
        today_seconds = self.sessions.seconds_on(day)
        if today_seconds >= MIN_STUDY_SECONDS and not self.studied_today():
            self.register_study_day()
        return {"today_seconds": today_seconds}

    # -------------------------------------------------------- activity
    def log(self, kind: str, ref_id: str | None = None, detail: dict | None = None) -> None:
        self.activity.add(self.clock.now_iso(), self.today().isoformat(), kind, ref_id, detail)

    # --------------------------------------------------------- summary
    def summary(self) -> dict[str, Any]:
        row = self.require()
        totals = self.attempts.totals()
        attempted = totals["attempted"]
        today = self.today().isoformat()
        return {
            "name": row.name,
            "created_at": row.created_at,
            "daily_goal": row.daily_goal,
            "level": level_info(row.xp).to_dict(),
            "streak": self.effective_streak(row),
            "streak_best": row.streak_best,
            "streak_freezes": row.streak_freezes,
            "studied_today": row.last_study_day == today,
            "totals": totals,
            "accuracy": round(totals["correct"] / attempted, 4) if attempted else None,
            "study_seconds_total": self.sessions.seconds_total(),
            "study_seconds_today": self.sessions.seconds_on(today),
            "today": {**self.attempts.count_on(today), "day": today},
        }

    def week_activity(self, days: int = 7) -> list[dict[str, Any]]:
        today = self.today()
        start = today - timedelta(days=days - 1)
        seconds = self.sessions.seconds_by_day(start.isoformat())
        solved = self.attempts.by_day(start.isoformat())
        out = []
        for i in range(days):
            d = (start + timedelta(days=i)).isoformat()
            out.append({"day": d, "seconds": seconds.get(d, 0),
                        "attempted": solved.get(d, {}).get("attempted", 0),
                        "correct": solved.get(d, {}).get("correct", 0)})
        return out
