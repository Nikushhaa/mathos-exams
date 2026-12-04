"""History stage h5: the historical-map task (exam task 36) — a map with six closed questions, checked at once.

Results go to ``hi_tasks`` (task ``map``). XP: 3 per point of improvement on the best score for that map.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.profile import ProfileService
from mathos.subjects.history import HistoryLibrary

log = logging.getLogger(__name__)

XP_PER_POINT = 3
TASK = "map"


class HiMapError(MathOSError):
    code = "map"


class HiMapService:
    TABLE = "hi_tasks"          # geography (stage g3) reuses the service with its own table
    LOG = "hi_task"

    def __init__(self, library: HistoryLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock

    def _map(self, map_id: Any) -> dict[str, Any]:
        m = self.lib.maps.get(str(map_id))
        if m is None:
            raise NotFoundError(str(map_id), message_ka="რუკა ვერ მოიძებნა.")
        return m

    def _best(self) -> dict[str, dict[str, int]]:
        rows = self.db.query(f"SELECT set_id, COUNT(*) n, MAX(score) best FROM {self.TABLE} WHERE task = ? GROUP BY set_id", (TASK,))
        return {r["set_id"]: {"attempts": int(r["n"]), "best": int(r["best"])} for r in rows}

    def list(self) -> dict[str, Any]:
        best = self._best()
        order = list(self.lib.cards)
        maps = [{"id": m["id"], "title_ka": m["title_ka"], "section": m["section"],
                 "section_n": self.lib.cards[m["section"]]["n"], "section_name_ka": self.lib.cards[m["section"]]["name_ka"],
                 "questions": len(m["questions"]), "attempts": best.get(m["id"], {}).get("attempts", 0),
                 "best": best.get(m["id"], {}).get("best")}
                for m in sorted(self.lib.maps.values(), key=lambda m: order.index(m["section"]))]
        return {"maps": maps, "note_ka": self.lib.maps_note_ka,
                "done": sum(1 for m in maps if m["best"] == m["questions"]), "tried": sum(1 for m in maps if m["attempts"])}

    def get(self, map_id: Any) -> dict[str, Any]:
        m = self._map(map_id)
        b = self._best().get(m["id"])
        ids = [x["id"] for x in self.list()["maps"]]
        i = ids.index(m["id"])
        return {**self.lib.map_public(m["id"]), "best": b["best"] if b else None, "attempts": b["attempts"] if b else 0,
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None,
                "note_ka": self.lib.maps_note_ka}

    def submit(self, map_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        m = self._map(map_id)
        if not isinstance(answers, list):
            raise HiMapError("bad answers", message_ka="პასუხები ვერ წავიკითხე.")
        clean: list[int | None] = []
        for i in range(len(m["questions"])):
            a = answers[i] if i < len(answers) else None
            clean.append(a if isinstance(a, int) and not isinstance(a, bool) and 0 <= a < 4 else None)
        if all(a is None for a in clean):
            raise HiMapError("empty", message_ka="ჯერ ერთ კითხვას მაინც უპასუხე.")
        rows = [{"n": i + 1, "chosen": a, "answer": q["correct"], "correct": a == q["correct"], "explain_ka": q["explain_ka"]}
                for i, (q, a) in enumerate(zip(m["questions"], clean))]
        score, total = sum(r["correct"] for r in rows), len(rows)
        prev = self._best().get(m["id"], {}).get("best") or 0
        xp = XP_PER_POINT * max(0, score - prev)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute(f"INSERT INTO {self.TABLE} (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, xp_awarded) "
                       "VALUES (?,?,?,?,?,?,?,?,?)",
                       (TASK, m["id"], self.clock.now_iso(), self.profile.today().isoformat(), score, total, json.dumps(clean), ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log(self.LOG, m["id"], {"task": TASK, "score": score, "xp": xp})
        log.info("%s map '%s': %d/%d", self.TABLE, m["id"], score, total)
        return {"questions": rows, "score": score, "total": total, "xp": xp, "level": level, "best_before": prev or None,
                "advice_ka": ("ყველა სწორია — შესანიშნავია!" if score == total else
                              "კარგია. ყოველ შეცდომასთან ახსნაა — ნახე, რუკის რომელ ნიშანს უნდა დაკვირვებოდი." if score >= 4 else
                              "ჯერ რუკის სათაური და პირობითი ნიშნები (ლეგენდა) წაიკითხე: ფერები, ისრები, ნიშნები. "
                              "მერე კითხვას რუკაზე უპასუხე და ბოლოს შენი ცოდნით შეამოწმე.")}

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"maps": len(lst["maps"]), "tried": lst["tried"], "done": lst["done"]}
