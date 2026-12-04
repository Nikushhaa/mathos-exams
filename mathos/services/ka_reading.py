"""Georgian stage 6: reading-comprehension practice.

A set is one passage and its questions (as on the exam: read a text, answer ten four-option questions).
The options of each question are shuffled for every opening of the set (``attempt`` seed), the student
submits the chosen option texts all at once, and the result — score, right answers, explanations and the
evidence from the passage — is returned and stored in ``ka_reading``.

XP: 3 per point of improvement on the best score of that set (re-submitting the same answers gives
nothing new). Every submission counts as study for the streak.
"""

from __future__ import annotations

import json
import random
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.profile import ProfileService
from mathos.subjects.georgian import GeorgianLibrary
from mathos.subjects.georgian_reading import ReadingSet

XP_PER_POINT = 3


class KaReadingError(MathOSError):
    code = "reading"


class KaReadingService:
    def __init__(self, library: GeorgianLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock

    def _set(self, set_id: Any) -> ReadingSet:
        s = self.lib.reading.sets.get(str(set_id))
        if s is None:
            raise NotFoundError(str(set_id), message_ka="ტექსტი ვერ მოიძებნა.")
        return s

    def _best(self) -> dict[str, dict[str, Any]]:
        rows = self.db.query("SELECT set_id, COUNT(*) n, MAX(score) best FROM ka_reading GROUP BY set_id")
        return {r["set_id"]: {"attempts": int(r["n"]), "best": int(r["best"])} for r in rows}

    def _ordered(self) -> list[ReadingSet]:
        return sorted(self.lib.reading.sets.values(), key=lambda s: (s.level, s.title_ka))

    # ------------------------------------------------------------ queries
    def list(self) -> dict[str, Any]:
        best = self._best()
        sets = []
        for s in self._ordered():
            b = best.get(s.id)
            work = self.lib.works.get(s.work_id, {})
            author = self.lib.authors.get(work.get("author_id", ""), {})
            sets.append({"id": s.id, "title_ka": s.title_ka, "level": s.level, "questions": len(s.questions),
                         "words": len(s.passage_ka.split()), "work_title_ka": work.get("title_ka"),
                         "author_ka": author.get("name_ka"), "attempts": b["attempts"] if b else 0,
                         "best": b["best"] if b else None})
        return {"sets": sets, "done": sum(1 for x in sets if x["best"] == x["questions"]),
                "exam": next((p for p in self.lib.exam_format.get("parts", []) if p["id"] == "reading"), None)}

    def get(self, set_id: Any) -> dict[str, Any]:
        s = self._set(set_id)
        b = self._best().get(s.id)
        attempt = b["attempts"] if b else 0
        rng = random.Random(f"{s.id}:{attempt}")
        questions = []
        for q in s.questions:
            options = [q.answer_ka, *q.wrong_ka]
            rng.shuffle(options)
            questions.append({"n": q.n, "q_ka": q.q_ka, "options": options})
        ids = [x.id for x in self._ordered()]
        i = ids.index(s.id)
        work = self.lib.works.get(s.work_id, {})
        return {"id": s.id, "title_ka": s.title_ka, "intro_ka": s.intro_ka, "level": s.level,
                "passage_ka": s.passage_ka, "source_ka": s.source_ka, "work_id": s.work_id,
                "work_title_ka": work.get("title_ka"), "questions": questions,
                "attempts": attempt, "best": b["best"] if b else None,
                "prev": ids[i - 1] if i > 0 else None, "next": ids[i + 1] if i + 1 < len(ids) else None}

    # ------------------------------------------------------------ submitting
    def submit(self, set_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        s = self._set(set_id)
        if not isinstance(answers, list) or len(answers) != len(s.questions):
            raise KaReadingError("bad answers", message_ka="პასუხები არასწორად არის გადმოცემული.")
        if not any(isinstance(a, str) and a for a in answers):
            raise KaReadingError("no answers", message_ka="ჯერ უპასუხე კითხვებს.")
        try:
            time_ms = max(0, min(int(time_ms), 24 * 3600 * 1000))
        except (TypeError, ValueError):
            time_ms = 0
        results = []
        for q, a in zip(s.questions, answers):
            chosen = a if isinstance(a, str) and a in (q.answer_ka, *q.wrong_ka) else None
            results.append({"n": q.n, "q_ka": q.q_ka, "chosen_ka": chosen, "answer_ka": q.answer_ka,
                            "correct": chosen == q.answer_ka, "explain_ka": q.explain_ka,
                            "evidence_ka": q.evidence_ka})
        score = sum(1 for r in results if r["correct"])
        prev = self._best().get(s.id)
        gain = score - (prev["best"] if prev else 0)
        xp = XP_PER_POINT * gain if gain > 0 else 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO ka_reading (set_id, submitted_at, study_day, score, total, answers_json, time_ms, "
                       "xp_awarded) VALUES (?,?,?,?,?,?,?,?)",
                       (s.id, self.clock.now_iso(), self.profile.today().isoformat(), score, len(results),
                        json.dumps([r["chosen_ka"] for r in results], ensure_ascii=False), time_ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("ka_reading", s.id, {"score": score, "total": len(results), "xp": xp})
        total = len(results)
        unanswered = sum(1 for r in results if r["chosen_ka"] is None)
        msg = ("შესანიშნავია — ყველა პასუხი სწორია!" if score == total else
               f"სწორია {score} პასუხი {total}-დან." + (f" {unanswered} კითხვა უპასუხოდ დატოვე." if unanswered else "")
               + " გადახედე ახსნებს: სწორი პასუხი ყოველთვის ტექსტიდან უნდა გამომდინარეობდეს.")
        return {"id": s.id, "score": score, "total": total, "results": results, "xp": xp, "level": level,
                "best_before": prev["best"] if prev else None, "message_ka": msg,
                "work_route": f"/ka/work/{s.work_id}", "read_route": f"/ka/read/{s.work_id}"}

    def stats(self) -> dict[str, Any]:
        best = self._best()
        sets = self.lib.reading.sets
        return {"sets": len(sets), "tried": len(best),
                "done": sum(1 for sid, b in best.items() if sid in sets and b["best"] == len(sets[sid].questions))}
