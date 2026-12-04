"""Repositories: the only place that knows SQL. Services work with plain dicts/dataclasses."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from mathos.data.db import Database


@dataclass
class ProfileRow:
    name: str
    created_at: str
    xp: int
    daily_goal: int
    streak_current: int
    streak_best: int
    last_study_day: str | None
    streak_freezes: int


class ProfileRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get(self) -> ProfileRow | None:
        row = self.db.query_one("SELECT * FROM profile WHERE id = 1")
        if row is None:
            return None
        return ProfileRow(**{k: row[k] for k in row.keys() if k != "id"})

    def create(self, name: str, daily_goal: int, created_at: str) -> None:
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO profile (id, name, daily_goal, created_at) VALUES (1, ?, ?, ?)",
                       (name, daily_goal, created_at))

    def update(self, **fields: Any) -> None:
        allowed = {"name", "xp", "daily_goal", "streak_current", "streak_best", "last_study_day", "streak_freezes"}
        unknown = set(fields) - allowed
        if unknown:
            raise ValueError(f"unknown profile fields: {unknown}")
        if not fields:
            return
        assignments = ", ".join(f"{k} = :{k}" for k in fields)
        with self.db.transaction() as tx:
            tx.execute(f"UPDATE profile SET {assignments} WHERE id = 1", fields)


class ActivityRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    def add(self, at: str, study_day: str, kind: str, ref_id: str | None = None,
            detail: dict[str, Any] | None = None) -> None:
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO activity (at, study_day, kind, ref_id, detail_json) VALUES (?, ?, ?, ?, ?)",
                       (at, study_day, kind, ref_id, json.dumps(detail, ensure_ascii=False) if detail else None))

    def recent(self, limit: int = 20, kinds: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
        sql = "SELECT at, study_day, kind, ref_id, detail_json FROM activity"
        params: tuple = ()
        if kinds:
            sql += f" WHERE kind IN ({','.join('?' * len(kinds))})"
            params = kinds
        sql += " ORDER BY id DESC LIMIT ?"
        rows = self.db.query(sql, params + (limit,))
        return [{"at": r["at"], "study_day": r["study_day"], "kind": r["kind"], "ref_id": r["ref_id"],
                 "detail": json.loads(r["detail_json"]) if r["detail_json"] else None} for r in rows]

    def viewed_ids(self, kind: str) -> set[str]:
        return {r["ref_id"] for r in self.db.query("SELECT DISTINCT ref_id FROM activity WHERE kind = ?", (kind,))}


class SessionRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    def open(self, mode: str, study_day: str, started_at: str, config: dict | None = None) -> int:
        with self.db.transaction() as tx:
            cur = tx.execute(
                "INSERT INTO study_sessions (mode, study_day, started_at, config_json) VALUES (?, ?, ?, ?)",
                (mode, study_day, started_at, json.dumps(config) if config else None))
            return int(cur.lastrowid)

    def add_active(self, session_id: int, seconds: int, ended_at: str) -> None:
        with self.db.transaction() as tx:
            tx.execute("UPDATE study_sessions SET active_seconds = active_seconds + ?, ended_at = ? WHERE id = ?",
                       (seconds, ended_at, session_id))

    def get(self, session_id: int) -> dict[str, Any] | None:
        row = self.db.query_one("SELECT * FROM study_sessions WHERE id = ?", (session_id,))
        return dict(row) if row else None

    def seconds_on(self, study_day: str) -> int:
        return int(self.db.scalar("SELECT COALESCE(SUM(active_seconds), 0) FROM study_sessions WHERE study_day = ?",
                                  (study_day,)))

    def seconds_total(self) -> int:
        return int(self.db.scalar("SELECT COALESCE(SUM(active_seconds), 0) FROM study_sessions"))

    def seconds_by_day(self, since_day: str) -> dict[str, int]:
        rows = self.db.query("SELECT study_day, SUM(active_seconds) s FROM study_sessions "
                             "WHERE study_day >= ? GROUP BY study_day", (since_day,))
        return {r["study_day"]: int(r["s"]) for r in rows}


class AttemptRepo:
    """Attempts — one row per answered problem; the source of truth for mastery and statistics."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def add(self, **row: Any) -> int:
        cols = ", ".join(row)
        marks = ", ".join(f":{k}" for k in row)
        with self.db.transaction() as tx:
            return int(tx.execute(f"INSERT INTO attempts ({cols}) VALUES ({marks})", row).lastrowid)

    def signature(self) -> tuple:
        """Changes whenever an attempt is added, removed or edited (cache key)."""
        row = self.db.query_one("SELECT COUNT(*) n, COALESCE(MAX(id), 0) m, COALESCE(SUM(is_correct), 0) c, "
                                "COALESCE(SUM(id * is_correct), 0) s FROM attempts")
        return tuple(row)

    def totals(self) -> dict[str, int]:
        row = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(is_correct), 0) c FROM attempts")
        return {"attempted": int(row["n"]), "correct": int(row["c"]), "incorrect": int(row["n"] - row["c"])}

    def count_on(self, study_day: str) -> dict[str, int]:
        row = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(is_correct), 0) c FROM attempts WHERE study_day = ?",
                                (study_day,))
        return {"attempted": int(row["n"]), "correct": int(row["c"])}

    def by_topic(self) -> list[dict[str, Any]]:
        rows = self.db.query(
            "SELECT topic_id, COUNT(*) n, SUM(is_correct) c, AVG(time_ms) t, MAX(answered_at) last "
            "FROM attempts GROUP BY topic_id")
        return [{"topic_id": r["topic_id"], "attempted": int(r["n"]), "correct": int(r["c"] or 0),
                 "avg_time_ms": int(r["t"] or 0), "last": r["last"]} for r in rows]

    def recent_by_topic(self, topic_id: str, limit: int = 10) -> list[int]:
        rows = self.db.query("SELECT is_correct FROM attempts WHERE topic_id = ? ORDER BY id DESC LIMIT ?",
                             (topic_id, limit))
        return [int(r["is_correct"]) for r in rows]

    def history(self) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT topic_id, answered_at, difficulty, is_correct, hints_used, solution_viewed, "
                             "time_ms FROM attempts ORDER BY answered_at, id")
        return [dict(r) for r in rows]

    def by_day(self, since_day: str) -> dict[str, dict[str, int]]:
        rows = self.db.query("SELECT study_day, COUNT(*) n, SUM(is_correct) c FROM attempts "
                             "WHERE study_day >= ? GROUP BY study_day", (since_day,))
        return {r["study_day"]: {"attempted": int(r["n"]), "correct": int(r["c"] or 0)} for r in rows}


class AchievementRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    def unlocked(self) -> dict[str, str]:
        return {r["achievement_id"]: r["unlocked_at"] for r in self.db.query("SELECT * FROM achievements")}

    def unlock(self, achievement_id: str, at: str) -> bool:
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT OR IGNORE INTO achievements (achievement_id, unlocked_at) VALUES (?, ?)",
                             (achievement_id, at))
            return cur.rowcount == 1


class ReviewRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    def count_due(self, now_iso: str) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM review_items WHERE due_at <= ?", (now_iso,)))


class MistakeRepo:
    def __init__(self, db: Database) -> None:
        self.db = db

    def count_open(self) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM mistakes WHERE resolved = 0"))

    def add(self, **row: Any) -> int:
        cols = ", ".join(row)
        marks = ", ".join(f":{k}" for k in row)
        with self.db.transaction() as tx:
            return int(tx.execute(f"INSERT INTO mistakes ({cols}) VALUES ({marks})", row).lastrowid)

    def list(self, status: str = "open") -> list[dict[str, Any]]:
        where = {"open": "WHERE resolved = 0", "resolved": "WHERE resolved = 1"}.get(status, "")
        return [dict(r) for r in self.db.query(f"SELECT * FROM mistakes {where} ORDER BY created_at DESC, id DESC")]

    def get(self, mistake_id: int) -> dict[str, Any] | None:
        row = self.db.query_one("SELECT * FROM mistakes WHERE id = ?", (int(mistake_id),))
        return dict(row) if row else None

    _EDITABLE = {"resolved", "note", "times_retried"}

    def update(self, mistake_id: int, **fields: Any) -> None:
        bad = set(fields) - self._EDITABLE
        if bad:
            raise ValueError(f"not editable: {bad}")
        sets = ", ".join(f"{k} = :{k}" for k in fields)
        with self.db.transaction() as tx:
            tx.execute(f"UPDATE mistakes SET {sets} WHERE id = :id", {**fields, "id": int(mistake_id)})

    def record_retry(self, mistake_id: int, solved: bool) -> None:
        with self.db.transaction() as tx:
            tx.execute("UPDATE mistakes SET times_retried = times_retried + 1, resolved = CASE WHEN ? THEN 1 ELSE resolved END "
                       "WHERE id = ?", (int(solved), int(mistake_id)))

    def delete(self, mistake_id: int) -> bool:
        with self.db.transaction() as tx:
            return tx.execute("DELETE FROM mistakes WHERE id = ?", (int(mistake_id),)).rowcount == 1
