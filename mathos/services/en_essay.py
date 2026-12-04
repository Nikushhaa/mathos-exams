"""English stage e7: the opinion essay (task 7 — Fluency 8 + Accuracy 8, 120–170 words).

Works like the Georgian essay: a draft saved while typing; once submitted it is read-only and gets the
automatic hints (``english_essay.analyze``), the student's self-assessment by the two criteria (with the
exam's length caps applied) and, optionally, an AI estimate. A rewrite is a new essay on the same prompt.

XP: 10 for the first submitted essay on a prompt with at least 120 words; self-assessment +3 once per essay.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.ai_review import AiReviewer
from mathos.services.profile import ProfileService
from mathos.subjects.english import EnglishLibrary
from mathos.subjects.english_essay import analyze, score_self

log = logging.getLogger(__name__)

MAX_CHARS = 10_000
XP_ESSAY = 10
XP_SELF = 3


class EnEssayError(MathOSError):
    code = "essay"


class EnEssayService:
    def __init__(self, library: EnglishLibrary, db: Database, profile: ProfileService, clock: Clock,
                 reviewer: AiReviewer) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock
        self.reviewer = reviewer

    @property
    def criteria(self) -> list[dict[str, Any]]:
        return self.lib.exam_format.get("essay", {}).get("criteria", [])

    def _prompt(self, prompt_id: Any) -> dict[str, Any]:
        p = self.lib.essay.prompts.get(str(prompt_id))
        if p is None:
            raise NotFoundError(str(prompt_id), message_ka="თემა ვერ მოიძებნა.")
        return p

    def _row(self, essay_id: Any):
        try:
            eid = int(essay_id)
        except (TypeError, ValueError):
            eid = -1
        row = self.db.query_one("SELECT * FROM en_essays WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(essay_id), message_ka="თხზულება ვერ მოიძებნა.")
        return row

    @staticmethod
    def _task(p: dict[str, Any]) -> str:
        return f"{p['prompt_en']} {p['task_en']}"

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = (self.db.query("SELECT id, prompt_id, prompt_en, updated_at, words, submitted_at, self_json, ai_json "
                              "FROM en_essays ORDER BY updated_at DESC, id DESC LIMIT 200") if self.profile.exists() else [])
        essays = [{"id": r["id"], "prompt_id": r["prompt_id"], "prompt_en": r["prompt_en"], "updated_at": r["updated_at"],
                   "words": r["words"], "submitted": bool(r["submitted_at"]),
                   "self_total": json.loads(r["self_json"]).get("total") if r["self_json"] else None,
                   "ai_total": json.loads(r["ai_json"]).get("total") if r["ai_json"] else None} for r in rows]
        e = self.lib.exam_format.get("essay", {})
        return {"prompts": list(self.lib.essay.prompts.values()), "essays": essays, "criteria": self.criteria,
                "rules_ka": e.get("rules_ka", []), "words_min": e.get("words_min"), "words_max": e.get("words_max"),
                "useful": self.lib.essay.useful, "tips_ka": self.lib.essay.tips_ka, "note_ka": self.lib.essay.note_ka,
                "ai": self.reviewer.store.status()}

    def get(self, essay_id: Any) -> dict[str, Any]:
        r = self._row(essay_id)
        p = self.lib.essay.prompts.get(r["prompt_id"])
        submitted = bool(r["submitted_at"])
        return {"id": r["id"], "prompt": p, "prompt_en": r["prompt_en"], "task_en": self.lib.essay.task_en,
                "text": r["text"], "words": r["words"], "time_ms": r["time_ms"], "created_at": r["created_at"],
                "updated_at": r["updated_at"], "submitted_at": r["submitted_at"], "submitted": submitted,
                "analysis": analyze(r["text"]) if submitted else None,
                "self": json.loads(r["self_json"]) if r["self_json"] else None,
                "ai": json.loads(r["ai_json"]) if r["ai_json"] else None,
                "criteria": self.criteria, "rules_ka": self.lib.exam_format.get("essay", {}).get("rules_ka", []),
                "useful": self.lib.essay.useful, "tips_ka": self.lib.essay.tips_ka, "ai_status": self.reviewer.store.status()}

    # ------------------------------------------------------------ writing
    def _insert(self, p: dict[str, Any]) -> int:
        now = self.clock.now_iso()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO en_essays (prompt_id, prompt_en, created_at, updated_at, study_day) VALUES (?,?,?,?,?)",
                             (p["id"], p["prompt_en"], now, now, self.profile.today().isoformat()))
            return int(cur.lastrowid)

    def start(self, prompt_id: Any) -> dict[str, Any]:
        self.profile.require()
        p = self._prompt(prompt_id)
        draft = self.db.query_one("SELECT id FROM en_essays WHERE prompt_id = ? AND submitted_at IS NULL ORDER BY id DESC LIMIT 1",
                                  (p["id"],))
        return self.get(draft["id"] if draft else self._insert(p))

    def submit_new(self, prompt_id: Any, text: str, time_ms: int = 0) -> dict[str, Any]:
        """A finished essay written in the exam simulation: stored and submitted at once."""
        self.profile.require()
        eid = self._insert(self._prompt(prompt_id))
        self.save(eid, text, time_ms)
        return self.submit(eid)

    def save(self, essay_id: Any, text: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if r["submitted_at"]:
            raise EnEssayError("submitted", message_ka="ჩაბარებული თხზულება აღარ იცვლება — დაიწყე ახალი ვერსია.")
        if not isinstance(text, str):
            raise EnEssayError("bad text", message_ka="ტექსტი ვერ შეინახა.")
        if len(text) > MAX_CHARS:
            raise EnEssayError("too long", message_ka="ტექსტი ძალიან გრძელია.")
        try:
            t = max(0, min(int(time_ms), 24 * 3600 * 1000))
        except (TypeError, ValueError):
            t = r["time_ms"]
        a = analyze(text)
        with self.db.transaction() as tx:
            tx.execute("UPDATE en_essays SET text = ?, words = ?, time_ms = ?, updated_at = ? WHERE id = ?",
                       (text, a["words"], max(t, r["time_ms"]), self.clock.now_iso(), r["id"]))
        return {"id": r["id"], "words": a["words"], "sentences": a["sentences"], "saved_at": self.clock.now_iso()}

    def submit(self, essay_id: Any, text: Any = None, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if r["submitted_at"]:
            return self.get(r["id"])
        if text is not None:
            self.save(r["id"], text, time_ms)
            r = self._row(r["id"])
        if not r["text"].strip():
            raise EnEssayError("empty", message_ka="თხზულება ცარიელია.")
        a = analyze(r["text"])
        earlier = self.db.scalar("SELECT COUNT(*) FROM en_essays WHERE prompt_id = ? AND submitted_at IS NOT NULL AND xp_awarded > 0",
                                 (r["prompt_id"],))
        xp = XP_ESSAY if a["enough_words"] and not int(earlier or 0) else 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute("UPDATE en_essays SET submitted_at = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (self.clock.now_iso(), xp, r["id"]))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("en_essay", str(r["id"]), {"words": a["words"], "xp": xp})
        return {**self.get(r["id"]), "xp": xp, "level": level}

    def self_assess(self, essay_id: Any, chosen: Any) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if not r["submitted_at"]:
            raise EnEssayError("draft", message_ka="ჯერ ჩააბარე თხზულება, მერე შეაფასე.")
        if not isinstance(chosen, dict):
            raise EnEssayError("bad", message_ka="შეფასება არასწორად არის გადმოცემული.")
        res = score_self(self.criteria, chosen, analyze(r["text"])["cap"])
        xp = XP_SELF if (not r["self_json"] and res["complete"]) else 0
        with self.db.transaction() as tx:
            tx.execute("UPDATE en_essays SET self_json = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (json.dumps(res, ensure_ascii=False), xp, r["id"]))
        level = self.profile.add_xp(xp) if xp else None
        return {**res, "xp": xp, "level": level}

    def ai_review(self, essay_id: Any) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if not r["submitted_at"]:
            raise EnEssayError("draft", message_ka="ჯერ ჩააბარე თხზულება.")
        p = self.lib.essay.prompts.get(r["prompt_id"]) or {"prompt_en": r["prompt_en"], "task_en": self.lib.essay.task_en}
        a = analyze(r["text"])
        res = self.reviewer.review_en(essay=r["text"], prompt=self._task(p), criteria=self.criteria, words=a["words"], cap=a["cap"])
        res["at"] = self.clock.now_iso()
        with self.db.transaction() as tx:
            tx.execute("UPDATE en_essays SET ai_json = ? WHERE id = ?", (json.dumps(res, ensure_ascii=False), r["id"]))
        return res

    def delete(self, essay_id: Any) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM en_essays WHERE id = ?", (r["id"],))
        return {"deleted": r["id"]}

    def points(self, essay_id: Any) -> dict[str, Any] | None:
        """For an exam result: the complete self-assessment, else the AI estimate."""
        try:
            r = self._row(essay_id)
        except NotFoundError:
            return None
        if r["self_json"]:
            s = json.loads(r["self_json"])
            if s.get("complete"):
                return {"points": s["total"], "source": "self"}
        if r["ai_json"]:
            return {"points": json.loads(r["ai_json"])["total"], "source": "ai"}
        return None

    def stats(self) -> dict[str, Any]:
        row = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(words), 0) w FROM en_essays WHERE submitted_at IS NOT NULL")
        assessed = self.db.scalar("SELECT COUNT(*) FROM en_essays WHERE self_json IS NOT NULL OR ai_json IS NOT NULL")
        return {"submitted": int(row["n"]), "words": int(row["w"]), "assessed": int(assessed or 0),
                "prompts": len(self.lib.essay.prompts)}
