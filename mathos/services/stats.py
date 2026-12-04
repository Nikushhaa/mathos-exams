"""Per-topic and per-category statistics built on the mastery model."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.data.repositories import AttemptRepo
from mathos.services.mastery import AttemptFact, MasteryResult, compute_mastery, mastery_label

WEAK_MIN_ATTEMPTS = 3


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


class StatsService:
    def __init__(self, content: ContentLibrary, attempts: AttemptRepo, clock: Clock) -> None:
        self.content = content
        self.attempts = attempts
        self.clock = clock
        self._cache: tuple[Any, dict[str, MasteryResult]] | None = None

    def topic_results(self) -> dict[str, MasteryResult]:
        """Mastery per topic. Cached until the attempts change or the clock moves to another minute
        (one page load asks for it several times; with thousands of attempts that matters)."""
        key = (self.attempts.signature(), self.clock.now().replace(second=0, microsecond=0))
        if self._cache is not None and self._cache[0] == key:
            return self._cache[1]
        result = self._compute_topic_results()
        self._cache = (key, result)
        return result

    def _compute_topic_results(self) -> dict[str, MasteryResult]:
        grouped: dict[str, list[AttemptFact]] = defaultdict(list)
        times: dict[str, list[int]] = defaultdict(list)
        history = self.attempts.history()
        for row in history:
            times[row["topic_id"]].append(row["time_ms"])
        medians = {t: sorted(v)[len(v) // 2] for t, v in times.items() if v}
        for row in history:
            median = medians.get(row["topic_id"], 0)
            grouped[row["topic_id"]].append(AttemptFact(
                answered_at=_parse_time(row["answered_at"]),
                difficulty=row["difficulty"],
                is_correct=bool(row["is_correct"]),
                hints_used=row["hints_used"],
                solution_viewed=bool(row["solution_viewed"]),
                slow=median > 0 and row["time_ms"] > 3 * median,
            ))
        now = self.clock.now()
        return {topic: compute_mastery(facts, now) for topic, facts in grouped.items()}

    def topic_table(self) -> list[dict[str, Any]]:
        results = self.topic_results()
        rows = []
        for topic in self.content.topics.values():
            r = results.get(topic.id)
            rows.append({
                "topic_id": topic.id, "name_ka": topic.name_ka, "category_id": topic.category_id,
                "exam_weight": topic.exam_weight,
                "attempts": r.attempts if r else 0, "correct": r.correct if r else 0,
                "accuracy": round(r.correct / r.attempts, 4) if r and r.attempts else None,
                "mastery": r.mastery if r else 0.0,
                "label_ka": r.label_ka if r else mastery_label(0, 0),
            })
        return rows

    def category_mastery(self, table: list[dict[str, Any]] | None = None) -> dict[str, float]:
        """Weighted by exam weight over ALL topics, so untouched topics honestly count as 0."""
        table = table or self.topic_table()
        sums: dict[str, float] = defaultdict(float)
        weights: dict[str, float] = defaultdict(float)
        for row in table:
            w = max(1, row["exam_weight"])
            sums[row["category_id"]] += w * row["mastery"]
            weights[row["category_id"]] += w
        return {c: round(sums[c] / weights[c], 4) for c in weights}

    def overall_mastery(self, table: list[dict[str, Any]] | None = None) -> float:
        table = table or self.topic_table()
        total_w = sum(max(1, r["exam_weight"]) for r in table)
        return round(sum(max(1, r["exam_weight"]) * r["mastery"] for r in table) / total_w, 4) if total_w else 0.0

    def weakest(self, limit: int = 3, table: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        table = table or self.topic_table()
        started = [r for r in table if r["attempts"] >= WEAK_MIN_ATTEMPTS]
        return sorted(started, key=lambda r: (r["mastery"], -r["exam_weight"]))[:limit]
