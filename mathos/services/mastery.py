"""Mastery model (ARCHITECTURE.md §9) — pure functions over an attempt history.

Kept free of I/O so it can be replayed in tests and recomputed at any time
from the ``attempts`` table (the source of truth).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

DECAY = 0.9         # weight of an attempt drops ×0.9 per newer attempt (half-life ≈ 6.6 attempts)
CONFIDENCE_SCALE = 6.0
INITIAL_STABILITY = 2.0


@dataclass(frozen=True)
class AttemptFact:
    answered_at: datetime
    difficulty: int
    is_correct: bool
    hints_used: int = 0
    solution_viewed: bool = False
    slow: bool = False


@dataclass(frozen=True)
class MasteryResult:
    mastery: float          # 0..1
    performance: float      # EWMA of attempt scores
    confidence: float       # evidence weight from number of attempts
    ceiling: int            # highest difficulty reliably solved (0 = none yet)
    retention: float        # forgetting factor now
    stability_days: float
    attempts: int
    correct: int

    @property
    def label_ka(self) -> str:
        return mastery_label(self.mastery, self.attempts)


def attempt_score(a: AttemptFact) -> float:
    if not a.is_correct or a.solution_viewed:
        return 0.0
    score = {0: 1.0, 1: 0.8, 2: 0.6}.get(a.hints_used, 0.4)
    return score * (0.9 if a.slow else 1.0)


def difficulty_ceiling(history: list[AttemptFact]) -> int:
    """Highest difficulty with ≥3 correct among the last 5 attempts at that level."""
    best = 0
    for level in range(1, 7):
        recent = [a for a in history if a.difficulty == level][-5:]
        if sum(1 for a in recent if attempt_score(a) > 0) >= 3:
            best = level
    return best


def compute_mastery(history: Iterable[AttemptFact], now: datetime) -> MasteryResult:
    attempts = sorted(history, key=lambda a: a.answered_at)
    if not attempts:
        return MasteryResult(0.0, 0.0, 0.0, 0, 0.0, INITIAL_STABILITY, 0, 0)

    # Performance: recency- and difficulty-weighted average of attempt scores.
    # Normalised (Σ w·s / Σ w), so it is an honest accuracy-like number in [0, 1]
    # and a single answer can never swing it wildly; low evidence is handled by
    # the separate confidence factor below.
    n = len(attempts)
    num = den = 0.0
    stability = INITIAL_STABILITY
    last_day = None
    for i, a in enumerate(attempts):
        s = attempt_score(a)
        w = (0.6 + 0.1 * a.difficulty) * DECAY ** (n - 1 - i)
        num += w * s
        den += w
        day = a.answered_at.date()
        if day != last_day:  # stability changes once per practice day
            stability = stability * 1.8 if s > 0 else max(1.0, stability * 0.5)
            last_day = day

    p = num / den if den else 0.0
    confidence = 1 - math.exp(-n / CONFIDENCE_SCALE)
    ceiling = difficulty_ceiling(attempts)
    days_since = max(0.0, (now - attempts[-1].answered_at).total_seconds() / 86400)
    retention = math.exp(-days_since / stability)
    mastery = confidence * p * (0.7 + 0.3 * ceiling / 6) * (0.5 + 0.5 * retention)
    correct = sum(1 for a in attempts if a.is_correct)
    return MasteryResult(round(min(1.0, mastery), 4), round(p, 4), round(confidence, 4), ceiling,
                         round(retention, 4), round(stability, 2), n, correct)


def mastery_label(mastery: float, attempts: int) -> str:
    if attempts == 0:
        return "დაუწყებელი"
    if mastery < 0.4:
        return "სუსტი"
    if mastery < 0.7:
        return "ვითარდება"
    if mastery < 0.9:
        return "კარგი"
    return "ოსტატი"
