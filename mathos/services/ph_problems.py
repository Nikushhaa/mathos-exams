"""Physics stage f7: problems 38–41 with the way to the answer.

Same flow as the open tasks of history and geography: the student writes the solution to every question → ``submit``
stores it in ``ph_tasks`` (task ``problem``) with an automatic first estimate (only the final answer is looked for) and
returns the model solution step by step → the student scores the steps (``assess`` — the score that counts) or asks the
AI examiner (``ai_review``). XP: 3 per point of improvement on the best assessed score for that problem, once per attempt.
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
from mathos.subjects import physics_problems as pp
from mathos.subjects.physics import PhysicsLibrary

log = logging.getLogger(__name__)

XP_PER_POINT = 3
MAX_CHARS = 4000
TASK = "problem"


class PhProblemError(MathOSError):
    code = "problem"


class PhProblemService:
    def __init__(self, library: PhysicsLibrary, db: Database, profile: ProfileService, clock: Clock, reviewer: AiReviewer | None) -> None:
        self.lib, self.db, self.profile, self.clock, self.reviewer = library, db, profile, clock, reviewer

    def _task(self, task_id: Any) -> dict[str, Any]:
        t = self.lib.tasks.get(str(task_id))
        if t is None:
            raise NotFoundError(str(task_id), message_ka="ამოცანა ვერ მოიძებნა.")
        return t

    def _ai_ready(self) -> bool:
        return bool(self.reviewer and self.reviewer.store.status()["configured"])

    # ------------------------------------------------------------ lists
    def _rows(self, task_id: str | None = None) -> list[Any]:
        sql = "SELECT * FROM ph_tasks WHERE task = ?" + (" AND set_id = ?" if task_id else "") + " ORDER BY id"
        return self.db.query(sql, (TASK, task_id) if task_id else (TASK,))

    def _best(self) -> dict[str, dict[str, Any]]:
        best: dict[str, dict[str, Any]] = {}
        for r in self._rows():
            b = best.setdefault(r["set_id"], {"attempts": 0, "best": None})
            b["attempts"] += 1
            if json.loads(r["answers_json"]).get("self") is not None:
                b["best"] = max(b["best"] or 0, int(r["score"]))
        return best

    def usage(self) -> dict[str, int]:
        return {k: v["attempts"] for k, v in self._best().items()}

    def list(self) -> dict[str, Any]:
        best = self._best()
        order = list(self.lib.cards)
        items = [{"id": t["id"], "points": t["points"], "position": pp.position_name(t["points"]), "title_ka": t["title_ka"], "topic": t["topic"],
                  "topic_name_ka": self.lib.cards[t["topic"]]["name_ka"], "total": t["points"], "figure": bool(t.get("figure")),
                  "attempts": best.get(t["id"], {}).get("attempts", 0), "best": best.get(t["id"], {}).get("best")}
                 for t in sorted(self.lib.tasks.values(), key=lambda t: (t["points"], order.index(t["topic"]), t["id"]))]
        groups = [{"position": "38", "points": 3, "name_ka": "38 — ამოცანა (3 ქულა)", "tasks": sum(1 for i in items if i["points"] == 3)},
                  {"position": "39–41", "points": 5, "name_ka": "39–41 — ამოცანები (5 ქულა თითო)", "tasks": sum(1 for i in items if i["points"] == 5)}]
        return {"items": items, "groups": groups, "note_ka": self.lib.tasks_note_ka, "ai": self._ai_ready(), "rules_ka": pp.RULES_KA,
                "tried": sum(1 for i in items if i["attempts"]), "done": sum(1 for i in items if i["best"] == i["total"])}

    def get(self, task_id: Any) -> dict[str, Any]:
        t = self._task(task_id)
        lst = self.list()
        ids = [i["id"] for i in lst["items"]]
        i = ids.index(t["id"])
        me = lst["items"][i]
        return {**self.lib.task_public(t["id"]), "best": me["best"], "attempts": me["attempts"], "ai": lst["ai"],
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None, "note_ka": lst["note_ka"]}

    # ------------------------------------------------------------ attempts
    def submit(self, task_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        t = self._task(task_id)
        if not isinstance(answers, list):
            raise PhProblemError("bad answers", message_ka="ამოხსნა ვერ წავიკითხე.")
        n = len(t["questions"])
        clean = [(str(answers[i]) if i < len(answers) and isinstance(answers[i], str) else "").strip()[:MAX_CHARS] for i in range(n)]
        if not any(clean):
            raise PhProblemError("empty", message_ka="ჯერ ერთ კითხვაზე მაინც დაწერე ამოხსნა.")
        est = pp.estimate(t, clean)
        auto = sum(e["points"] for e in est)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO ph_tasks (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, xp_awarded) "
                             "VALUES (?,?,?,?,?,?,?,?,0)",
                             (TASK, t["id"], self.clock.now_iso(), self.profile.today().isoformat(), auto, t["points"],
                              json.dumps({"answers": clean, "auto": [e["points"] for e in est], "self": None, "ai": None}, ensure_ascii=False), ms))
            attempt_id = cur.lastrowid
        self.profile.log("ph_task", t["id"], {"task": TASK, "auto": auto})
        log.info("Physics problem '%s': auto %d/%d", t["id"], auto, t["points"])
        return self.attempt(attempt_id)

    def _row(self, attempt_id: Any) -> Any:
        try:
            row = self.db.query_one("SELECT * FROM ph_tasks WHERE id = ? AND task = ?", (int(attempt_id), TASK))
        except (TypeError, ValueError):
            row = None
        if row is None:
            raise NotFoundError(str(attempt_id), message_ka="ამოხსნა ვერ მოიძებნა.")
        return row

    def attempt(self, attempt_id: Any) -> dict[str, Any]:
        row = self._row(attempt_id)
        t = self._task(row["set_id"])
        data = json.loads(row["answers_json"])
        est = pp.estimate(t, data["answers"])
        model = pp.model(t)
        return {"attempt_id": row["id"], "id": t["id"], "points": t["points"], "total": t["points"], "score": int(row["score"]),
                "assessed": data["self"] is not None, "xp": int(row["xp_awarded"]), "auto": sum(e["points"] for e in est),
                "ai": data.get("ai"), "ai_available": self._ai_ready(), "title_ka": t["title_ka"], "math": True,
                "questions": [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "answer": data["answers"][i], "estimate": est[i],
                               "model": model[i], "self": data["self"][i] if data["self"] is not None else None}
                              for i, q in enumerate(t["questions"])],
                "rules_ka": pp.RULES_KA}

    def assess(self, attempt_id: Any, points: Any) -> dict[str, Any]:
        row = self._row(attempt_id)
        t = self._task(row["set_id"])
        qs = t["questions"]
        if not isinstance(points, list) or len(points) != len(qs):
            raise PhProblemError("bad points", message_ka="შეფასება ვერ წავიკითხე.")
        clean = []
        for p, q in zip(points, qs):
            if not isinstance(p, int) or isinstance(p, bool) or not 0 <= p <= q["points"]:
                raise PhProblemError("bad points", message_ka=f"{q['n']}: ქულა 0-დან {q['points']}-მდე უნდა იყოს.")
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
            tx.execute("UPDATE ph_tasks SET score = ?, answers_json = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (score, json.dumps(data, ensure_ascii=False), xp, row["id"]))
        level = self.profile.add_xp(xp) if xp else None
        return {**self.attempt(row["id"]), "xp_now": xp, "level": level}

    def ai_review(self, attempt_id: Any) -> dict[str, Any]:
        if not self.reviewer:
            raise PhProblemError("no ai", message_ka="AI-შეფასება მიუწვდომელია.")
        row = self._row(attempt_id)
        t = self._task(row["set_id"])
        data = json.loads(row["answers_json"])
        items = [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"],
                  "model_ka": " ".join(q["model_ka"]) + (" " + " ".join(t.get("notes_ka") or []) if t.get("notes_ka") else ""),
                  "rules_ka": "Each step of the scheme is 1 point; a step counts if it is shown (any correct method)."} for q in t["questions"]]
        review = self.reviewer.review_ph(task_ka=f"Physics problem ({t['points']} points): {t['title_ka']}",
                                         context=t["text_ka"] + ("\n(The problem has a figure; the data needed are in the text.)" if t.get("figure") else ""),
                                         items=items, answers=data["answers"])
        data["ai"] = review
        with self.db.transaction() as tx:
            tx.execute("UPDATE ph_tasks SET answers_json = ? WHERE id = ?", (json.dumps(data, ensure_ascii=False), row["id"]))
        return self.attempt(row["id"])

    def history(self, task_id: Any) -> list[dict[str, Any]]:
        t = self._task(task_id)
        return [{"attempt_id": r["id"], "at": r["submitted_at"], "score": int(r["score"]),
                 "assessed": json.loads(r["answers_json"]).get("self") is not None} for r in reversed(self._rows(t["id"]))]

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"items": len(lst["items"]), "tried": lst["tried"], "done": lst["done"]}
