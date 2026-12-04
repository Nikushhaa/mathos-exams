"""Georgian stage 8: the exam simulation — the whole July test in one 3-hour session.

Like the real test (NAEC 2026 format, ``exam_format.json``):

* I. text editing (16 points) — one text with seeded errors, rewritten in full from an empty field;
* II. reading comprehension (10 points) — the student chooses one of two texts and answers its ten questions;
* III. essay (34 points) — on the statement about the text chosen in part II.

Drafts are saved on the server while the student works (``state_json``), so closing the window loses
nothing; the deadline is fixed when the exam starts. ``finish`` grades parts I and II automatically
(editing by the exam's 8 + 2 + 6 scheme, reading by right answers) and stores the essay as a submitted
essay — its points come from the student's self-assessment by the ten criteria (or the AI estimate)
and are filled in whenever that exists. Results also count in the ordinary practice history.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.ka_editing import KaEditingService
from mathos.services.ka_essay import KaEssayService
from mathos.services.ka_reading import KaReadingService
from mathos.services.profile import ProfileService
from mathos.subjects.georgian import GeorgianLibrary
from mathos.subjects.georgian_editing import check

MINUTES = 180
MAX_TEXT = 30_000


class KaExamError(MathOSError):
    code = "exam"


class KaExamService:
    def __init__(self, library: GeorgianLibrary, db: Database, profile: ProfileService, clock: Clock,
                 editing: KaEditingService, reading: KaReadingService, essay: KaEssayService) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock
        self.editing = editing
        self.reading = reading
        self.essay = essay

    # ------------------------------------------------------------ helpers
    def _row(self, exam_id: Any):
        try:
            eid = int(exam_id)
        except (TypeError, ValueError):
            eid = -1
        row = self.db.query_one("SELECT * FROM ka_exams WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(exam_id), message_ka="გამოცდა ვერ მოიძებნა.")
        return row

    def _remaining_ms(self, row) -> int:
        deadline = datetime.fromisoformat(row["deadline_at"])
        return max(0, int((deadline - self.clock.now()).total_seconds() * 1000))

    def _exam_sets(self) -> list[str]:
        """Reading sets that have the exam's ten questions."""
        return [s.id for s in self.lib.reading.sets.values()
                if len(s.questions) >= 10 and f"p-{s.id}" in self.lib.essay.prompts]

    def _prompt_for(self, set_id: str) -> dict[str, Any] | None:
        return next((p for p in self.lib.essay.prompts.values() if p["reading_set"] == set_id), None)

    def _least_used(self, ids: list[str], table: str, col: str, k: int, rng: random.Random) -> list[str]:
        used = {r[col]: int(r["n"]) for r in self.db.query(f"SELECT {col}, COUNT(*) n FROM {table} GROUP BY {col}")}
        shuffled = ids[:]
        rng.shuffle(shuffled)
        return sorted(shuffled, key=lambda i: used.get(i, 0))[:k]

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = self.db.query("SELECT * FROM ka_exams ORDER BY id DESC LIMIT 50") if self.profile.exists() else []
        history = [self._summary(r) for r in rows]
        open_exam = next((h for h in history if not h["finished"] and h["remaining_ms"] > 0), None)
        return {"format": self.lib.exam_format, "minutes": MINUTES, "history": history, "open": open_exam,
                "available": bool(self.lib.editing.texts) and len(self._exam_sets()) >= 2}

    def _essay_points(self, row) -> dict[str, Any] | None:
        return self.essay.points(row["essay_id"]) if row["essay_id"] else None

    def _summary(self, row) -> dict[str, Any]:
        ess = self._essay_points(row)
        finished = bool(row["finished_at"])
        auto = (row["editing_points"] or 0) + (row["reading_points"] or 0)
        return {"id": row["id"], "started_at": row["started_at"], "finished_at": row["finished_at"],
                "finished": finished, "remaining_ms": 0 if finished else self._remaining_ms(row),
                "editing": row["editing_points"], "reading": row["reading_points"],
                "essay": ess["points"] if ess else None, "essay_source": ess["source"] if ess else None,
                "essay_id": row["essay_id"], "auto": auto, "total": auto + ess["points"] if (finished and ess) else None,
                "reading_set_id": row["reading_set_id"]}

    def get(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        t = self.lib.editing.texts[row["editing_text_id"]]
        options = json.loads(row["reading_options"])
        rng = random.Random(f"exam:{row['id']}")
        texts = []
        for sid in options:
            s = self.lib.reading.sets[sid]
            qs = []
            for q in s.questions:
                opts = [q.answer_ka, *q.wrong_ka]
                rng.shuffle(opts)
                qs.append({"n": q.n, "q_ka": q.q_ka, "options": opts})
            prompt = self._prompt_for(sid)
            work = self.lib.works.get(s.work_id, {})
            author = self.lib.authors.get(work.get("author_id", ""), {})
            texts.append({"id": sid, "title_ka": s.title_ka, "intro_ka": s.intro_ka, "passage_ka": s.passage_ka,
                          "work_title_ka": work.get("title_ka"), "author_ka": author.get("name_ka"),
                          "questions": qs, "statement_ka": prompt["statement_ka"] if prompt else ""})
        out = {"id": row["id"], "started_at": row["started_at"], "deadline_at": row["deadline_at"],
               "remaining_ms": self._remaining_ms(row), "finished": bool(row["finished_at"]),
               "editing": {"id": t.id, "title_ka": t.title_ka, "text_ka": t.wrong_ka},
               "texts": texts, "task_ka": self.lib.essay.task_ka, "state": json.loads(row["state_json"] or "{}"),
               "format": {p["id"]: {"name_ka": p["name_ka"], "points": p["points"], "description_ka": p["description_ka"],
                                    "rules_ka": p.get("rules_ka", [])} for p in self.lib.exam_format.get("parts", [])}}
        if row["finished_at"]:
            out["result"] = self.result(row["id"])
        return out

    def result(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        if not row["finished_at"]:
            raise KaExamError("open", message_ka="გამოცდა ჯერ არ დასრულებულა.")
        stored = json.loads(row["result_json"] or "{}")
        return {**stored, **self._summary(row)}

    # ------------------------------------------------------------ the session
    def start(self) -> dict[str, Any]:
        self.profile.require()
        sets = self._exam_sets()
        if not self.lib.editing.texts or len(sets) < 2:
            raise KaExamError("content", message_ka="გამოცდისთვის საკმარისი მასალა არ არის.")
        for r in self.db.query("SELECT * FROM ka_exams WHERE finished_at IS NULL ORDER BY id DESC"):
            if self._remaining_ms(r) > 0:
                return self.get(r["id"])                   # one open exam at a time
            self.finish(r["id"])                           # time ran out while the app was closed
        rng = random.Random(self.clock.now_iso())
        text_id = self._least_used(list(self.lib.editing.texts), "ka_edits", "text_id", 1, rng)[0]
        options = self._least_used(sets, "ka_reading", "set_id", 2, rng)
        now = self.clock.now()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO ka_exams (started_at, deadline_at, study_day, editing_text_id, reading_options) "
                             "VALUES (?,?,?,?,?)", (now.isoformat(timespec="seconds"),
                                                    (now + timedelta(minutes=MINUTES)).isoformat(timespec="seconds"),
                                                    self.profile.today().isoformat(), text_id, json.dumps(options)))
            eid = cur.lastrowid
        self.profile.log("ka_exam_start", str(eid), {"editing": text_id, "reading": options})
        return self.get(eid)

    def _clean_state(self, row, state: Any) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise KaExamError("bad state", message_ka="მონაცემები არასწორად არის გადმოცემული.")
        options = json.loads(row["reading_options"])
        out: dict[str, Any] = {}
        for key in ("edit_text", "essay_text"):
            v = state.get(key, "")
            out[key] = v[:MAX_TEXT] if isinstance(v, str) else ""
        out["reading_set"] = state.get("reading_set") if state.get("reading_set") in options else None
        answers = state.get("reading_answers")
        out["reading_answers"] = [a if isinstance(a, str) else None for a in answers][:20] if isinstance(answers, list) else []
        try:
            out["essay_ms"] = max(0, int(state.get("essay_ms", 0)))
        except (TypeError, ValueError):
            out["essay_ms"] = 0
        return out

    def save(self, exam_id: Any, state: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise KaExamError("finished", message_ka="გამოცდა უკვე დასრულებულია.")
        clean = self._clean_state(row, state)
        with self.db.transaction() as tx:
            tx.execute("UPDATE ka_exams SET state_json = ?, reading_set_id = ? WHERE id = ?",
                       (json.dumps(clean, ensure_ascii=False), clean["reading_set"], row["id"]))
        return {"saved_at": self.clock.now_iso(), "remaining_ms": self._remaining_ms(row)}

    def finish(self, exam_id: Any, state: Any = None) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            return self.get(row["id"])
        if state is not None:
            self.save(row["id"], state)
            row = self._row(row["id"])
        st = json.loads(row["state_json"] or "{}")
        result: dict[str, Any] = {"over_time": self._remaining_ms(row) == 0}

        # I. editing
        text = self.lib.editing.texts[row["editing_text_id"]]
        edit_text = st.get("edit_text", "")
        if edit_text.strip():
            graded = check(text, edit_text)
            self.editing.submit(text.id, edit_text, "exam")
            result["editing_detail"] = {"exam": graded["exam"], "fixed": graded["fixed"], "total": graded["total"],
                                        "extra": graded["extra_count"], "complete": graded["complete"]}
            editing_points = graded["exam"]["points"]
        else:
            result["editing_detail"] = None
            editing_points = 0

        # II. reading (only the chosen text counts)
        set_id = st.get("reading_set")
        answers = st.get("reading_answers") or []
        reading_points = 0
        result["reading_detail"] = None
        if set_id:
            s = self.lib.reading.sets[set_id]
            answers = (answers + [None] * len(s.questions))[:len(s.questions)]
            if any(answers):
                res = self.reading.submit(set_id, answers)
                reading_points = res["score"]
                result["reading_detail"] = {"score": res["score"], "total": res["total"],
                                            "wrong": [r["n"] for r in res["results"] if not r["correct"]]}

        # III. essay (on the chosen text's statement)
        essay_id = None
        essay_text = st.get("essay_text", "")
        prompt = self._prompt_for(set_id) if set_id else None
        if essay_text.strip() and prompt:
            essay_id = self.essay.submit_new(prompt["id"], essay_text, st.get("essay_ms", 0))["id"]
        result["essay_missing_ka"] = (None if essay_id else
                                      "თხზულება არ დაწერილა" + ("" if set_id else " (ტექსტი არ აგირჩევია)") + ".")
        with self.db.transaction() as tx:
            tx.execute("UPDATE ka_exams SET finished_at = ?, editing_points = ?, reading_points = ?, essay_id = ?, "
                       "result_json = ? WHERE id = ?", (self.clock.now_iso(), editing_points, reading_points, essay_id,
                                                         json.dumps(result, ensure_ascii=False), row["id"]))
        self.profile.register_study_day()
        self.profile.log("ka_exam_finish", str(row["id"]), {"editing": editing_points, "reading": reading_points})
        return self.get(row["id"])

    def abandon(self, exam_id: Any) -> dict[str, Any]:
        """Delete an unfinished exam (nothing is graded or recorded)."""
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise KaExamError("finished", message_ka="დასრულებული გამოცდა არ წაიშლება.")
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM ka_exams WHERE id = ?", (row["id"],))
        return {"deleted": row["id"]}
