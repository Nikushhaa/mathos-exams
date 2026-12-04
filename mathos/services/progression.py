"""XP and level arithmetic (pure functions — easy to test and tune).

Total XP required to *reach* level L (L ≥ 1):

    xp_to_reach(L) = round(100 · (L − 1)^1.5)

    L:   1    2    3    4    5    6     10     20
    XP:  0  100  283  520  800 1118  2700   8282

Early levels come quickly (motivation), later ones need steady work.
Level is always derived from XP, never stored, so the two cannot disagree.
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_LEVEL = 100


def xp_to_reach(level: int) -> int:
    if level <= 1:
        return 0
    return round(100 * (level - 1) ** 1.5)


@dataclass(frozen=True)
class LevelInfo:
    level: int
    xp: int
    level_start: int      # XP at which the current level began
    next_level_at: int    # XP needed to reach the next level
    progress: float       # 0..1 within the current level

    def to_dict(self) -> dict:
        return {"level": self.level, "xp": self.xp, "level_start": self.level_start,
                "next_level_at": self.next_level_at, "progress": round(self.progress, 4),
                "xp_into_level": self.xp - self.level_start,
                "xp_needed": self.next_level_at - self.level_start}


def level_info(xp: int) -> LevelInfo:
    xp = max(0, int(xp))
    level = 1
    while level < MAX_LEVEL and xp >= xp_to_reach(level + 1):
        level += 1
    start, nxt = xp_to_reach(level), xp_to_reach(level + 1)
    progress = 1.0 if level == MAX_LEVEL else (xp - start) / (nxt - start)
    return LevelInfo(level, xp, start, nxt, progress)


def xp_for_attempt(difficulty: int, score: float, streak_days: int = 0) -> int:
    """XP for one answered problem: 10 · difficulty · score, + up to 20 % streak bonus.

    ``score`` is the help-adjusted correctness in [0, 1] (see ARCHITECTURE §9).
    """
    difficulty = max(1, min(6, int(difficulty)))
    score = max(0.0, min(1.0, float(score)))
    bonus = 1 + min(streak_days, 10) * 0.02
    return round(10 * difficulty * score * bonus)
