"""Geography stage g8: the exam simulation — the whole test in one timed session (160 minutes, 59 points), and progress.

Parts, as in the test: 1–27 closed questions (27 points) and the open tasks 28–37 (32 points). The 27 questions are
one closed question from each of the 20 program topics plus four calculations and three figure questions (a figure is
shown with its question); the open part is one task of every position 28–37, the least used ones. Answers are saved on
the server and the deadline is fixed at the start; an exam whose time ran out while the app was closed is finished on
the next start.

``finish`` grades the closed part here and sends every answered open task through ``GeoOpenService``, so the results
also appear in the practice history. Open tasks get an automatic first estimate; the student's self-assessment (or the
AI examiner's points, if taken) replaces it as soon as it exists. NAEC's geography guide states no pass mark.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.geo_open import GeoOpenService
from mathos.services.profile import ProfileService
from mathos.subjects import geography_open as go
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.geography import GeographyLibrary

MINUTES = 160
CLOSED = 27
CALC, CHARTS = 4, 3
OPEN_POINTS = sum(go.POINTS.values())
MAX_POINTS = CLOSED + OPEN_POINTS
XP_PER_CLOSED_POINT = 1
MAX_TEXT = 4000
PARTS = [("closed", "1–27", CLOSED, "დახურული დავალებები"), ("open", "28–37", OPEN_POINTS, "ღია დავალებები")]


class GeoExamError(MathOSError):
    code = "exam"


class GeoExamService:
    def __init__(self, library: GeographyLibrary, db: Database, profile: ProfileService, clock: Clock, open_tasks: GeoOpenService) -> None:
        self.lib, self.db, self.profile, self.clock, self.open = library, db, profile, clock, open_tasks

    # ------------------------------------------------------------ helpers
    def _bank(self, qid: str) -> Exercise:
        bank = self.lib.calc if qid.startswith("calc:") else self.lib.charts if qid.startswith("chart:") else self.lib.tests
        return bank[qid]

    def _row(self, exam_id: Any) -> Any:
        try:
            eid = int(exam_id)
        except (TypeError, ValueError):
            eid = -1
        row = self.db.query_one("SELECT * FROM geo_exams WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(exam_id), message_ka="გამოცდა ვერ მოიძებნა.")
        return row

    def _remaining_ms(self, row: Any) -> int:
        return max(0, int((datetime.fromisoformat(row["deadline_at"]) - self.clock.now()).total_seconds() * 1000))

    def available(self) -> bool:
        topics = {e.topic for e in self.lib.tests.values()}
        return (len(topics) + CALC + CHARTS == CLOSED and len(self.lib.calc) >= CALC and len(self.lib.charts) >= CHARTS
                and all(any(t["type"] == k for t in self.lib.open_tasks.values()) for k in go.POINTS))

    def _pick_closed(self, rng: random.Random) -> list[str]:
        order = list(self.lib.cards)
        by_topic: dict[str, list[str]] = {}
        for qid, e in self.lib.tests.items():
            by_topic.setdefault(e.topic, []).append(qid)
        picked = [rng.choice(by_topic[t]) for t in order if t in by_topic]
        calc_topics: dict[str, list[str]] = {}
        for qid, e in self.lib.calc.items():
            calc_topics.setdefault(e.topic, []).append(qid)
        for t in rng.sample(sorted(calc_topics), CALC):
            picked.append(rng.choice(calc_topics[t]))
        chart_topics: dict[str, list[str]] = {}
        for qid, e in self.lib.charts.items():
            chart_topics.setdefault(e.topic, []).append(qid)
        for t in rng.sample(sorted(chart_topics), CHARTS):
            picked.append(rng.choice(chart_topics[t]))
        return picked

    def _pick_open(self, rng: random.Random) -> dict[str, str]:
        used = {r["set_id"]: int(r["n"]) for r in self.db.query("SELECT set_id, COUNT(*) n FROM geo_tasks WHERE task = 'open' GROUP BY set_id")}
        out = {}
        for typ in go.POINTS:
            ids = [t["id"] for t in self.lib.open_tasks.values() if t["type"] == typ]
            rng.shuffle(ids)
            out[typ] = sorted(ids, key=lambda i: used.get(i, 0))[0]
        return out

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = self.db.query("SELECT * FROM geo_exams ORDER BY id DESC LIMIT 50") if self.profile.exists() else []
        history = [self._summary(r) for r in rows]
        return {"minutes": MINUTES, "max_points": MAX_POINTS, "available": self.available(),
                "parts": [{"key": k, "numbers": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
                "open_types": [{"type": k, "name_ka": v, "points": go.POINTS[k]} for k, v in go.TYPE_NAMES.items()],
                "history": history, "open": next((h for h in history if not h["finished"] and h["remaining_ms"] > 0), None),
                "pass_ka": "NAEC-ის გეოგრაფიის სახელმძღვანელოში გამოცდის ზღვარი არ არის მითითებული."}

    def _open_parts(self, attempts: dict[str, int]) -> dict[str, dict[str, Any]]:
        out = {}
        for typ, aid in attempts.items():
            try:
                a = self.open.attempt(aid)
            except NotFoundError:
                continue
            out[typ] = {"attempt_id": aid, "score": a["score"], "assessed": a["assessed"], "total": a["total"]}
        return out

    def _summary(self, row: Any) -> dict[str, Any]:
        finished = bool(row["finished_at"])
        res = json.loads(row["result_json"] or "{}") if finished else {}
        opens = self._open_parts(res.get("open_attempts", {})) if finished else {}
        closed = res.get("parts", {}).get("closed", {}).get("score") if finished else None
        open_score = sum(p["score"] for p in opens.values())
        return {"id": row["id"], "started_at": row["started_at"], "finished_at": row["finished_at"], "finished": finished,
                "remaining_ms": 0 if finished else self._remaining_ms(row), "max_points": MAX_POINTS,
                "total": (closed or 0) + open_score if finished else None, "closed": closed, "open": open_score if finished else None,
                "open_parts": opens, "final": finished and all(p["assessed"] for p in opens.values())}

    def get(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        items = json.loads(row["items_json"])
        closed = []
        for qid in items["closed"]:
            e = self._bank(qid)
            closed.append({"id": qid, "q_ka": e.q_ka, "options": items["options"][qid], "figure": e.figure or None})
        out = {"id": row["id"], "started_at": row["started_at"], "deadline_at": row["deadline_at"],
               "remaining_ms": self._remaining_ms(row), "finished": bool(row["finished_at"]), "minutes": MINUTES,
               "state": json.loads(row["state_json"] or "{}"), "max_points": MAX_POINTS,
               "parts": [{"key": k, "numbers": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
               "closed": closed, "open": [self.lib.open_public(items["open"][typ]) for typ in go.POINTS]}
        if row["finished_at"]:
            out["result"] = self.result(row["id"])
        return out

    def result(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        if not row["finished_at"]:
            raise GeoExamError("open", message_ka="გამოცდა ჯერ არ დასრულებულა.")
        return {**json.loads(row["result_json"] or "{}"), **self._summary(row)}

    # ------------------------------------------------------------ the session
    def start(self) -> dict[str, Any]:
        self.profile.require()
        if not self.available():
            raise GeoExamError("content", message_ka="გამოცდისთვის საკმარისი მასალა არ არის.")
        for r in self.db.query("SELECT * FROM geo_exams WHERE finished_at IS NULL ORDER BY id DESC"):
            if self._remaining_ms(r) > 0:
                return self.get(r["id"])
            self.finish(r["id"])
        rng = random.Random(self.clock.now_iso())
        closed = self._pick_closed(rng)
        items = {"closed": closed, "options": {qid: self._bank(qid).options(rng) for qid in closed}, "open": self._pick_open(rng)}
        now = self.clock.now()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO geo_exams (started_at, deadline_at, study_day, items_json) VALUES (?,?,?,?)",
                             (now.isoformat(timespec="seconds"), (now + timedelta(minutes=MINUTES)).isoformat(timespec="seconds"),
                              self.profile.today().isoformat(), json.dumps(items, ensure_ascii=False)))
            eid = int(cur.lastrowid)
        self.profile.log("geo_exam_start", str(eid), {"open": items["open"]})
        return self.get(eid)

    def _clean_state(self, state: Any, items: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise GeoExamError("bad state", message_ka="მონაცემები არასწორად არის გადმოცემული.")
        is_idx = lambda x: isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 4   # noqa: E731
        closed = state.get("closed") if isinstance(state.get("closed"), dict) else {}
        raw_open = state.get("open") if isinstance(state.get("open"), dict) else {}
        opens = {}
        for typ, tid in items["open"].items():
            n = len(self.lib.open_tasks[tid]["questions"])
            v = raw_open.get(typ) if isinstance(raw_open.get(typ), list) else []
            opens[typ] = [(v[i] if i < len(v) and isinstance(v[i], str) else "")[:MAX_TEXT] for i in range(n)]
        return {"closed": {k: v for k, v in closed.items() if k in items["closed"] and is_idx(v)}, "open": opens,
                "flags": [k for k in (state.get("flags") or []) if isinstance(k, str) and k in items["closed"]][:CLOSED]}

    def save(self, exam_id: Any, state: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise GeoExamError("finished", message_ka="გამოცდა უკვე დასრულებულია.")
        clean = self._clean_state(state, json.loads(row["items_json"]))
        with self.db.transaction() as tx:
            tx.execute("UPDATE geo_exams SET state_json = ? WHERE id = ?", (json.dumps(clean, ensure_ascii=False), row["id"]))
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
            e = self._bank(qid)
            opts = items["options"][qid]
            chosen = st["closed"].get(qid)
            closed_rows.append({"id": qid, "q_ka": e.q_ka, "answer": e.answer, "chosen": chosen, "correct_index": opts.index(e.answer),
                                "correct": chosen is not None and opts[chosen] == e.answer, "explain_ka": e.explain_ka, "topic": e.topic})
        closed_score = sum(r["correct"] for r in closed_rows)
        attempts = {typ: self.open.submit(tid, st["open"][typ])["attempt_id"] for typ, tid in items["open"].items() if any(st["open"][typ])}
        xp = XP_PER_CLOSED_POINT * closed_score
        result = {"over_time": self._remaining_ms(row) == 0, "parts": {"closed": {"score": closed_score, "total": CLOSED, "items": closed_rows}},
                  "open_attempts": attempts, "open_tasks": items["open"], "xp_closed": xp,
                  "missing": [typ for typ in go.POINTS if typ not in attempts]}
        auto = sum(self.open.attempt(a)["score"] for a in attempts.values())
        with self.db.transaction() as tx:
            tx.execute("UPDATE geo_exams SET finished_at = ?, result_json = ?, total = ? WHERE id = ?",
                       (self.clock.now_iso(), json.dumps(result, ensure_ascii=False), closed_score + auto, row["id"]))
        if xp:
            self.profile.add_xp(xp)
        self.profile.register_study_day()
        self.profile.log("geo_exam_finish", str(row["id"]), {"closed": closed_score, "open_auto": auto})
        return self.get(row["id"])

    def abandon(self, exam_id: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise GeoExamError("finished", message_ka="დასრულებული გამოცდა არ წაიშლება.")
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM geo_exams WHERE id = ?", (row["id"],))
        return {"deleted": row["id"]}

    # ------------------------------------------------------------ progress
    def progress(self, terms: dict[str, Any], tests: dict[str, Any], calc: dict[str, Any], charts: dict[str, Any],
                 maps: dict[str, Any]) -> dict[str, Any]:
        topics = [{"id": tid, "n": c["n"], "name_ka": c["name_ka"], "section_n": c["section_n"], "terms": terms["topics"][tid],
                   "tests": tests["topics"][tid]} for tid, c in self.lib.cards.items()]
        skills = [{"id": k, "title_ka": v["title_ka"], "kind": "calc", **calc["topics"][k]} for k, v in self.lib.calc_topics().items()] + \
                 [{"id": k, "title_ka": v["title_ka"], "kind": "charts", **charts["topics"][k]} for k, v in self.lib.chart_topics().items()]
        exams = [h for h in self.overview()["history"] if h["finished"]]
        return {"topics": topics, "skills": skills, "maps": maps, "open": self.open.list(), "exams": exams, "max_points": MAX_POINTS}
