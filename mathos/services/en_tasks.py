"""English test-format tasks on a whole text. Stage e3: task 4 (vocabulary) — a text with 12 gaps and 14
given words (A–N), each used at most once, two extra.

A submission is graded at once (score, the right word for every gap and why) and stored in ``en_tasks``.
XP: 3 per point of improvement on the best score of that text, so repeating the same answers gives none.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.profile import ProfileService
from mathos.subjects.english import EnglishLibrary
from mathos.subjects.english_vocab import check_text

log = logging.getLogger(__name__)

XP_PER_POINT = 3
TASK = "vocabulary"


class EnTaskError(MathOSError):
    code = "task"


class EnTaskService:
    def __init__(self, library: EnglishLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock

    def _text(self, text_id: Any) -> dict[str, Any]:
        t = self.lib.vocab.texts.get(str(text_id))
        if t is None:
            raise NotFoundError(str(text_id), message_ka="ტექსტი ვერ მოიძებნა.")
        return t

    def _best(self) -> dict[str, dict[str, Any]]:
        rows = self.db.query("SELECT set_id, COUNT(*) n, MAX(score) best FROM en_tasks WHERE task = ? GROUP BY set_id",
                             (TASK,))
        return {r["set_id"]: {"attempts": int(r["n"]), "best": int(r["best"])} for r in rows}

    def list(self) -> dict[str, Any]:
        best = self._best()
        texts = [{"id": t["id"], "title_en": t["title_en"], "topic_ka": t["topic_ka"], "gaps": len(t["gaps"]),
                  "attempts": best.get(t["id"], {}).get("attempts", 0), "best": best.get(t["id"], {}).get("best")}
                 for t in self.lib.vocab.texts.values()]
        return {"texts": texts, "note_ka": self.lib.vocab.texts_note_ka,
                "done": sum(1 for t in texts if t["best"] == t["gaps"]), "tried": sum(1 for t in texts if t["attempts"])}

    def get(self, text_id: Any) -> dict[str, Any]:
        t = self._text(text_id)
        b = self._best().get(t["id"])
        return {**self.lib.vocab.text_public(t["id"]), "best": b["best"] if b else None,
                "attempts": b["attempts"] if b else 0, "note_ka": self.lib.vocab.texts_note_ka}

    def submit(self, text_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        t = self._text(text_id)
        if not isinstance(answers, dict):
            raise EnTaskError("bad answers", message_ka="პასუხები ვერ წავიკითხე.")
        words = set(t["words"])
        clean: dict[int, str] = {}
        for k, v in answers.items():
            try:
                n = int(k)
            except (TypeError, ValueError):
                continue
            if 1 <= n <= len(t["gaps"]) and v in words:
                clean[n] = v
        if len(set(clean.values())) != len(clean):
            raise EnTaskError("word twice", message_ka="ერთი სიტყვა მხოლოდ ერთხელ შეიძლება გამოიყენო.")
        if not clean:
            raise EnTaskError("empty", message_ka="ჯერ შეავსე ერთი გამოტოვებული ადგილი მაინც.")
        result = check_text(t, clean)
        prev = self._best().get(t["id"], {}).get("best") or 0
        xp = XP_PER_POINT * max(0, result["score"] - prev)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO en_tasks (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, "
                       "xp_awarded) VALUES (?,?,?,?,?,?,?,?,?)",
                       (TASK, t["id"], self.clock.now_iso(), self.profile.today().isoformat(), result["score"],
                        result["total"], json.dumps({str(k): v for k, v in clean.items()}), ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("en_task", t["id"], {"task": TASK, "score": result["score"], "xp": xp})
        log.info("English task 4 '%s': %d/%d", t["id"], result["score"], result["total"])
        return {**result, "xp": xp, "level": level, "best_before": prev or None,
                "advice_ka": ("ყველა სწორია — შესანიშნავია!" if result["score"] == result["total"] else
                              "კარგია. გადახედე შეცდომების ახსნებს და სცადე ხელახლა." if result["score"] >= 8 else
                              "გაიმეორე ამ თემის ლექსიკა და სცადე ხელახლა.")}

    def stats(self) -> dict[str, Any]:
        row = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(xp_awarded), 0) xp FROM en_tasks WHERE task = ?", (TASK,))
        lst = self.list()
        return {"texts": len(lst["texts"]), "tried": lst["tried"], "done": lst["done"], "submissions": int(row["n"])}
