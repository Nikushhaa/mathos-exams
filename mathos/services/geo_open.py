"""Geography stage g7: the open tasks 28–37.

Same flow as the history open tasks: the student writes the answers → ``submit`` stores them in ``geo_tasks``
(task ``open``) with an automatic first estimate and returns the model answers → the student corrects the estimate
(``assess`` — the score that counts) or asks the AI examiner (``ai_review``). XP: 3 per point of improvement on the
best assessed score for that task, given once per attempt.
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
from mathos.subjects import geography_open as go
from mathos.subjects.geography import GeographyLibrary

log = logging.getLogger(__name__)

XP_PER_POINT = 3
MAX_CHARS = 4000
TASK = "open"


class GeoOpenError(MathOSError):
    code = "open_task"


class GeoOpenService:
    def __init__(self, library: GeographyLibrary, db: Database, profile: ProfileService, clock: Clock,
                 reviewer: AiReviewer | None) -> None:
        self.lib, self.db, self.profile, self.clock, self.reviewer = library, db, profile, clock, reviewer

    def _task(self, task_id: Any) -> dict[str, Any]:
        t = self.lib.open_tasks.get(str(task_id))
        if t is None:
            raise NotFoundError(str(task_id), message_ka="დავალება ვერ მოიძებნა.")
        return t

    @staticmethod
    def total(t: dict[str, Any]) -> int:
        return go.POINTS[t["type"]]

    def _ai_ready(self) -> bool:
        return bool(self.reviewer and self.reviewer.store.status()["configured"])

    # ------------------------------------------------------------ lists
    def _rows(self, task_id: str | None = None) -> list[Any]:
        sql = "SELECT * FROM geo_tasks WHERE task = ?" + (" AND set_id = ?" if task_id else "") + " ORDER BY id"
        return self.db.query(sql, (TASK, task_id) if task_id else (TASK,))

    def _best(self) -> dict[str, dict[str, Any]]:
        best: dict[str, dict[str, Any]] = {}
        for r in self._rows():
            b = best.setdefault(r["set_id"], {"attempts": 0, "best": None})
            b["attempts"] += 1
            if json.loads(r["answers_json"]).get("self") is not None:
                b["best"] = max(b["best"] or 0, int(r["score"]))
        return best

    def list(self) -> dict[str, Any]:
        best = self._best()
        items = [{"id": t["id"], "type": t["type"], "type_name_ka": go.TYPE_NAMES[t["type"]], "title_ka": t["title_ka"],
                  "total": self.total(t), "region": bool(t.get("region")),
                  "attempts": best.get(t["id"], {}).get("attempts", 0), "best": best.get(t["id"], {}).get("best")}
                 for t in sorted(self.lib.open_tasks.values(), key=lambda t: (int(t["type"]), t["id"]))]
        types = [{"type": k, "name_ka": v, "points": go.POINTS[k], "tasks": sum(1 for i in items if i["type"] == k)}
                 for k, v in go.TYPE_NAMES.items()]
        return {"items": items, "types": types, "note_ka": self.lib.open_note_ka, "ai": self._ai_ready(),
                "tried": sum(1 for i in items if i["attempts"]), "done": sum(1 for i in items if i["best"] == i["total"])}

    def get(self, task_id: Any) -> dict[str, Any]:
        t = self._task(task_id)
        lst = self.list()
        ids = [i["id"] for i in lst["items"]]
        i = ids.index(t["id"])
        me = lst["items"][i]
        return {**self.lib.open_public(t["id"]), "best": me["best"], "attempts": me["attempts"], "ai": lst["ai"],
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None, "note_ka": lst["note_ka"]}

    def regions(self) -> dict[str, Any]:
        """Reference for the regions of Georgia (the data behind the task-37 sets)."""
        best = self._best()
        out = [{"id": t["id"], **t["region"], "best": best.get(t["id"], {}).get("best"), "total": self.total(t)}
               for t in self.lib.open_tasks.values() if t.get("region")]
        return {"regions": out, "note_ka": self.lib.open_note_ka}

    # ------------------------------------------------------------ attempts
    def submit(self, task_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        t = self._task(task_id)
        if not isinstance(answers, list):
            raise GeoOpenError("bad answers", message_ka="პასუხები ვერ წავიკითხე.")
        n = len(t["questions"])
        clean = [(str(answers[i]) if i < len(answers) and isinstance(answers[i], str) else "").strip()[:MAX_CHARS] for i in range(n)]
        if not any(clean):
            raise GeoOpenError("empty", message_ka="ჯერ ერთ კითხვას მაინც უპასუხე.")
        est = go.estimate(t, clean)
        auto = sum(e["points"] for e in est)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO geo_tasks (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, xp_awarded) "
                             "VALUES (?,?,?,?,?,?,?,?,0)",
                             (TASK, t["id"], self.clock.now_iso(), self.profile.today().isoformat(), auto, self.total(t),
                              json.dumps({"answers": clean, "auto": [e["points"] for e in est], "self": None, "ai": None}, ensure_ascii=False), ms))
            attempt_id = cur.lastrowid
        self.profile.log("geo_task", t["id"], {"task": TASK, "auto": auto})
        log.info("Geography open task '%s': auto %d/%d", t["id"], auto, self.total(t))
        return self.attempt(attempt_id)

    def _row(self, attempt_id: Any) -> Any:
        try:
            row = self.db.query_one("SELECT * FROM geo_tasks WHERE id = ? AND task = ?", (int(attempt_id), TASK))
        except (TypeError, ValueError):
            row = None
        if row is None:
            raise NotFoundError(str(attempt_id), message_ka="ნამუშევარი ვერ მოიძებნა.")
        return row

    def attempt(self, attempt_id: Any) -> dict[str, Any]:
        row = self._row(attempt_id)
        t = self._task(row["set_id"])
        data = json.loads(row["answers_json"])
        est = go.estimate(t, data["answers"])
        model = go.model(t)
        return {"attempt_id": row["id"], "id": t["id"], "type": t["type"], "total": self.total(t), "score": int(row["score"]),
                "assessed": data["self"] is not None, "xp": int(row["xp_awarded"]), "auto": sum(e["points"] for e in est),
                "ai": data.get("ai"), "ai_available": self._ai_ready(), "region": t.get("region"),
                "questions": [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "answer": data["answers"][i], "estimate": est[i],
                               "model": model[i], "self": data["self"][i] if data["self"] is not None else None}
                              for i, q in enumerate(t["questions"])],
                "rules_ka": go.RULES_KA}

    def assess(self, attempt_id: Any, points: Any) -> dict[str, Any]:
        row = self._row(attempt_id)
        t = self._task(row["set_id"])
        qs = t["questions"]
        if not isinstance(points, list) or len(points) != len(qs):
            raise GeoOpenError("bad points", message_ka="შეფასება ვერ წავიკითხე.")
        clean = []
        for p, q in zip(points, qs):
            if not isinstance(p, int) or isinstance(p, bool) or not 0 <= p <= q["points"]:
                raise GeoOpenError("bad points", message_ka=f"{q['n']}: ქულა 0-დან {q['points']}-მდე უნდა იყოს.")
            clean.append(p)
        data = json.loads(row["answers_json"])
        first = data["self"] is None
        data["self"] = clean
        score = sum(clean)
        xp = 0
        if first:
            prev = max((int(r["score"]) for r in self._rows(t["id"]) if r["id"] != row["id"] and json.loads(r["answers_json"]).get("self") is not None),
                       default=0)
            xp = XP_PER_POINT * max(0, score - prev)
        with self.db.transaction() as tx:
            tx.execute("UPDATE geo_tasks SET score = ?, answers_json = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (score, json.dumps(data, ensure_ascii=False), xp, row["id"]))
        level = self.profile.add_xp(xp) if xp else None
        return {**self.attempt(row["id"]), "xp_now": xp, "level": level}

    def ai_review(self, attempt_id: Any) -> dict[str, Any]:
        if not self.reviewer:
            raise GeoOpenError("no ai", message_ka="AI-შეფასება მიუწვდომელია.")
        row = self._row(attempt_id)
        t = self._task(row["set_id"])
        data = json.loads(row["answers_json"])
        table = t.get("table")
        context = t["intro_ka"] + ("\nTABLE: " + "; ".join(f"{a}: {b}" for a, b in table["rows"]) if table else "")
        items = [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "model_ka": q["model_ka"],
                  "rules_ka": go.RULES_KA[1] if q["kind"] == "num" else ""} for q in t["questions"]]
        review = self.reviewer.review_geo(task_ka=f"Geography open task {t['type']}: {go.TYPE_NAMES[t['type']]}", context=context,
                                          items=items, answers=data["answers"])
        data["ai"] = review
        with self.db.transaction() as tx:
            tx.execute("UPDATE geo_tasks SET answers_json = ? WHERE id = ?", (json.dumps(data, ensure_ascii=False), row["id"]))
        return self.attempt(row["id"])

    def history(self, task_id: Any) -> list[dict[str, Any]]:
        t = self._task(task_id)
        return [{"attempt_id": r["id"], "at": r["submitted_at"], "score": int(r["score"]),
                 "assessed": json.loads(r["answers_json"]).get("self") is not None} for r in reversed(self._rows(t["id"]))]

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"items": len(lst["items"]), "tried": lst["tried"], "done": lst["done"]}
