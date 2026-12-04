"""English stage e4: reading — tasks 2 (paragraph matching) and 3 (multiple choice).

A text is answered as a whole and checked at once; results go to ``en_tasks`` (task ``reading-matching`` or
``reading-mc``). XP: 3 per point of improvement on the best score for that text.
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
from mathos.subjects.english_reading import LETTERS, check_reading

log = logging.getLogger(__name__)

XP_PER_POINT = 3


def task_key(task: str) -> str:
    return f"reading-{task}"


class EnReadingError(MathOSError):
    code = "reading"


class EnReadingService:
    def __init__(self, library: EnglishLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock

    def _text(self, text_id: Any) -> dict[str, Any]:
        t = self.lib.reading.texts.get(str(text_id))
        if t is None:
            raise NotFoundError(str(text_id), message_ka="ტექსტი ვერ მოიძებნა.")
        return t

    def _best(self) -> dict[str, dict[str, Any]]:
        rows = self.db.query("SELECT set_id, COUNT(*) n, MAX(score) best FROM en_tasks "
                             "WHERE task IN ('reading-matching', 'reading-mc') GROUP BY set_id")
        return {r["set_id"]: {"attempts": int(r["n"]), "best": int(r["best"])} for r in rows}

    def list(self) -> dict[str, Any]:
        best = self._best()
        texts = [{"id": t["id"], "task": t["task"], "title_en": t["title_en"], "topic_ka": t["topic_ka"],
                  "questions": len(t["questions"]), "attempts": best.get(t["id"], {}).get("attempts", 0),
                  "best": best.get(t["id"], {}).get("best")} for t in self.lib.reading.texts.values()]
        return {"texts": texts, "note_ka": self.lib.reading.note_ka,
                "done": sum(1 for t in texts if t["best"] == t["questions"]),
                "tried": sum(1 for t in texts if t["attempts"])}

    def get(self, text_id: Any) -> dict[str, Any]:
        t = self._text(text_id)
        b = self._best().get(t["id"])
        return {**self.lib.reading.public(t["id"]), "best": b["best"] if b else None,
                "attempts": b["attempts"] if b else 0, "note_ka": self.lib.reading.note_ka}

    def submit(self, text_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        t = self._text(text_id)
        if not isinstance(answers, list):
            raise EnReadingError("bad answers", message_ka="პასუხები ვერ წავიკითხე.")
        clean: list[Any] = []
        for i in range(len(t["questions"])):
            a = answers[i] if i < len(answers) else None
            if t["task"] == "matching":
                clean.append(a if isinstance(a, str) and a in LETTERS else None)
            else:
                clean.append(a if isinstance(a, int) and not isinstance(a, bool) and 0 <= a < 4 else None)
        if all(a is None for a in clean):
            raise EnReadingError("empty", message_ka="ჯერ ერთ კითხვას მაინც უპასუხე.")
        result = check_reading(t, clean)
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
                       (task_key(t["task"]), t["id"], self.clock.now_iso(), self.profile.today().isoformat(),
                        result["score"], result["total"], json.dumps(clean), ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("en_task", t["id"], {"task": task_key(t["task"]), "score": result["score"], "xp": xp})
        log.info("English reading '%s': %d/%d", t["id"], result["score"], result["total"])
        return {**result, "xp": xp, "level": level, "best_before": prev or None,
                "advice_ka": ("ყველა სწორია — შესანიშნავია!" if result["score"] == result["total"] else
                              "კარგია. ნახე, ტექსტის რომელ ადგილას იყო პასუხი (მონიშნულია), და სცადე ხელახლა."
                              if result["score"] >= 6 else
                              "წაიკითხე კითხვები ჯერ, მერე ტექსტი — და პასუხი ტექსტში მოძებნე. მონიშნული ადგილები გაჩვენებს, სად იყო.")}

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"texts": len(lst["texts"]), "tried": lst["tried"], "done": lst["done"]}
