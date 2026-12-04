"""History stage h8: the exam simulation — the whole test in one timed session (160 minutes, 60 points), and progress.

Parts, as in the test: 1–35 closed questions (35 points), 36 historical map (6), 37 event analysis (5), 38 written
source (14). The 35 questions come from the closed-question bank — at least two per program topic, in program order;
the map, event and source are the least used ones. Answers are saved on the server and the deadline is fixed at the
start; an exam whose time ran out while the app was closed is finished on the next start.

``finish`` grades the closed part here and the map, event and source through the ordinary services, so the results
also appear in the practice history. Tasks 37 and 38 get an automatic first estimate; the student's self-assessment
(or the AI examiner's points, if taken) replaces it as soon as it exists.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.hi_maps import HiMapService
from mathos.services.hi_open import HiOpenService
from mathos.services.profile import ProfileService
from mathos.subjects.history import HistoryLibrary

MINUTES = 160
CLOSED = 35
MIN_PER_SECTION = 2
XP_PER_CLOSED_POINT = 1
PARTS = [("closed", "1–35", 35, "დახურული დავალებები"), ("map", "36", 6, "ისტორიული რუკის ანალიზი"),
         ("event", "37", 5, "ისტორიული მოვლენის ანალიზი და შეფასება"), ("source", "38", 14, "წერილობითი წყაროს ანალიზი")]
MAX_POINTS = sum(p[2] for p in PARTS)
MAX_TEXT = 4000


class HiExamError(MathOSError):
    code = "exam"


class HiExamService:
    def __init__(self, library: HistoryLibrary, db: Database, profile: ProfileService, clock: Clock,
                 maps: HiMapService, events: HiOpenService, sources: HiOpenService) -> None:
        self.lib, self.db, self.profile, self.clock = library, db, profile, clock
        self.maps, self.events, self.sources = maps, events, sources

    # ------------------------------------------------------------ helpers
    def _row(self, exam_id: Any) -> Any:
        try:
            eid = int(exam_id)
        except (TypeError, ValueError):
            eid = -1
        row = self.db.query_one("SELECT * FROM hi_exams WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(exam_id), message_ka="გამოცდა ვერ მოიძებნა.")
        return row

    def _remaining_ms(self, row: Any) -> int:
        return max(0, int((datetime.fromisoformat(row["deadline_at"]) - self.clock.now()).total_seconds() * 1000))

    def available(self) -> bool:
        return len(self.lib.tests) >= CLOSED and bool(self.lib.maps) and bool(self.lib.events) and bool(self.lib.sources)

    def _least_used(self, ids: list[str], task: str, rng: random.Random) -> str:
        used = {r["set_id"]: int(r["n"]) for r in self.db.query("SELECT set_id, COUNT(*) n FROM hi_tasks WHERE task = ? GROUP BY set_id", (task,))}
        shuffled = ids[:]
        rng.shuffle(shuffled)
        return sorted(shuffled, key=lambda i: used.get(i, 0))[0]

    def _pick_closed(self, rng: random.Random) -> list[str]:
        by_section: dict[str, list[str]] = {}
        for qid, e in self.lib.tests.items():
            by_section.setdefault(e.topic, []).append(qid)
        picked: list[str] = []
        for ids in by_section.values():
            picked += rng.sample(ids, min(MIN_PER_SECTION, len(ids)))
        rest = [q for q in self.lib.tests if q not in picked]
        picked += rng.sample(rest, CLOSED - len(picked))
        order = list(self.lib.cards)
        return sorted(picked, key=lambda q: (order.index(self.lib.tests[q].topic), int(q.rsplit(":q", 1)[1])))

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = self.db.query("SELECT * FROM hi_exams ORDER BY id DESC LIMIT 50") if self.profile.exists() else []
        history = [self._summary(r) for r in rows]
        return {"minutes": MINUTES, "max_points": MAX_POINTS, "available": self.available(),
                "parts": [{"key": k, "numbers": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
                "history": history, "open": next((h for h in history if not h["finished"] and h["remaining_ms"] > 0), None),
                "pass_ka": self.lib.exam_format.get("pass_ka", "")}

    def _open_part(self, attempt_id: int | None, svc: HiOpenService) -> dict[str, Any] | None:
        if not attempt_id:
            return None
        try:
            a = svc.attempt(attempt_id)
        except NotFoundError:
            return None
        return {"attempt_id": attempt_id, "score": a["score"], "assessed": a["assessed"], "total": a["total"]}

    def _summary(self, row: Any) -> dict[str, Any]:
        finished = bool(row["finished_at"])
        res = json.loads(row["result_json"] or "{}") if finished else {}
        parts = res.get("parts", {})
        ev, src = self._open_part(res.get("event_attempt"), self.events), self._open_part(res.get("source_attempt"), self.sources)
        total = None
        if finished:
            total = parts.get("closed", {}).get("score", 0) + parts.get("map", {}).get("score", 0) + (ev or {}).get("score", 0) + (src or {}).get("score", 0)
        return {"id": row["id"], "started_at": row["started_at"], "finished_at": row["finished_at"], "finished": finished,
                "remaining_ms": 0 if finished else self._remaining_ms(row), "max_points": MAX_POINTS, "total": total,
                "closed": parts.get("closed", {}).get("score") if finished else None, "map": parts.get("map", {}).get("score") if finished else None,
                "event": ev, "source": src,
                "final": finished and all(p is None or p["assessed"] for p in (ev, src))}

    def get(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        items = json.loads(row["items_json"])
        closed = []
        for qid in items["closed"]:
            e = self.lib.tests[qid]
            closed.append({"id": qid, "q_ka": e.q_ka, "options": items["options"][qid],
                           "section_n": self.lib.cards[e.topic]["n"]})
        out = {"id": row["id"], "started_at": row["started_at"], "deadline_at": row["deadline_at"],
               "remaining_ms": self._remaining_ms(row), "finished": bool(row["finished_at"]), "minutes": MINUTES,
               "state": json.loads(row["state_json"] or "{}"),
               "parts": [{"key": k, "numbers": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
               "closed": closed, "map": self.lib.map_public(items["map"]),
               "event": self.events.public(self.lib.events[items["event"]]),
               "source": self.sources.public(self.lib.sources[items["source"]])}
        if row["finished_at"]:
            out["result"] = self.result(row["id"])
        return out

    def result(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        if not row["finished_at"]:
            raise HiExamError("open", message_ka="გამოცდა ჯერ არ დასრულებულა.")
        return {**json.loads(row["result_json"] or "{}"), **self._summary(row)}

    # ------------------------------------------------------------ the session
    def start(self) -> dict[str, Any]:
        self.profile.require()
        if not self.available():
            raise HiExamError("content", message_ka="გამოცდისთვის საკმარისი მასალა არ არის.")
        for r in self.db.query("SELECT * FROM hi_exams WHERE finished_at IS NULL ORDER BY id DESC"):
            if self._remaining_ms(r) > 0:
                return self.get(r["id"])
            self.finish(r["id"])
        rng = random.Random(self.clock.now_iso())
        closed = self._pick_closed(rng)
        options = {}
        for qid in closed:
            e = self.lib.tests[qid]
            options[qid] = e.options(rng)
        items = {"closed": closed, "options": options,
                 "map": self._least_used(list(self.lib.maps), "map", rng),
                 "event": self._least_used(list(self.lib.events), "event", rng),
                 "source": self._least_used(list(self.lib.sources), "source", rng)}
        now = self.clock.now()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO hi_exams (started_at, deadline_at, study_day, items_json) VALUES (?,?,?,?)",
                             (now.isoformat(timespec="seconds"), (now + timedelta(minutes=MINUTES)).isoformat(timespec="seconds"),
                              self.profile.today().isoformat(), json.dumps(items, ensure_ascii=False)))
            eid = int(cur.lastrowid)
        self.profile.log("hi_exam_start", str(eid), {k: items[k] for k in ("map", "event", "source")})
        return self.get(eid)

    @staticmethod
    def _clean_state(state: Any, items: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise HiExamError("bad state", message_ka="მონაცემები არასწორად არის გადმოცემული.")
        is_idx = lambda x: isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 4   # noqa: E731
        closed = state.get("closed") if isinstance(state.get("closed"), dict) else {}
        mp = state.get("map") if isinstance(state.get("map"), list) else []

        def texts(v: Any, n: int) -> list[str]:
            v = v if isinstance(v, list) else []
            return [(v[i] if i < len(v) and isinstance(v[i], str) else "")[:MAX_TEXT] for i in range(n)]

        return {"closed": {k: v for k, v in closed.items() if k in items["closed"] and is_idx(v)},
                "map": [x if is_idx(x) else None for x in mp[:6]] + [None] * (6 - len(mp[:6])),
                "event": texts(state.get("event"), 4), "source": texts(state.get("source"), 10),
                "flags": [k for k in (state.get("flags") or []) if isinstance(k, str) and k in items["closed"]][:CLOSED]}

    def save(self, exam_id: Any, state: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise HiExamError("finished", message_ka="გამოცდა უკვე დასრულებულია.")
        clean = self._clean_state(state, json.loads(row["items_json"]))
        with self.db.transaction() as tx:
            tx.execute("UPDATE hi_exams SET state_json = ? WHERE id = ?", (json.dumps(clean, ensure_ascii=False), row["id"]))
        return {"saved_at": self.clock.now_iso(), "remaining_ms": self._remaining_ms(row)}

    def finish(self, exam_id: Any, state: Any = None) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            return self.get(row["id"])
        if state is not None:
            self.save(row["id"], state)
            row = self._row(row["id"])
        items = json.loads(row["items_json"])
        st = self._clean_state(json.loads(row["state_json"] or "{}") or {}, items)
        closed_rows = []
        for qid in items["closed"]:
            e = self.lib.tests[qid]
            opts = items["options"][qid]
            chosen = st["closed"].get(qid)
            closed_rows.append({"id": qid, "q_ka": e.q_ka, "answer": e.answer, "chosen": chosen, "correct_index": opts.index(e.answer),
                                "correct": chosen is not None and opts[chosen] == e.answer, "explain_ka": e.explain_ka,
                                "section": e.topic})
        closed_score = sum(r["correct"] for r in closed_rows)
        parts: dict[str, Any] = {"closed": {"score": closed_score, "total": 35, "items": closed_rows}}
        map_res = None
        if any(a is not None for a in st["map"]):
            map_res = self.maps.submit(items["map"], st["map"])
        parts["map"] = {"score": map_res["score"] if map_res else 0, "total": 6, "answered": map_res is not None,
                        "questions": map_res["questions"] if map_res else []}
        event_attempt = self.events.submit(items["event"], st["event"])["attempt_id"] if any(st["event"]) else None
        source_attempt = self.sources.submit(items["source"], st["source"])["attempt_id"] if any(st["source"]) else None
        xp = XP_PER_CLOSED_POINT * closed_score
        result = {"over_time": self._remaining_ms(row) == 0, "parts": parts, "event_attempt": event_attempt,
                  "source_attempt": source_attempt, "xp_closed": xp,
                  "missing_ka": [n for n, a in (("37-ე დავალება", event_attempt), ("38-ე დავალება", source_attempt)) if not a]}
        with self.db.transaction() as tx:
            tx.execute("UPDATE hi_exams SET finished_at = ?, result_json = ?, total = ? WHERE id = ?",
                       (self.clock.now_iso(), json.dumps(result, ensure_ascii=False), closed_score + parts["map"]["score"], row["id"]))
        if xp:
            self.profile.add_xp(xp)
        self.profile.register_study_day()
        self.profile.log("hi_exam_finish", str(row["id"]), {"closed": closed_score, "map": parts["map"]["score"]})
        return self.get(row["id"])

    def abandon(self, exam_id: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise HiExamError("finished", message_ka="დასრულებული გამოცდა არ წაიშლება.")
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM hi_exams WHERE id = ?", (row["id"],))
        return {"deleted": row["id"]}

    # ------------------------------------------------------------ progress
    def progress(self, chrono: dict[str, Any], tests: dict[str, Any]) -> dict[str, Any]:
        topics = []
        for sid, card in self.lib.cards.items():
            c, t = chrono["topics"][sid], tests["topics"][sid]
            topics.append({"id": sid, "n": card["n"], "name_ka": card["name_ka"], "chrono": c, "tests": t})
        exams = [h for h in self.overview()["history"] if h["finished"]]
        return {"topics": topics, "maps": self.maps.list(), "events": self.events.list(), "sources": self.sources.list(),
                "exams": exams, "max_points": MAX_POINTS}
