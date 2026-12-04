"""Georgian stage 7: writing essays.

An essay belongs to a prompt (a statement about one reading passage). It is a draft until submitted: the
editor saves it as the student types; after submission it is read-only and gets the automatic hints
(``georgian_essay.analyze``), the student's self-assessment by the ten criteria and — optionally — an AI
review. Rewriting is a new essay on the same prompt, so earlier versions stay for comparison.

XP: 15 for the first submitted essay on a prompt that meets the formal rules (> 150 words, more than five
sentences); self-assessment +5 once per essay. Saving and submitting count as study for the streak.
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
from mathos.subjects.georgian import GeorgianLibrary
from mathos.subjects.georgian_essay import analyze, score_self

log = logging.getLogger(__name__)

MAX_CHARS = 30_000
XP_ESSAY = 15
XP_SELF = 5


class KaEssayError(MathOSError):
    code = "essay"


class KaEssayService:
    def __init__(self, library: GeorgianLibrary, db: Database, profile: ProfileService, clock: Clock,
                 reviewer: AiReviewer) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock
        self.reviewer = reviewer

    # ------------------------------------------------------------ helpers
    @property
    def criteria(self) -> list[dict[str, Any]]:
        return self.lib.essay.criteria.get("criteria", [])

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
        row = self.db.query_one("SELECT * FROM ka_essays WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(essay_id), message_ka="თხზულება ვერ მოიძებნა.")
        return row

    def _refs(self, prompt: dict[str, Any]) -> list[str]:
        s = self.lib.reading.sets[prompt["reading_set"]]
        work = self.lib.works.get(s.work_id, {})
        author = self.lib.authors.get(work.get("author_id", ""), {})
        refs = [work.get("title_ka", "")]
        refs += [part for part in author.get("name_ka", "").replace("-", " ").split() if len(part) > 3]
        card = self.lib.cards.works.get(s.work_id) or {}
        for ch in card.get("characters", []):
            refs += [part for part in ch.get("name_ka", "").split() if len(part) > 3]
        return sorted({r for r in refs if r})

    def _prompt_view(self, p: dict[str, Any]) -> dict[str, Any]:
        s = self.lib.reading.sets[p["reading_set"]]
        work = self.lib.works.get(s.work_id, {})
        author = self.lib.authors.get(work.get("author_id", ""), {})
        return {"id": p["id"], "statement_ka": p["statement_ka"], "task_ka": self.lib.essay.task_ka,
                "reading_set": s.id, "set_title_ka": s.title_ka, "work_id": s.work_id,
                "work_title_ka": work.get("title_ka"), "author_ka": author.get("name_ka")}

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = self.db.query("SELECT id, prompt_id, statement_ka, updated_at, words, submitted_at, self_json, ai_json "
                             "FROM ka_essays ORDER BY updated_at DESC, id DESC LIMIT 200") if self.profile.exists() else []
        essays = []
        for r in rows:
            self_total = json.loads(r["self_json"]).get("total") if r["self_json"] else None
            ai_total = json.loads(r["ai_json"]).get("total") if r["ai_json"] else None
            essays.append({"id": r["id"], "prompt_id": r["prompt_id"], "statement_ka": r["statement_ka"],
                           "updated_at": r["updated_at"], "words": r["words"], "submitted": bool(r["submitted_at"]),
                           "self_total": self_total, "ai_total": ai_total})
        exam = next((p for p in self.lib.exam_format.get("parts", []) if p["id"] == "essay"), None)
        return {"prompts": [self._prompt_view(p) for p in self.lib.essay.prompts.values()], "essays": essays,
                "exam": exam, "criteria": self.criteria, "rules_ka": self.lib.essay.criteria.get("rules_ka", []),
                "source": self.lib.essay.criteria.get("source"), "ai": self.reviewer.store.status()}

    def get(self, essay_id: Any) -> dict[str, Any]:
        r = self._row(essay_id)
        p = self.lib.essay.prompts.get(r["prompt_id"])
        view = self._prompt_view(p) if p else None
        passage = self.lib.reading.sets[p["reading_set"]].passage_ka if p else ""
        submitted = bool(r["submitted_at"])
        return {"id": r["id"], "prompt": view, "statement_ka": r["statement_ka"], "passage_ka": passage,
                "text": r["text"], "words": r["words"], "time_ms": r["time_ms"], "created_at": r["created_at"],
                "updated_at": r["updated_at"], "submitted_at": r["submitted_at"], "submitted": submitted,
                "analysis": analyze(r["text"], self._refs(p) if p else None) if submitted else None,
                "self": json.loads(r["self_json"]) if r["self_json"] else None,
                "ai": json.loads(r["ai_json"]) if r["ai_json"] else None,
                "criteria": self.criteria, "rules_ka": self.lib.essay.criteria.get("rules_ka", []),
                "ai_status": self.reviewer.store.status()}

    # ------------------------------------------------------------ writing
    def start(self, prompt_id: Any) -> dict[str, Any]:
        self.profile.require()
        p = self._prompt(prompt_id)
        draft = self.db.query_one("SELECT id FROM ka_essays WHERE prompt_id = ? AND submitted_at IS NULL "
                                  "ORDER BY id DESC LIMIT 1", (p["id"],))
        if draft:                                   # continue the open draft instead of starting another
            return self.get(draft["id"])
        now = self.clock.now_iso()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO ka_essays (prompt_id, statement_ka, created_at, updated_at, study_day) "
                             "VALUES (?,?,?,?,?)", (p["id"], p["statement_ka"], now, now, self.profile.today().isoformat()))
            eid = cur.lastrowid
        return self.get(eid)

    def submit_new(self, prompt_id: Any, text: str, time_ms: int = 0) -> dict[str, Any]:
        """A finished essay written elsewhere (the exam simulation): stored and submitted at once,
        without touching an open draft on the same prompt."""
        self.profile.require()
        p = self._prompt(prompt_id)
        now = self.clock.now_iso()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO ka_essays (prompt_id, statement_ka, created_at, updated_at, study_day) "
                             "VALUES (?,?,?,?,?)", (p["id"], p["statement_ka"], now, now, self.profile.today().isoformat()))
            eid = cur.lastrowid
        self.save(eid, text, time_ms)
        return self.submit(eid)

    def save(self, essay_id: Any, text: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if r["submitted_at"]:
            raise KaEssayError("submitted", message_ka="ჩაბარებული თხზულება აღარ იცვლება — დაიწყე ახალი ვერსია.")
        if not isinstance(text, str):
            raise KaEssayError("bad text", message_ka="ტექსტი ვერ შეინახა.")
        if len(text) > MAX_CHARS:
            raise KaEssayError("too long", message_ka="ტექსტი ძალიან გრძელია.")
        try:
            t = max(0, min(int(time_ms), 24 * 3600 * 1000))
        except (TypeError, ValueError):
            t = r["time_ms"]
        a = analyze(text, None)
        with self.db.transaction() as tx:
            tx.execute("UPDATE ka_essays SET text = ?, words = ?, time_ms = ?, updated_at = ? WHERE id = ?",
                       (text, a["words"], max(t, r["time_ms"]), self.clock.now_iso(), r["id"]))
        return {"id": r["id"], "words": a["words"], "sentences": a["sentences"], "paragraphs": a["paragraphs"],
                "saved_at": self.clock.now_iso()}

    def submit(self, essay_id: Any, text: Any = None, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if r["submitted_at"]:
            return self.get(r["id"])
        if text is not None:
            self.save(r["id"], text, time_ms)
            r = self._row(r["id"])
        if not r["text"].strip():
            raise KaEssayError("empty", message_ka="თხზულება ცარიელია.")
        p = self.lib.essay.prompts.get(r["prompt_id"])
        a = analyze(r["text"], self._refs(p) if p else None)
        earlier = self.db.scalar("SELECT COUNT(*) FROM ka_essays WHERE prompt_id = ? AND submitted_at IS NOT NULL "
                                 "AND xp_awarded > 0", (r["prompt_id"],))
        xp = XP_ESSAY if a["enough_words"] and a["gradable"] and not int(earlier or 0) else 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute("UPDATE ka_essays SET submitted_at = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (self.clock.now_iso(), xp, r["id"]))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("ka_essay", str(r["id"]), {"words": a["words"], "xp": xp})
        return {**self.get(r["id"]), "xp": xp, "level": level}

    def self_assess(self, essay_id: Any, chosen: Any) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if not r["submitted_at"]:
            raise KaEssayError("draft", message_ka="ჯერ ჩააბარე თხზულება, მერე შეაფასე.")
        if not isinstance(chosen, dict):
            raise KaEssayError("bad", message_ka="შეფასება არასწორად არის გადმოცემული.")
        a = analyze(r["text"], None)
        res = score_self(self.criteria, chosen, a["enough_words"], a["gradable"])
        first = not r["self_json"] and res["complete"]
        xp = XP_SELF if first else 0
        with self.db.transaction() as tx:
            tx.execute("UPDATE ka_essays SET self_json = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (json.dumps(res, ensure_ascii=False), xp, r["id"]))
        level = self.profile.add_xp(xp) if xp else None
        return {**res, "xp": xp, "level": level}

    def ai_review(self, essay_id: Any) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        if not r["submitted_at"]:
            raise KaEssayError("draft", message_ka="ჯერ ჩააბარე თხზულება.")
        p = self.lib.essay.prompts.get(r["prompt_id"])
        if p is None:
            raise KaEssayError("prompt gone", message_ka="ამ თხზულების თემა აპში აღარ არის.")
        a = analyze(r["text"], None)
        res = self.reviewer.review(essay=r["text"], statement=r["statement_ka"], task=self.lib.essay.task_ka,
                                   passage=self.lib.reading.sets[p["reading_set"]].passage_ka, criteria=self.criteria,
                                   words=a["words"], enough_words=a["enough_words"], gradable=a["gradable"])
        res["at"] = self.clock.now_iso()
        with self.db.transaction() as tx:
            tx.execute("UPDATE ka_essays SET ai_json = ? WHERE id = ?", (json.dumps(res, ensure_ascii=False), r["id"]))
        return res

    def delete(self, essay_id: Any) -> dict[str, Any]:
        self.profile.require()
        r = self._row(essay_id)
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM ka_essays WHERE id = ?", (r["id"],))
        return {"deleted": r["id"]}

    def points(self, essay_id: Any) -> dict[str, Any] | None:
        """The essay's score for an exam result: the student's complete self-assessment, else the AI estimate."""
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
        row = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(words), 0) w FROM ka_essays WHERE submitted_at IS NOT NULL")
        return {"submitted": int(row["n"]), "words": int(row["w"]), "prompts": len(self.lib.essay.prompts)}
