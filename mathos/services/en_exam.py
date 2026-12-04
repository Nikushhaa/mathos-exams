"""English stage e8: the exam simulation — tasks 2–7 of the test in one timed session, and progress.

Task 1 (listening, 8 points) is not part of the app, so a simulation is worth 62 of the test's 70 points:
paragraph matching 8, reading multiple choice 8, vocabulary 12, grammar cloze 12, dialogue 6, essay 16.
The least-used material is chosen; drafts are saved on the server, the deadline (150 minutes, the test's time)
is fixed at the start and an exam whose time ran out while the app was closed is finished on the next start.
``finish`` grades every part through the ordinary services (so results also appear in the practice history)
and submits the essay; its points come from the self-assessment (or the AI estimate) whenever that exists.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.en_essay import EnEssayService
from mathos.services.en_reading import EnReadingService
from mathos.services.en_tasks import EnTaskService
from mathos.services.en_use import EnUseService
from mathos.services.profile import ProfileService
from mathos.subjects.english import EnglishLibrary

MINUTES = 150
MAX_TEXT = 10_000
PARTS = [  # (key, exam task number, points, Georgian name)
    ("matching", 2, 8, "კითხვა — აბზაცების შესაბამისობა"),
    ("mc", 3, 8, "კითხვა — არჩევითი პასუხები"),
    ("vocab", 4, 12, "ლექსიკა — სიტყვების ჩასმა"),
    ("cloze", 5, 12, "გრამატიკა — დამხმარე სიტყვები"),
    ("dialogue", 6, 6, "დიალოგის შევსება"),
    ("essay", 7, 16, "თხზულება"),
]
MAX_POINTS = sum(p[2] for p in PARTS)


class EnExamError(MathOSError):
    code = "exam"


class EnExamService:
    def __init__(self, library: EnglishLibrary, db: Database, profile: ProfileService, clock: Clock,
                 tasks: EnTaskService, reading: EnReadingService, use: EnUseService, essay: EnEssayService) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock
        self.tasks = tasks
        self.reading = reading
        self.use = use
        self.essay = essay

    # ------------------------------------------------------------ helpers
    def _row(self, exam_id: Any):
        try:
            eid = int(exam_id)
        except (TypeError, ValueError):
            eid = -1
        row = self.db.query_one("SELECT * FROM en_exams WHERE id = ?", (eid,))
        if row is None:
            raise NotFoundError(str(exam_id), message_ka="გამოცდა ვერ მოიძებნა.")
        return row

    def _remaining_ms(self, row) -> int:
        return max(0, int((datetime.fromisoformat(row["deadline_at"]) - self.clock.now()).total_seconds() * 1000))

    def _pools(self) -> dict[str, list[str]]:
        r, u = self.lib.reading.texts, self.lib.use
        return {"matching": [i for i, t in r.items() if t["task"] == "matching"],
                "mc": [i for i, t in r.items() if t["task"] == "mc"],
                "vocab": list(self.lib.vocab.texts), "cloze": list(u.cloze), "dialogue": list(u.dialogues),
                "prompt": list(self.lib.essay.prompts)}

    def _least_used(self, ids: list[str], rng: random.Random, prompt: bool = False) -> str:
        sql = ("SELECT prompt_id k, COUNT(*) n FROM en_essays GROUP BY prompt_id" if prompt else
               "SELECT set_id k, COUNT(*) n FROM en_tasks GROUP BY set_id")
        used = {r["k"]: int(r["n"]) for r in self.db.query(sql)}
        shuffled = ids[:]
        rng.shuffle(shuffled)
        return sorted(shuffled, key=lambda i: used.get(i, 0))[0]

    def available(self) -> bool:
        return all(self._pools().values())

    # ------------------------------------------------------------ queries
    def overview(self) -> dict[str, Any]:
        rows = self.db.query("SELECT * FROM en_exams ORDER BY id DESC LIMIT 50") if self.profile.exists() else []
        history = [self._summary(r) for r in rows]
        return {"minutes": MINUTES, "max_points": MAX_POINTS, "test_points": self.lib.exam_format.get("total_points"),
                "parts": [{"key": k, "task": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
                "history": history, "available": self.available(),
                "open": next((h for h in history if not h["finished"] and h["remaining_ms"] > 0), None)}

    def _summary(self, row) -> dict[str, Any]:
        finished = bool(row["finished_at"])
        ess = self.essay.points(row["essay_id"]) if row["essay_id"] else None
        auto = row["auto_points"] or 0
        return {"id": row["id"], "started_at": row["started_at"], "finished_at": row["finished_at"], "finished": finished,
                "remaining_ms": 0 if finished else self._remaining_ms(row), "auto": auto if finished else None,
                "essay": ess["points"] if ess else None, "essay_source": ess["source"] if ess else None,
                "essay_id": row["essay_id"], "max_points": MAX_POINTS,
                "total": auto + ess["points"] if (finished and ess) else None}

    def get(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        items = json.loads(row["items_json"])
        out = {"id": row["id"], "started_at": row["started_at"], "deadline_at": row["deadline_at"],
               "remaining_ms": self._remaining_ms(row), "finished": bool(row["finished_at"]),
               "state": json.loads(row["state_json"] or "{}"),
               "parts": [{"key": k, "task": n, "points": p, "name_ka": name} for k, n, p, name in PARTS],
               "matching": self.lib.reading.public(items["matching"]), "mc": self.lib.reading.public(items["mc"]),
               "vocab": self.lib.vocab.text_public(items["vocab"]), "cloze": self.lib.use.public(items["cloze"]),
               "dialogue": self.lib.use.public(items["dialogue"]),
               "prompt": self.lib.essay.prompts.get(items["prompt"]), "essay_rules": {
                   "words_min": self.lib.exam_format.get("essay", {}).get("words_min"),
                   "words_max": self.lib.exam_format.get("essay", {}).get("words_max")}}
        if row["finished_at"]:
            out["result"] = self.result(row["id"])
        return out

    def result(self, exam_id: Any) -> dict[str, Any]:
        row = self._row(exam_id)
        if not row["finished_at"]:
            raise EnExamError("open", message_ka="გამოცდა ჯერ არ დასრულებულა.")
        return {**json.loads(row["result_json"] or "{}"), **self._summary(row)}

    # ------------------------------------------------------------ the session
    def start(self) -> dict[str, Any]:
        self.profile.require()
        if not self.available():
            raise EnExamError("content", message_ka="გამოცდისთვის საკმარისი მასალა არ არის.")
        for r in self.db.query("SELECT * FROM en_exams WHERE finished_at IS NULL ORDER BY id DESC"):
            if self._remaining_ms(r) > 0:
                return self.get(r["id"])
            self.finish(r["id"])
        rng = random.Random(self.clock.now_iso())
        items = {k: self._least_used(ids, rng, prompt=(k == "prompt")) for k, ids in self._pools().items()}
        now = self.clock.now()
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO en_exams (started_at, deadline_at, study_day, items_json) VALUES (?,?,?,?)",
                             (now.isoformat(timespec="seconds"), (now + timedelta(minutes=MINUTES)).isoformat(timespec="seconds"),
                              self.profile.today().isoformat(), json.dumps(items)))
            eid = int(cur.lastrowid)
        self.profile.log("en_exam_start", str(eid), items)
        return self.get(eid)

    @staticmethod
    def _clean_state(state: Any) -> dict[str, Any]:
        if not isinstance(state, dict):
            raise EnExamError("bad state", message_ka="მონაცემები არასწორად არის გადმოცემული.")

        def lst(v: Any, ok) -> list[Any]:
            return [x if ok(x) else None for x in v][:8] if isinstance(v, list) else []

        def dct(v: Any, ok) -> dict[str, Any]:
            return {str(k): x for k, x in v.items() if str(k).isdigit() and ok(x)} if isinstance(v, dict) else {}

        is_idx = lambda x: isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 4   # noqa: E731
        is_str = lambda x: isinstance(x, str) and len(x) <= 40                               # noqa: E731
        text = state.get("essay_text", "")
        try:
            ms = max(0, int(state.get("essay_ms", 0)))
        except (TypeError, ValueError):
            ms = 0
        return {"matching": lst(state.get("matching"), lambda x: isinstance(x, str) and x in "ABCDEF" and len(x) == 1),
                "mc": lst(state.get("mc"), is_idx), "vocab": dct(state.get("vocab"), is_str),
                "cloze": dct(state.get("cloze"), is_idx), "dialogue": dct(state.get("dialogue"), is_str),
                "essay_text": text[:MAX_TEXT] if isinstance(text, str) else "", "essay_ms": ms}

    def save(self, exam_id: Any, state: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise EnExamError("finished", message_ka="გამოცდა უკვე დასრულებულია.")
        clean = self._clean_state(state)
        with self.db.transaction() as tx:
            tx.execute("UPDATE en_exams SET state_json = ? WHERE id = ?", (json.dumps(clean, ensure_ascii=False), row["id"]))
        return {"saved_at": self.clock.now_iso(), "remaining_ms": self._remaining_ms(row)}

    def _grade(self, fn, *args) -> dict[str, Any] | None:
        try:
            return fn(*args)
        except MathOSError:                       # an empty or invalid part simply scores 0
            return None

    def finish(self, exam_id: Any, state: Any = None) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            return self.get(row["id"])
        if state is not None:
            self.save(row["id"], state)
            row = self._row(row["id"])
        st = json.loads(row["state_json"] or "{}")
        items = json.loads(row["items_json"])
        parts: dict[str, Any] = {}

        def part(key: str, res: dict[str, Any] | None, total: int) -> None:
            parts[key] = {"score": res["score"] if res else 0, "total": total, "answered": res is not None,
                          "wrong": [g["n"] for g in (res.get("questions") or res.get("gaps") or []) if not g["correct"]] if res else []}

        for key in ("matching", "mc"):
            answers = st.get(key) or []
            res = self._grade(self.reading.submit, items[key], answers) if any(a is not None for a in answers) else None
            part(key, res, 8)
        vocab = st.get("vocab") or {}
        part("vocab", self._grade(self.tasks.submit, items["vocab"], vocab) if vocab else None, 12)
        for key in ("cloze", "dialogue"):
            ans = st.get(key) or {}
            part(key, self._grade(self.use.submit, items[key], ans) if ans else None, 12 if key == "cloze" else 6)
        essay_id = None
        text = st.get("essay_text", "")
        if text.strip():
            essay_id = self.essay.submit_new(items["prompt"], text, st.get("essay_ms", 0))["id"]
        auto = sum(p["score"] for p in parts.values())
        result = {"over_time": self._remaining_ms(row) == 0, "parts": parts,
                  "essay_missing_ka": None if essay_id else "თხზულება არ დაწერილა."}
        with self.db.transaction() as tx:
            tx.execute("UPDATE en_exams SET finished_at = ?, auto_points = ?, essay_id = ?, result_json = ? WHERE id = ?",
                       (self.clock.now_iso(), auto, essay_id, json.dumps(result, ensure_ascii=False), row["id"]))
        self.profile.register_study_day()
        self.profile.log("en_exam_finish", str(row["id"]), {"auto": auto})
        return self.get(row["id"])

    def abandon(self, exam_id: Any) -> dict[str, Any]:
        self.profile.require()
        row = self._row(exam_id)
        if row["finished_at"]:
            raise EnExamError("finished", message_ka="დასრულებული გამოცდა არ წაიშლება.")
        with self.db.transaction() as tx:
            tx.execute("DELETE FROM en_exams WHERE id = ?", (row["id"],))
        return {"deleted": row["id"]}
