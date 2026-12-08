"""Physics stage f8: the exam simulation — the whole test in one timed session (3 hours, 63 points, 41 items), and progress.

Parts, as in NAEC's format: 1–35 closed questions with five options (35 points), 36–37 matching (5 + 5) and 38–41
problems with the way to the answer (3 + 5 + 5 + 5). The 35 questions are two closed questions from every program
topic (20), nine questions with a figure from nine topics and six calculation problems from six topics, in program
order. 36–37 are two "how does it change" tasks on different topics; 38 is a 3-point problem and 39–41 three 5-point
problems on three other topics — the least practised ones. Answers are saved on the server and the deadline is fixed at
the start; an exam whose time ran out while the app was closed is finished on the next start.

``finish`` grades 1–35 here, sends the matching grids through ``PhMatchingService`` and every answered problem through
``PhProblemService`` (so they also appear in the practice history). Problems get an automatic first estimate; the
student's self-assessment (or the AI examiner's points) replaces it as soon as it exists. Pass mark: 16 points (25 %).
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.ph_practice import PhMatchingService
from mathos.services.ph_problems import PhProblemService
from mathos.services.profile import ProfileService
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.physics import PhysicsLibrary

MINUTES = 180
CLOSED = 35
TESTS_PER_TOPIC, GRAPHS, CALC = 2, 9, 6
MATCHING = ("36", "37")
PROBLEMS = {"38": 3, "39": 5, "40": 5, "41": 5}
MAX_POINTS = CLOSED + 5 * len(MATCHING) + sum(PROBLEMS.values())
PASS = 16
XP_PER_CLOSED_POINT = 1
MAX_TEXT = 4000
PARTS = [("closed", "1–35", CLOSED, "დახურული დავალებები"), ("matching", "36–37", 10, "შესაბამისობა"),
         ("problems", "38–41", sum(PROBLEMS.values()), "ამოცანები")]


class PhExamError(MathOSError):
    code = "exam"


class PhExamService:
    def __init__(self, library: PhysicsLibrary, db: Database, profile: ProfileService, clock: Clock,
                 matching: PhMatchingService, problems: PhProblemService) -> None:
        self.lib, self.db, self.profile, self.clock, self.matching, self.problems = library, db, profile, clock, matching, problems

    # ------------------------------------------------------------ helpers
    def _bank(self, qid: str) -> Exercise:
        bank = self.lib.calc if qid.startswith("calc:") else self.lib.graphs if qid.startswith("graph:") else self.lib.tests
        return bank[qid]

    def _row(self, exam_id: Any) -> Any:
        try:
            eid = int(exam_id)
        except (TypeError, ValueError):
            eid = -1
        row = self.db.query_one("SELECT * FROM ph_exams WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(exam_id), message_ka="გამოცდა ვერ მოიძებნა.")
        return row

    def _remaining_ms(self, row: Any) -> int:
        return max(0, int((datetime.fromisoformat(row["deadline_at"]) - self.clock.now()).total_seconds() * 1000))

    def _by_topic(self, bank: dict[str, Exercise]) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for qid, e in bank.items():
            out.setdefault(e.topic, []).append(qid)
        return out

    def available(self) -> bool:
        tests = self._by_topic(self.lib.tests)
        change = {t["topic"] for t in self.lib.matching.values() if t["kind"] == "change"}
        five = {t["topic"] for t in self.lib.tasks.values() if t["points"] == 5}
        return (all(len(tests.get(t, [])) >= TESTS_PER_TOPIC for t in self.lib.cards) and len(self._by_topic(self.lib.graphs)) >= GRAPHS
                and len(self._by_topic(self.lib.calc)) >= CALC and len(change) >= 2 and len(five) >= 3
                and any(t["points"] == 3 for t in self.lib.tasks.values()))

    def _pick_closed(self, rng: random.Random) -> list[str]:
        order = list(self.lib.cards)
        tests, graphs, calc = self._by_topic(self.lib.tests), self._by_topic(self.lib.graphs), self._by_topic(self.lib.calc)
        picked = [q for t in order for q in rng.sample(tests[t], TESTS_PER_TOPIC)]
        picked += [rng.choice(graphs[t]) for t in rng.sample(sorted(graphs), GRAPHS)]
        picked += [rng.choice(calc[t]) for t in rng.sample(sorted(calc), CALC)]
        rank = {qid: (order.index(self._bank(qid).topic), rng.random()) for qid in picked}
        return sorted(picked, key=lambda q: rank[q])

    def _least_used(self, ids: list[str], used: dict[str, int], rng: random.Random) -> list[str]:
        rng.shuffle(ids)
        return sorted(ids, key=lambda i: used.get(i, 0))

    def _pick_matching(self, rng: random.Random) -> dict[str, str]:
        used = {r["set_id"]: int(r["n"]) for r in self.db.query("SELECT set_id, COUNT(*) n FROM ph_tasks WHERE task = 'matching' GROUP BY set_id")}
        ids = self._least_used([t["id"] for t in self.lib.matching.values() if t["kind"] == "change"], used, rng)
        first = ids[0]
        second = next((i for i in ids[1:] if self.lib.matching[i]["topic"] != self.lib.matching[first]["topic"]), ids[1])
        return {"36": first, "37": second}

    def _pick_problems(self, rng: random.Random) -> dict[str, str]:
        used = self.problems.usage()
        three = self._least_used([t["id"] for t in self.lib.tasks.values() if t["points"] == 3], used, rng)[0]
        topics = {self.lib.tasks[three]["topic"]}
        out = {"38": three}
        five = self._least_used([t["id"] for t in self.lib.tasks.values() if t["points"] == 5], used, rng)
        for pos in ("39", "40", "41"):
            pid = next((i for i in five if self.lib.tasks[i]["topic"] not in topics and i not in out.values()),
                       next(i for i in five if i not in out.values()))
            out[pos] = pid
            topics.add(self.lib.tasks[pid]["topic"])
        order = list(self.lib.cards)
        late = sorted((out[p] for p in ("39", "40", "41")), key=lambda i: order.index(self.lib.tasks[i]["topic"]))
        return {"38": three, "39": late[0], "40": late[1], "41": late[2]}

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = self.db.query("SELECT * FROM ph_exams ORDER BY id DESC LIMIT 50") if self.profile.exists() else []
        history = [self._summary(r) for r in rows]
        return {"minutes": MINUTES, "max_points": MAX_POINTS, "pass": PASS, "available": self.available(),
                "parts": [{"key": k, "numbers": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
                "history": history, "open": next((h for h in history if not h["finished"] and h["remaining_ms"] > 0), None),
                "pass_ka": f"მინიმალური კომპეტენციის ზღვარი — {PASS} ქულა (25 %), NAEC-ის ფიზიკის სახელმძღვანელოს მიხედვით."}

    def _problem_parts(self, attempts: dict[str, int]) -> dict[str, dict[str, Any]]:
        out = {}
        for pos, aid in attempts.items():
            try:
                a = self.problems.attempt(aid)
            except NotFoundError:
                continue
            out[pos] = {"attempt_id": aid, "score": a["score"], "assessed": a["assessed"], "total": a["total"]}
        return out

    def _summary(self, row: Any) -> dict[str, Any]:
        finished = bool(row["finished_at"])
        res = json.loads(row["result_json"] or "{}") if finished else {}
        probs = self._problem_parts(res.get("problem_attempts", {})) if finished else {}
        closed = res.get("parts", {}).get("closed", {}).get("score") if finished else None
        matching = res.get("parts", {}).get("matching", {}).get("score") if finished else None
        prob_score = sum(p["score"] for p in probs.values())
        total = (closed or 0) + (matching or 0) + prob_score if finished else None
        return {"id": row["id"], "started_at": row["started_at"], "finished_at": row["finished_at"], "finished": finished,
                "remaining_ms": 0 if finished else self._remaining_ms(row), "max_points": MAX_POINTS, "pass": PASS,
                "total": total, "closed": closed, "matching": matching, "problems": prob_score if finished else None,
                "problem_parts": probs, "passed": finished and total is not None and total >= PASS,
                "final": finished and all(p["assessed"] for p in probs.values())}

    def get(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        items = json.loads(row["items_json"])
        closed = []
        for qid in items["closed"]:
            e = self._bank(qid)
            closed.append({"id": qid, "q_ka": e.q_ka, "options": items["options"][qid], "figure": e.figure or None, "topic": e.topic})
        out = {"id": row["id"], "started_at": row["started_at"], "deadline_at": row["deadline_at"],
               "remaining_ms": self._remaining_ms(row), "finished": bool(row["finished_at"]), "minutes": MINUTES,
               "state": json.loads(row["state_json"] or "{}"), "max_points": MAX_POINTS, "pass": PASS,
               "parts": [{"key": k, "numbers": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
               "closed": closed,
               "matching": [{"n": n, **self.lib.matching_public(items["matching"][n])} for n in MATCHING],
               "problems": [{"n": n, **self.lib.task_public(items["problems"][n])} for n in PROBLEMS]}
        if row["finished_at"]:
            out["result"] = self.result(row["id"])
        return out

    def result(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        if not row["finished_at"]:
            raise PhExamError("open", message_ka="გამოცდა ჯერ არ დასრულებულა.")
        return {**json.loads(row["result_json"] or "{}"), **self._summary(row)}

    # ------------------------------------------------------------ the session
    def start(self) -> dict[str, Any]:
        self.profile.require()
        if not self.available():
            raise PhExamError("content", message_ka="გამოცდისთვის საკმარისი მასალა არ არის.")
        for r in self.db.query("SELECT * FROM ph_exams WHERE finished_at IS NULL ORDER BY id DESC"):
            if self._remaining_ms(r) > 0:
                return self.get(r["id"])
            self.finish(r["id"])
        rng = random.Random(self.clock.now_iso())
        closed = self._pick_closed(rng)
        items = {"closed": closed, "options": {qid: self._bank(qid).options(rng) for qid in closed},
                 "matching": self._pick_matching(rng), "problems": self._pick_problems(rng)}
        now = self.clock.now()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO ph_exams (started_at, deadline_at, study_day, items_json) VALUES (?,?,?,?)",
                             (now.isoformat(timespec="seconds"), (now + timedelta(minutes=MINUTES)).isoformat(timespec="seconds"),
                              self.profile.today().isoformat(), json.dumps(items, ensure_ascii=False)))
            eid = int(cur.lastrowid)
        self.profile.log("ph_exam_start", str(eid), {"matching": items["matching"], "problems": items["problems"]})
        return self.get(eid)

    def _clean_state(self, state: Any, items: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise PhExamError("bad state", message_ka="მონაცემები არასწორად არის გადმოცემული.")
        is_idx = lambda x: isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 5   # noqa: E731
        closed = state.get("closed") if isinstance(state.get("closed"), dict) else {}
        letters = self.lib.letters
        raw_m = state.get("matching") if isinstance(state.get("matching"), dict) else {}
        matching = {}
        for n in MATCHING:
            v = raw_m.get(n) if isinstance(raw_m.get(n), list) else []
            matching[n] = [sorted({x for x in (v[i] if i < len(v) and isinstance(v[i], list) else []) if x in letters}, key=letters.index)
                           for i in range(6)]
        raw_p = state.get("problems") if isinstance(state.get("problems"), dict) else {}
        probs = {}
        for n, pid in items["problems"].items():
            k = len(self.lib.tasks[pid]["questions"])
            v = raw_p.get(n) if isinstance(raw_p.get(n), list) else []
            probs[n] = [(v[i] if i < len(v) and isinstance(v[i], str) else "")[:MAX_TEXT] for i in range(k)]
        return {"closed": {k: v for k, v in closed.items() if k in items["closed"] and is_idx(v)}, "matching": matching, "problems": probs,
                "flags": [k for k in (state.get("flags") or []) if isinstance(k, str) and k in items["closed"]][:CLOSED]}

    def save(self, exam_id: Any, state: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise PhExamError("finished", message_ka="გამოცდა უკვე დასრულებულია.")
        clean = self._clean_state(state, json.loads(row["items_json"]))
        with self.db.transaction() as tx:
            tx.execute("UPDATE ph_exams SET state_json = ? WHERE id = ?", (json.dumps(clean, ensure_ascii=False), row["id"]))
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
                                "correct": chosen is not None and opts[chosen] == e.answer, "explain_ka": e.explain_ka, "topic": e.topic,
                                "figure": e.figure or None})
        closed_score = sum(r["correct"] for r in closed_rows)
        match_rows = {}
        for n in MATCHING:
            tid = items["matching"][n]
            if any(st["matching"][n]):
                res = self.matching.submit(tid, st["matching"][n])
            else:
                res = {**self.matching.grade(tid, st["matching"][n]), "score": 0}
            match_rows[n] = {"id": tid, "title_ka": self.lib.matching[tid]["title_ka"], "score": res["score"], "total": 5, "columns": res["columns"],
                             "empty": not any(st["matching"][n])}
        match_score = sum(m["score"] for m in match_rows.values())
        attempts = {n: self.problems.submit(pid, st["problems"][n])["attempt_id"] for n, pid in items["problems"].items() if any(st["problems"][n])}
        xp = XP_PER_CLOSED_POINT * closed_score
        result = {"over_time": self._remaining_ms(row) == 0,
                  "parts": {"closed": {"score": closed_score, "total": CLOSED, "items": closed_rows},
                            "matching": {"score": match_score, "total": 10, "items": match_rows}},
                  "problem_attempts": attempts, "problem_ids": items["problems"], "xp_closed": xp,
                  "missing": [n for n in PROBLEMS if n not in attempts] + [n for n in MATCHING if match_rows[n]["empty"]]}
        auto = sum(self.problems.attempt(a)["score"] for a in attempts.values())
        with self.db.transaction() as tx:
            tx.execute("UPDATE ph_exams SET finished_at = ?, result_json = ?, total = ? WHERE id = ?",
                       (self.clock.now_iso(), json.dumps(result, ensure_ascii=False), closed_score + match_score + auto, row["id"]))
        if xp:
            self.profile.add_xp(xp)
        self.profile.register_study_day()
        self.profile.log("ph_exam_finish", str(row["id"]), {"closed": closed_score, "matching": match_score, "problems_auto": auto})
        return self.get(row["id"])

    def abandon(self, exam_id: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise PhExamError("finished", message_ka="დასრულებული გამოცდა არ წაიშლება.")
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM ph_exams WHERE id = ?", (row["id"],))
        return {"deleted": row["id"]}

    # ------------------------------------------------------------ progress
    def progress(self, banks: dict[str, dict[str, Any]]) -> dict[str, Any]:
        """``banks``: stats() of drill, tests, calc, graphs — per-topic known/total."""
        topics = [{"id": tid, "n": c["n"], "name_ka": c["name_ka"], **{k: v["topics"][tid] for k, v in banks.items()}}
                  for tid, c in self.lib.cards.items()]
        exams = [h for h in self.overview()["history"] if h["finished"]]
        return {"topics": topics, "matching": self.matching.list(), "problems": self.problems.list(), "exams": exams,
                "max_points": MAX_POINTS, "pass": PASS}
