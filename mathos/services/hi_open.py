"""History stages h6–h7: the open tasks — 37 (event) and 38 (written source).

Flow: the student writes the answers → ``submit`` stores them in ``hi_tasks`` (task ``event`` or ``source``) with an
automatic first estimate (key elements found) and returns the model answers → the student corrects the estimate
against the model (``assess``; this is the score that counts) or asks the AI examiner (``ai_review``) and may take
its points. XP: 3 per point of improvement on the best assessed score for that task, given once per attempt.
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
from mathos.subjects import history_open as ho
from mathos.subjects.history import HistoryLibrary

log = logging.getLogger(__name__)

XP_PER_POINT = 3
MAX_CHARS = 4000


class HiOpenError(MathOSError):
    code = "open_task"


class HiOpenService:
    def __init__(self, library: HistoryLibrary, db: Database, profile: ProfileService, clock: Clock,
                 reviewer: AiReviewer | None, kind: str) -> None:
        assert kind in ("event", "source")
        self.lib, self.db, self.profile, self.clock, self.reviewer, self.kind = library, db, profile, clock, reviewer, kind

    # ------------------------------------------------------------ content
    @property
    def bank(self) -> dict[str, dict[str, Any]]:
        return self.lib.events if self.kind == "event" else self.lib.sources

    @property
    def total(self) -> int:
        return 5 if self.kind == "event" else 14

    def _item(self, item_id: Any) -> dict[str, Any]:
        x = self.bank.get(str(item_id))
        if x is None:
            raise NotFoundError(str(item_id), message_ka="დავალება ვერ მოიძებნა.")
        return x

    def questions(self, x: dict[str, Any]) -> list[dict[str, Any]]:
        """Questions with what the examiner needs (rules, model) — for the AI and the exam."""
        if self.kind == "event":
            model = ho.event_model(x)
            rules = ho.EVENT_RULES_KA
            return [{**q, "model_ka": "; ".join(model[i]["items_ka"]), "rules_ka": rules[min(i, 1) if i < 3 else 2]}
                    for i, q in enumerate(x["questions"])]
        return [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "model_ka": q["model_ka"]} for q in x["questions"]]

    def public(self, x: dict[str, Any]) -> dict[str, Any]:
        return ho.event_public(x) if self.kind == "event" else ho.source_public(x)

    def model(self, x: dict[str, Any]) -> list[dict[str, Any]]:
        return ho.event_model(x) if self.kind == "event" else ho.source_model(x)

    def estimate(self, x: dict[str, Any], answers: list[str]) -> list[dict[str, Any]]:
        return ho.estimate_event(x, answers) if self.kind == "event" else ho.estimate_source(x, answers)

    # ------------------------------------------------------------ lists
    def _rows(self, item_id: str | None = None) -> list[Any]:
        sql = "SELECT * FROM hi_tasks WHERE task = ?" + (" AND set_id = ?" if item_id else "") + " ORDER BY id"
        return self.db.query(sql, (self.kind, item_id) if item_id else (self.kind,))

    def _best(self) -> dict[str, dict[str, int]]:
        best: dict[str, dict[str, int]] = {}
        for r in self._rows():
            b = best.setdefault(r["set_id"], {"attempts": 0, "best": None})
            b["attempts"] += 1
            if json.loads(r["answers_json"]).get("self") is not None:
                b["best"] = max(b["best"] or 0, int(r["score"]))
        return best

    def list(self) -> dict[str, Any]:
        best = self._best()
        order = list(self.lib.cards)
        items = []
        for x in sorted(self.bank.values(), key=lambda x: order.index(x["section"])):
            card = self.lib.cards[x["section"]]
            items.append({"id": x["id"], "title_ka": x.get("event_ka") or x.get("title_ka"), "author_ka": x.get("author_ka", ""),
                          "section": x["section"], "section_n": card["n"], "section_name_ka": card["name_ka"], "total": self.total,
                          "attempts": best.get(x["id"], {}).get("attempts", 0), "best": best.get(x["id"], {}).get("best")})
        note = self.lib.events_note_ka if self.kind == "event" else self.lib.sources_note_ka
        return {"items": items, "note_ka": note, "total": self.total, "ai": bool(self.reviewer and self.reviewer.store.status()["configured"]),
                "tried": sum(1 for i in items if i["attempts"]), "done": sum(1 for i in items if i["best"] == self.total)}

    def get(self, item_id: Any) -> dict[str, Any]:
        x = self._item(item_id)
        lst = self.list()
        ids = [i["id"] for i in lst["items"]]
        i = ids.index(x["id"])
        me = next(it for it in lst["items"] if it["id"] == x["id"])
        return {**self.public(x), "best": me["best"], "attempts": me["attempts"], "total": self.total, "ai": lst["ai"],
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None, "note_ka": lst["note_ka"]}

    # ------------------------------------------------------------ attempts
    @staticmethod
    def clean_answers(answers: Any, n: int) -> list[str]:
        if not isinstance(answers, list):
            raise HiOpenError("bad answers", message_ka="პასუხები ვერ წავიკითხე.")
        return [(str(answers[i]) if i < len(answers) and isinstance(answers[i], str) else "").strip()[:MAX_CHARS] for i in range(n)]

    def submit(self, item_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        x = self._item(item_id)
        qs = x["questions"]
        clean = self.clean_answers(answers, len(qs))
        if not any(clean):
            raise HiOpenError("empty", message_ka="ჯერ ერთ კითხვას მაინც უპასუხე.")
        est = self.estimate(x, clean)
        auto = sum(e["points"] for e in est)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO hi_tasks (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, xp_awarded) "
                             "VALUES (?,?,?,?,?,?,?,?,0)",
                             (self.kind, x["id"], self.clock.now_iso(), self.profile.today().isoformat(), auto, self.total,
                              json.dumps({"answers": clean, "auto": [e["points"] for e in est], "self": None, "ai": None}, ensure_ascii=False), ms))
            attempt_id = cur.lastrowid
        self.profile.log("hi_task", x["id"], {"task": self.kind, "auto": auto})
        log.info("History %s '%s': auto %d/%d", self.kind, x["id"], auto, self.total)
        return self.attempt(attempt_id)

    def _row(self, attempt_id: Any) -> Any:
        try:
            row = self.db.query_one("SELECT * FROM hi_tasks WHERE id = ? AND task = ?", (int(attempt_id), self.kind))
        except (TypeError, ValueError):
            row = None
        if row is None:
            raise NotFoundError(str(attempt_id), message_ka="ნამუშევარი ვერ მოიძებნა.")
        return row

    def attempt(self, attempt_id: Any) -> dict[str, Any]:
        row = self._row(attempt_id)
        x = self._item(row["set_id"])
        data = json.loads(row["answers_json"])
        est = self.estimate(x, data["answers"])
        model = self.model(x)
        qs = x["questions"]
        return {"attempt_id": row["id"], "id": x["id"], "total": self.total, "score": int(row["score"]), "assessed": data["self"] is not None,
                "xp": int(row["xp_awarded"]), "auto": sum(e["points"] for e in est), "ai": data.get("ai"),
                "ai_available": bool(self.reviewer and self.reviewer.store.status()["configured"]),
                "questions": [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "answer": data["answers"][i],
                               "estimate": est[i], "model": model[i],
                               "self": data["self"][i] if data["self"] is not None else None} for i, q in enumerate(qs)],
                "rules_ka": ho.EVENT_RULES_KA if self.kind == "event" else []}

    def assess(self, attempt_id: Any, points: Any) -> dict[str, Any]:
        row = self._row(attempt_id)
        x = self._item(row["set_id"])
        qs = x["questions"]
        if not isinstance(points, list) or len(points) != len(qs):
            raise HiOpenError("bad points", message_ka="შეფასება ვერ წავიკითხე.")
        clean = []
        for p, q in zip(points, qs):
            if not isinstance(p, int) or isinstance(p, bool) or not 0 <= p <= q["points"]:
                raise HiOpenError("bad points", message_ka=f"{q['n']}: ქულა 0-დან {q['points']}-მდე უნდა იყოს.")
            clean.append(p)
        data = json.loads(row["answers_json"])
        first = data["self"] is None
        data["self"] = clean
        score = sum(clean)
        xp = 0
        if first:
            prev = max((int(r["score"]) for r in self._rows(x["id"]) if r["id"] != row["id"] and json.loads(r["answers_json"]).get("self") is not None),
                       default=0)
            xp = XP_PER_POINT * max(0, score - prev)
        with self.db.transaction() as tx:
            tx.execute("UPDATE hi_tasks SET score = ?, answers_json = ?, xp_awarded = xp_awarded + ? WHERE id = ?",
                       (score, json.dumps(data, ensure_ascii=False), xp, row["id"]))
        level = self.profile.add_xp(xp) if xp else None
        return {**self.attempt(row["id"]), "xp_now": xp, "level": level}

    def ai_review(self, attempt_id: Any) -> dict[str, Any]:
        if not self.reviewer:
            raise HiOpenError("no ai", message_ka="AI-შეფასება მიუწვდომელია.")
        row = self._row(attempt_id)
        x = self._item(row["set_id"])
        data = json.loads(row["answers_json"])
        if self.kind == "event":
            task, context = "Task 37: analysis and evaluation of a historical event", f"EVENT: {x['event_ka']}"
        else:
            task = "Task 38: analysis of a written historical source"
            context = f"SOURCE ({x['author_ka']}, {x['work_ka']}):\n" + "\n".join(x["paragraphs"])
        review = self.reviewer.review_hi(task_ka=task, context=context, items=self.questions(x), answers=data["answers"])
        data["ai"] = review
        with self.db.transaction() as tx:
            tx.execute("UPDATE hi_tasks SET answers_json = ? WHERE id = ?", (json.dumps(data, ensure_ascii=False), row["id"]))
        return self.attempt(row["id"])

    def history(self, item_id: Any) -> list[dict[str, Any]]:
        x = self._item(item_id)
        return [{"attempt_id": r["id"], "at": r["submitted_at"], "score": int(r["score"]),
                 "assessed": json.loads(r["answers_json"]).get("self") is not None} for r in reversed(self._rows(x["id"]))]

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"items": len(lst["items"]), "tried": lst["tried"], "done": lst["done"]}
