"""Phase 7: the progress & statistics page — one aggregate, computed from the
``attempts`` and ``study_sessions`` tables (the source of truth), so every
number on the page can be recomputed (and is, in the replay tests)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.data.db import Database
from mathos.generators import DIFFICULTY_NAMES_KA, by_topic
from mathos.services.profile import ProfileService
from mathos.services.stats import StatsService

RANGES = {"week": 7, "month": 30, "all": None}
HEATMAP_WEEKS = 26


class ProgressService:
    def __init__(self, content: ContentLibrary, db: Database, profile: ProfileService, stats: StatsService,
                 clock: Clock) -> None:
        self.content = content
        self.db = db
        self.profile = profile
        self.stats = stats
        self.clock = clock

    # ------------------------------------------------------------------ main
    def build(self, range_key: str = "month") -> dict[str, Any]:
        self.profile.require()
        if range_key not in RANGES:
            range_key = "month"
        today = self.profile.today()
        results = self.stats.topic_results()
        table = self.stats.topic_table()
        practicable = by_topic()

        topics = []
        for row in table:
            r = results.get(row["topic_id"])
            last = self.db.scalar("SELECT MAX(answered_at) FROM attempts WHERE topic_id = ?", (row["topic_id"],))
            avg = self.db.scalar("SELECT AVG(time_ms) FROM attempts WHERE topic_id = ?", (row["topic_id"],))
            topics.append({**row,
                           "ceiling": r.ceiling if r else 0,
                           "retention": r.retention if r else None,
                           "avg_time_s": round((avg or 0) / 1000, 1) if r else None,
                           "last_practiced": last,
                           "has_practice": row["topic_id"] in practicable})

        cat_mastery = self.stats.category_mastery(table)
        categories = []
        for cat in self.content.categories.values():
            rows = [t for t in topics if t["category_id"] == cat.id]
            att = sum(t["attempts"] for t in rows)
            cor = sum(t["correct"] for t in rows)
            categories.append({"id": cat.id, "name_ka": cat.name_ka, "mastery": cat_mastery.get(cat.id, 0.0),
                               "topics": len(rows), "started": sum(1 for t in rows if t["attempts"]),
                               "mastered": sum(1 for t in rows if t["mastery"] >= 0.9),
                               "attempts": att, "accuracy": round(cor / att, 4) if att else None})

        started = [t for t in topics if t["attempts"] >= 3]
        strongest = sorted(started, key=lambda t: -t["mastery"])[:5]
        weakest = sorted(started, key=lambda t: t["mastery"])[:5]

        return {
            "range": range_key,
            "today": today.isoformat(),
            "overview": self._overview(topics),
            "series": self._series(today, RANGES[range_key]),
            "heatmap": self._heatmap(today),
            "categories": categories,
            "topics": topics,
            "difficulty": self._difficulty_profile(),
            "strongest": strongest,
            "weakest": weakest,
            "labels": {"levels": {"სუსტი": "< 40%", "ვითარდება": "40–69%", "კარგი": "70–89%", "ოსტატი": "≥ 90%"}},
        }

    # --------------------------------------------------------------- pieces
    def _overview(self, topics: list[dict[str, Any]]) -> dict[str, Any]:
        summary = self.profile.summary()
        totals = summary["totals"]
        days_active = int(self.db.scalar(
            "SELECT COUNT(*) FROM (SELECT study_day FROM attempts UNION SELECT study_day FROM study_sessions "
            "WHERE active_seconds > 0)"))
        xp_from_practice = int(self.db.scalar("SELECT COALESCE(SUM(xp_awarded), 0) FROM attempts"))
        return {
            "overall_mastery": self.stats.overall_mastery(),
            "attempted": totals["attempted"], "correct": totals["correct"], "accuracy": summary["accuracy"],
            "study_seconds": summary["study_seconds_total"], "days_active": days_active,
            "streak": summary["streak"], "streak_best": summary["streak_best"], "level": summary["level"],
            "xp_from_practice": xp_from_practice,
            "topics_total": len(topics),
            "topics_started": sum(1 for t in topics if t["attempts"]),
            "topics_mastered": sum(1 for t in topics if t["mastery"] >= 0.9),
            "hints_used": int(self.db.scalar("SELECT COALESCE(SUM(hints_used), 0) FROM attempts")),
            "solutions_viewed": int(self.db.scalar("SELECT COALESCE(SUM(solution_viewed), 0) FROM attempts")),
        }

    def _first_day(self) -> date | None:
        first = self.db.scalar("SELECT MIN(d) FROM (SELECT MIN(study_day) d FROM attempts "
                               "UNION ALL SELECT MIN(study_day) FROM study_sessions WHERE active_seconds > 0)")
        return date.fromisoformat(first) if first else None

    def _per_day(self, since: date) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = defaultdict(lambda: {"attempted": 0, "correct": 0, "xp": 0, "seconds": 0})
        for r in self.db.query("SELECT study_day, COUNT(*) n, COALESCE(SUM(is_correct), 0) c, "
                               "COALESCE(SUM(xp_awarded), 0) x FROM attempts WHERE study_day >= ? GROUP BY study_day",
                               (since.isoformat(),)):
            out[r["study_day"]].update(attempted=int(r["n"]), correct=int(r["c"]), xp=int(r["x"]))
        for r in self.db.query("SELECT study_day, SUM(active_seconds) s FROM study_sessions WHERE study_day >= ? "
                               "GROUP BY study_day", (since.isoformat(),)):
            out[r["study_day"]]["seconds"] = int(r["s"] or 0)
        return out

    def _series(self, today: date, days: int | None) -> dict[str, Any]:
        if days is None:
            first = self._first_day() or today
            days = max(7, (today - first).days + 1)
        since = today - timedelta(days=days - 1)
        per = self._per_day(since)
        points = []
        for i in range(days):
            d = (since + timedelta(days=i)).isoformat()
            row = per.get(d, {"attempted": 0, "correct": 0, "xp": 0, "seconds": 0})
            points.append({"day": d, **row})
        active_days = sum(1 for p in points if p["attempted"] or p["seconds"] >= 300)
        bucket = "day"
        if days > 62:                       # long ranges → weekly buckets so bars stay readable
            bucket = "week"
            weekly: list[dict[str, Any]] = []
            for i in range(0, len(points), 7):
                chunk = points[i:i + 7]
                weekly.append({"day": chunk[0]["day"], "to": chunk[-1]["day"],
                               **{k: sum(p[k] for p in chunk) for k in ("attempted", "correct", "xp", "seconds")}})
            points = weekly
        att = sum(p["attempted"] for p in points)
        cor = sum(p["correct"] for p in points)
        return {"bucket": bucket, "points": points,
                "totals": {"attempted": att, "correct": cor, "accuracy": round(cor / att, 4) if att else None,
                           "seconds": sum(p["seconds"] for p in points), "xp": sum(p["xp"] for p in points),
                           "active_days": active_days}}

    def _heatmap(self, today: date) -> dict[str, Any]:
        # columns = weeks (Monday-first), the last column contains today
        start = today - timedelta(days=today.weekday()) - timedelta(weeks=HEATMAP_WEEKS - 1)
        per = self._per_day(start)
        cells = []
        for i in range((today - start).days + 1):
            d = start + timedelta(days=i)
            row = per.get(d.isoformat(), {"attempted": 0, "correct": 0, "seconds": 0, "xp": 0})
            score = row["attempted"] + row["seconds"] // 120          # 1 problem ≈ 2 minutes of study
            cells.append({"day": d.isoformat(), "week": i // 7, "weekday": d.weekday(), "attempted": row["attempted"],
                          "minutes": row["seconds"] // 60, "score": score})
        top = max([c["score"] for c in cells] + [1])
        for c in cells:   # 0..4 intensity, relative to the student's own busiest day
            c["level"] = 0 if c["score"] == 0 else min(4, 1 + int(3 * c["score"] / top))
        return {"weeks": HEATMAP_WEEKS, "start": start.isoformat(), "cells": cells}

    def _difficulty_profile(self) -> list[dict[str, Any]]:
        rows = {int(r["difficulty"]): r for r in self.db.query(
            "SELECT difficulty, COUNT(*) n, COALESCE(SUM(is_correct), 0) c, AVG(time_ms) t FROM attempts "
            "GROUP BY difficulty")}
        out = []
        for lvl, name in DIFFICULTY_NAMES_KA.items():
            r = rows.get(lvl)
            n = int(r["n"]) if r else 0
            c = int(r["c"]) if r else 0
            out.append({"level": lvl, "name_ka": name, "attempted": n, "correct": c,
                        "accuracy": round(c / n, 4) if n else None,
                        "avg_time_s": round((r["t"] or 0) / 1000, 1) if r else None})
        return out
