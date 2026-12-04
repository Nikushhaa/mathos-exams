"""Achievements: definitions live in content/achievements.json, unlocks in the DB.

``evaluate()`` is called after anything that can change the numbers (answers,
streak updates, reviews). Unlocks are idempotent.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from mathos.core.clock import Clock
from mathos.data.repositories import AchievementRepo

log = logging.getLogger(__name__)

CONDITION_TYPES = {"correct_total", "streak", "accuracy", "category_mastery", "formulas_learned",
                   "missions_completed", "mistakes_fixed", "hard_solved", "reviews_done",
                   "exams_completed", "exam_best_percent"}


COUNTERS = {"formulas_learned", "missions_completed", "mistakes_fixed", "hard_solved", "reviews_done",
            "exams_completed", "exam_best_percent"}


@dataclass(frozen=True)
class Achievement:
    id: str
    name_ka: str
    description_ka: str
    icon: str
    condition: dict[str, Any]


def load_achievements(path: Path) -> list[Achievement]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = [Achievement(a["id"], a["name_ka"], a["description_ka"], a.get("icon", "trophy"), a["condition"])
             for a in data["achievements"]]
    ids = [a.id for a in items]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate achievement id")
    for a in items:
        if a.condition.get("type") not in CONDITION_TYPES:
            raise ValueError(f"achievement {a.id}: unknown condition {a.condition}")
    return items


@dataclass
class ProgressSnapshot:
    correct_total: int
    attempted_total: int
    streak: int
    category_mastery: dict[str, float]
    formulas_learned: int
    missions_completed: int = 0
    mistakes_fixed: int = 0
    hard_solved: int = 0          # correct answers at difficulty 6 without the solution
    reviews_done: int = 0
    exams_completed: int = 0
    exam_best_percent: float = 0.0

    def counter(self, kind: str) -> int:
        return getattr(self, kind)


def is_met(cond: dict[str, Any], s: ProgressSnapshot) -> bool:
    kind = cond["type"]
    if kind == "correct_total":
        return s.correct_total >= cond["value"]
    if kind == "streak":
        return s.streak >= cond["value"]
    if kind == "accuracy":
        return (s.attempted_total >= cond.get("min_attempts", 1)
                and s.correct_total / s.attempted_total >= cond["value"])
    if kind == "category_mastery":
        return s.category_mastery.get(cond["category"], 0.0) >= cond["value"]
    if kind in COUNTERS:
        return s.counter(kind) >= cond["value"]
    return False


def progress_toward(cond: dict[str, Any], s: ProgressSnapshot) -> float:
    kind = cond["type"]
    if kind == "correct_total":
        return min(1.0, s.correct_total / cond["value"])
    if kind == "streak":
        return min(1.0, s.streak / cond["value"])
    if kind == "accuracy":
        if s.attempted_total < cond.get("min_attempts", 1):
            return min(1.0, s.attempted_total / cond.get("min_attempts", 1)) * 0.5
        return min(1.0, (s.correct_total / s.attempted_total) / cond["value"])
    if kind == "category_mastery":
        return min(1.0, s.category_mastery.get(cond["category"], 0.0) / cond["value"])
    if kind in COUNTERS:
        return min(1.0, s.counter(kind) / cond["value"])
    return 0.0


class AchievementService:
    def __init__(self, definitions: list[Achievement], repo: AchievementRepo, clock: Clock,
                 snapshot: Callable[[], ProgressSnapshot]) -> None:
        self.definitions = definitions
        self.repo = repo
        self.clock = clock
        self.snapshot = snapshot

    def evaluate(self) -> list[dict[str, Any]]:
        unlocked = self.repo.unlocked()
        snap = self.snapshot()
        new = []
        for a in self.definitions:
            if a.id not in unlocked and is_met(a.condition, snap) and self.repo.unlock(a.id, self.clock.now_iso()):
                log.info("Achievement unlocked: %s", a.id)
                new.append({"id": a.id, "name_ka": a.name_ka, "icon": a.icon})
        return new

    def overview(self) -> list[dict[str, Any]]:
        unlocked = self.repo.unlocked()
        snap = self.snapshot()
        return [{"id": a.id, "name_ka": a.name_ka, "description_ka": a.description_ka, "icon": a.icon,
                 "unlocked_at": unlocked.get(a.id),
                 "progress": 1.0 if a.id in unlocked else round(progress_toward(a.condition, snap), 3)}
                for a in self.definitions]
