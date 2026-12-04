"""English stage e5: task 5 (grammar cloze) and task 6 (dialogue completion).

A text or dialogue is answered whole and checked at once; results go to ``en_tasks`` with task
``grammar-cloze`` or ``dialogue``. XP: 3 per point of improvement on the best score for that item.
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
from mathos.subjects.english_use import KINDS, check_use

log = logging.getLogger(__name__)

XP_PER_POINT = 3


class EnUseError(MathOSError):
    code = "use"


class EnUseService:
    def __init__(self, library: EnglishLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock

    def _item(self, item_id: Any) -> tuple[str, dict[str, Any]]:
        found = self.lib.use.find(str(item_id))
        if found is None:
            raise NotFoundError(str(item_id), message_ka="დავალება ვერ მოიძებნა.")
        return found

    def _best(self) -> dict[str, dict[str, Any]]:
        rows = self.db.query("SELECT set_id, COUNT(*) n, MAX(score) best FROM en_tasks "
                             "WHERE task IN ('grammar-cloze', 'dialogue') GROUP BY set_id")
        return {r["set_id"]: {"attempts": int(r["n"]), "best": int(r["best"])} for r in rows}

    def list(self) -> dict[str, Any]:
        best = self._best()

        def row(kind: str, t: dict[str, Any]) -> dict[str, Any]:
            b = best.get(t["id"], {})
            return {"id": t["id"], "kind": kind, "title_en": t["title_en"], "topic_ka": t["topic_ka"],
                    "gaps": len(t["gaps"]), "attempts": b.get("attempts", 0), "best": b.get("best")}

        items = [row("cloze", t) for t in self.lib.use.cloze.values()] + [row("dialogue", t) for t in self.lib.use.dialogues.values()]
        return {"items": items, "note_ka": self.lib.use.note_ka,
                "done": sum(1 for x in items if x["best"] == x["gaps"]), "tried": sum(1 for x in items if x["attempts"])}

    def get(self, item_id: Any) -> dict[str, Any]:
        kind, t = self._item(item_id)
        b = self._best().get(t["id"])
        return {**self.lib.use.public(t["id"]), "best": b["best"] if b else None, "attempts": b["attempts"] if b else 0,
                "note_ka": self.lib.use.note_ka}

    def submit(self, item_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        kind, t = self._item(item_id)
        if not isinstance(answers, dict):
            raise EnUseError("bad answers", message_ka="პასუხები ვერ წავიკითხე.")
        clean: dict[int, Any] = {}
        letters = {s["letter"] for s in t.get("sentences", [])}
        for k, v in answers.items():
            try:
                n = int(k)
            except (TypeError, ValueError):
                continue
            if not 1 <= n <= len(t["gaps"]):
                continue
            if kind == "cloze" and isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 4:
                clean[n] = v
            elif kind == "dialogue" and v in letters:
                clean[n] = v
        if kind == "dialogue" and len(set(clean.values())) != len(clean):
            raise EnUseError("letter twice", message_ka="ერთი წინადადება მხოლოდ ერთხელ შეიძლება ჩასვა.")
        if not clean:
            raise EnUseError("empty", message_ka="ჯერ ერთი გამოტოვებული ადგილი მაინც შეავსე.")
        result = check_use(kind, t, clean)
        prev = self._best().get(t["id"], {}).get("best") or 0
        xp = XP_PER_POINT * max(0, result["score"] - prev)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        task = KINDS[kind][0]
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO en_tasks (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, "
                       "xp_awarded) VALUES (?,?,?,?,?,?,?,?,?)",
                       (task, t["id"], self.clock.now_iso(), self.profile.today().isoformat(), result["score"],
                        result["total"], json.dumps({str(k): v for k, v in clean.items()}), ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("en_task", t["id"], {"task": task, "score": result["score"], "xp": xp})
        log.info("English %s '%s': %d/%d", task, t["id"], result["score"], result["total"])
        good = result["total"] - (2 if kind == "cloze" else 1)
        return {**result, "kind": kind, "xp": xp, "level": level, "best_before": prev or None,
                "advice_ka": ("ყველა სწორია — შესანიშნავია!" if result["score"] == result["total"] else
                              "კარგია. გადახედე ახსნებს და სცადე ხელახლა." if result["score"] >= good else
                              ("გაიმეორე წესები, რომლებზეც შეცდი (ბმულები ახსნებთანაა), და სცადე ხელახლა." if kind == "cloze" else
                               "ყურადღება მიაქციე, რას ამბობს მეორე ადამიანი ჩასმული წინადადების შემდეგ — პასუხი იქ ჩანს."))}

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"items": len(lst["items"]), "tried": lst["tried"], "done": lst["done"]}
