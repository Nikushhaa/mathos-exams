"""Phase 10: national-exam simulation.

An exam is built from a blueprint (``content/exam_blueprints.json``): sections of
multiple-choice, short-answer and hard problems with points and a time limit.
During the exam nothing about correctness is revealed; answers can be changed,
questions flagged, and the time spent on each question is measured on the
server. At the end (or when time runs out) everything is graded at once and a
report is stored in ``exam_results``: score per section, per section of the
curriculum and per topic, time analysis, and every problem with its full
solution and — for wrong answers — the recognised misconception.

Multiple-choice options are built from the problem's own misconception values
(so a wrong option is a *typical* mistake, and choosing it can be explained),
completed with generic distractors; exactly one option equals the answer.
"""

from __future__ import annotations

import dataclasses
import json
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import sympy as sp

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.data.repositories import AttemptRepo, MistakeRepo, SessionRepo
from mathos.generators import Generator, Problem, all_generators
from mathos.generators.base import ltx
from mathos.generators.explain import Diagnosis, candidates, diagnose, writeup
from mathos.mathcore.answers import AnswerSpec, check_answer
from mathos.services.achievements import AchievementService
from mathos.services.profile import ProfileService
from mathos.services.progression import xp_for_attempt

LABELS = ["ა", "ბ", "გ", "დ"]
IDS = ["a", "b", "c", "d"]
KEEP_EXAMS = 4

BANDS = [(0.9, "შესანიშნავი"), (0.75, "ძალიან კარგი"), (0.6, "კარგი"), (0.4, "დამაკმაყოფილებელი"), (0.0, "საჭიროებს მომზადებას")]


class ExamError(MathOSError):
    code = "exam"


def band(ratio: float) -> str:
    return next(name for floor, name in BANDS if ratio >= floor)


def load_blueprints(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = [b["id"] for b in data["blueprints"]]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate blueprint id")
    for b in data["blueprints"]:
        for s in b["sections"]:
            if s["format"] not in ("choice", "open") or s["count"] < 1 or s["points"] <= 0:
                raise ValueError(f"bad section in {b['id']}")
            lo, hi = s["difficulty"]
            if not 1 <= lo <= hi <= 6:
                raise ValueError(f"bad difficulty in {b['id']}")
    return data


# ------------------------------------------------------------------ multiple choice
def _num(v: Any) -> sp.Expr | None:
    try:
        e = sp.nsimplify(sp.sympify(v))
    except (sp.SympifyError, TypeError, ValueError):
        return None
    return e if e.is_number and e.is_real else None


def _close(a: sp.Expr, b: sp.Expr) -> bool:
    return abs(float(sp.N(a - b, 30))) < 1e-9 * max(1.0, abs(float(sp.N(b, 30))))


def choice_latex(value: sp.Expr, fmt: str) -> str:
    text = ltx(value)
    return text + (r"^\circ" if fmt == "degrees" else "")


def make_choice(problem: Problem, rng: random.Random) -> tuple[Problem, dict[str, str]] | None:
    """Turn a numeric problem into a 4-option one. Returns (problem, {option_id: misconception_id})
    or None if three good distractors cannot be found."""
    if problem.answer.kind != "number":
        return None
    ans = _num(problem.answer.value)
    if ans is None:
        return None
    options: list[tuple[sp.Expr, Diagnosis | None]] = []

    def push(value: Any, diag: Diagnosis | None = None) -> None:
        v = _num(value)
        if v is None or _close(v, ans) or any(_close(v, o) for o, _ in options):
            return
        if ans > 0 and v <= 0 and problem.answer_format in ("degrees", "pi", "root"):
            return                                  # a negative length/angle would be an obviously silly option
        options.append((v, diag))

    for value, diag in candidates(problem):         # typical mistakes first — they make the best distractors
        push(value, diag)
    generic = [-ans, 2 * ans, ans / 2, ans + 1, ans - 1, ans + 2, ans * 3 / 2, ans + 10, ans - 2]
    if problem.answer_format == "degrees":
        generic = [180 - ans, 90 - ans, ans / 2, 2 * ans, ans + 10, ans - 10, *generic]
    if ans.has(sp.pi):
        generic = [ans / sp.pi, 2 * ans, ans / 2, *generic]
    for g in generic:
        if len(options) >= 3:
            break
        push(g)
    if len(options) < 3:
        return None
    options = options[:3]
    slots = [(ans, None), *options]
    rng.shuffle(slots)
    choices, why = [], {}
    correct_id = ""
    for i, (value, diag) in enumerate(slots):
        cid = IDS[i]
        choices.append({"id": cid, "label": LABELS[i], "latex": choice_latex(value, problem.answer_format)})
        if value is ans:
            correct_id = cid
        elif diag is not None:
            why[cid] = diag.id
    new = dataclasses.replace(problem, answer=AnswerSpec("choice", correct_id), choices=choices,
                              answer_format="choice",
                              answer_latex=rf"\text{{{LABELS[IDS.index(correct_id)]})}}\ " + problem.answer_latex)
    return new, why


# ------------------------------------------------------------------ live exam
@dataclass
class Question:
    qid: int
    section: str
    fmt: str
    points: float
    problem: Problem
    original: Problem               # numeric form (for diagnosis of open answers / report)
    choice_why: dict[str, str] = field(default_factory=dict)
    answer: str | None = None
    flagged: bool = False
    time_ms: int = 0


@dataclass
class LiveExam:
    id: int
    blueprint: dict[str, Any]
    category_id: str | None
    questions: list[Question]
    started_at: datetime
    deadline: datetime
    session_id: int
    current: int = 0
    current_since: datetime | None = None
    finished: bool = False
    result_id: int | None = None


class ExamService:
    def __init__(self, content: ContentLibrary, db: Database, sessions: SessionRepo, attempts: AttemptRepo,
                 mistakes: MistakeRepo, profile: ProfileService, achievements: AchievementService, clock: Clock,
                 blueprints_path: Path) -> None:
        self.content = content
        self.db = db
        self.sessions = sessions
        self.attempts = attempts
        self.mistakes = mistakes
        self.profile = profile
        self.achievements = achievements
        self.clock = clock
        data = load_blueprints(blueprints_path)
        self.note_ka = data.get("note_ka", "")
        self.blueprints = {b["id"]: b for b in data["blueprints"]}
        self._live: dict[int, LiveExam] = {}
        self._next_id = 1

    # ------------------------------------------------------------ catalogue
    def overview(self) -> dict[str, Any]:
        self.profile.require()
        active = next((e for e in self._live.values() if not e.finished and self._time_left(e) > 0), None)
        return {
            "note_ka": self.note_ka,
            "blueprints": [{"id": b["id"], "name_ka": b["name_ka"], "description_ka": b["description_ka"],
                            "minutes": b["minutes"], "scope": b["scope"],
                            "questions": sum(s["count"] for s in b["sections"]),
                            "max_score": sum(s["count"] * s["points"] for s in b["sections"]),
                            "sections": [{"name_ka": s["name_ka"], "count": s["count"], "points": s["points"]}
                                         for s in b["sections"]]} for b in self.blueprints.values()],
            "categories": [{"id": c.id, "name_ka": c.name_ka} for c in self.content.categories.values()],
            "active": {"exam_id": active.id, "name_ka": active.blueprint["name_ka"],
                       "time_left_s": self._time_left(active)} if active else None,
            "history": self.history(),
        }

    def history(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT id, blueprint_id, started_at, finished_at, score, max_score, detail_json FROM exam_results "
                             "ORDER BY id DESC LIMIT ?", (limit,))
        out = []
        for r in rows:
            d = json.loads(r["detail_json"])
            out.append({"id": r["id"], "blueprint_id": r["blueprint_id"], "name_ka": d.get("name_ka", r["blueprint_id"]),
                        "category_name_ka": d.get("category_name_ka"), "finished_at": r["finished_at"],
                        "score": r["score"], "max_score": r["max_score"],
                        "percent": round(r["score"] / r["max_score"], 4) if r["max_score"] else 0,
                        "duration_s": d.get("duration_s"), "band_ka": d.get("band_ka")})
        return out

    # ------------------------------------------------------------ build
    def start(self, blueprint_id: str, category_id: str | None = None, seed: int | None = None) -> dict[str, Any]:
        self.profile.require()
        bp = self.blueprints.get(blueprint_id)
        if bp is None:
            raise NotFoundError(str(blueprint_id), message_ka="გამოცდის ფორმატი ვერ მოიძებნა.")
        if bp["scope"] == "category":
            if category_id not in self.content.categories:
                raise ExamError("category", message_ka="აირჩიე განყოფილება.")
        else:
            category_id = None
        rng = random.Random(seed)
        questions = self._build(bp, category_id, rng)
        now = self.clock.now()
        sid = self.sessions.open("exam", self.profile.today().isoformat(), self.clock.now_iso(),
                                 {"blueprint": bp["id"], "category_id": category_id})
        exam = LiveExam(self._next_id, bp, category_id, questions, now, now + timedelta(minutes=bp["minutes"]), sid,
                        current_since=now)
        self._next_id += 1
        self._live[exam.id] = exam
        while len(self._live) > KEEP_EXAMS:
            self._live.pop(min(self._live))
        self.profile.log("exam_start", bp["id"])
        return self.state(exam.id)

    def _topic_plan(self, category_id: str | None) -> list[tuple[str, list[Generator]]]:
        """Topics with generators, each repeated by its exam weight (so frequent exam topics come up more)."""
        by: dict[str, list[Generator]] = {}
        for g in all_generators().values():
            t = self.content.topics.get(g.topic_id)
            if t is None or (category_id and t.category_id != category_id):
                continue
            by.setdefault(g.topic_id, []).append(g)
        weighted = []
        for tid, gens in sorted(by.items()):
            weighted += [(tid, sorted(gens, key=lambda g: g.id))] * max(1, self.content.topics[tid].exam_weight)
        return weighted

    def _build(self, bp: dict[str, Any], category_id: str | None, rng: random.Random) -> list[Question]:
        plan = self._topic_plan(category_id)
        if not plan:
            raise ExamError("empty", message_ka="ამ განყოფილებისთვის ამოცანები არ არის.")
        used_gen: dict[str, int] = {}
        questions: list[Question] = []
        qid = 0
        for sec in bp["sections"]:
            lo, hi = sec["difficulty"]
            made = 0
            tries = 0
            while made < sec["count"]:
                tries += 1
                if tries > sec["count"] * 40:
                    raise ExamError("build", message_ka="გამოცდის აწყობა ვერ მოხერხდა — სცადე თავიდან.")
                tid, gens = plan[rng.randrange(len(plan))]
                # prefer generators not used yet in this exam
                gens_sorted = sorted(gens, key=lambda g: (used_gen.get(g.id, 0), rng.random()))
                gen = gens_sorted[0]
                if used_gen.get(gen.id, 0) >= 2 and tries < sec["count"] * 20:
                    continue
                difficulty = rng.randint(lo, hi)
                problem = gen.generate(rng.randrange(1, 2**31), difficulty)
                why: dict[str, str] = {}
                shown = problem
                if sec["format"] == "choice":
                    made_choice = make_choice(problem, rng)
                    if made_choice is None:
                        continue
                    shown, why = made_choice
                used_gen[gen.id] = used_gen.get(gen.id, 0) + 1
                questions.append(Question(qid, sec["id"], sec["format"], sec["points"], shown, problem, why))
                qid += 1
                made += 1
        return questions

    # ------------------------------------------------------------ state
    def _get(self, exam_id: Any) -> LiveExam:
        try:
            eid = int(exam_id)
        except (TypeError, ValueError):
            eid = -1
        exam = self._live.get(eid)
        if exam is None:
            raise NotFoundError(str(exam_id), message_ka="გამოცდა ვერ მოიძებნა (შესაძლოა პროგრამა გადაიტვირთა).")
        return exam

    def _time_left(self, exam: LiveExam) -> int:
        return max(0, int((exam.deadline - self.clock.now()).total_seconds()))

    def _auto_finish(self, exam: LiveExam) -> None:
        if not exam.finished and self._time_left(exam) <= 0:
            self._grade(exam, reason="time")

    def state(self, exam_id: Any) -> dict[str, Any]:
        exam = self._get(exam_id)
        self._auto_finish(exam)
        if exam.finished:
            return {"exam_id": exam.id, "finished": True, "result_id": exam.result_id}
        sections = {s["id"]: s for s in exam.blueprint["sections"]}
        return {
            "exam_id": exam.id, "finished": False, "name_ka": exam.blueprint["name_ka"],
            "category_name_ka": self.content.categories[exam.category_id].name_ka if exam.category_id else None,
            "time_left_s": self._time_left(exam), "minutes": exam.blueprint["minutes"], "current": exam.current,
            "max_score": sum(q.points for q in exam.questions),
            "sections": [{"id": s["id"], "name_ka": s["name_ka"], "points": s["points"], "format": s["format"]}
                         for s in exam.blueprint["sections"]],
            "questions": [{
                "qid": q.qid, "number": q.qid + 1, "section": q.section, "section_name_ka": sections[q.section]["name_ka"],
                "format": q.fmt, "points": q.points, "prompt_ka": q.problem.prompt_ka, "prompt_latex": q.problem.prompt_latex,
                "choices": q.problem.choices, "answer_kind": q.problem.answer.kind,
                "answer_format_ka": q.problem.public()["answer_format_ka"],
                "answer": q.answer, "flagged": q.flagged,
            } for q in exam.questions],
        }

    def _q(self, exam: LiveExam, qid: Any) -> Question:
        try:
            i = int(qid)
        except (TypeError, ValueError):
            i = -1
        if not 0 <= i < len(exam.questions):
            raise ExamError("qid", message_ka="ასეთი კითხვა არ არის.")
        return exam.questions[i]

    def _open(self, exam_id: Any) -> LiveExam:
        exam = self._get(exam_id)
        self._auto_finish(exam)
        if exam.finished:
            raise ExamError("finished", message_ka="გამოცდა დასრულებულია.")
        return exam

    def _account_time(self, exam: LiveExam) -> None:
        now = self.clock.now()
        if exam.current_since is not None:
            exam.questions[exam.current].time_ms += int((now - exam.current_since).total_seconds() * 1000)
        exam.current_since = now

    def visit(self, exam_id: Any, qid: Any) -> dict[str, Any]:
        exam = self._open(exam_id)
        q = self._q(exam, qid)
        self._account_time(exam)
        exam.current = q.qid
        return {"current": q.qid, "time_left_s": self._time_left(exam)}

    def answer(self, exam_id: Any, qid: Any, text: Any) -> dict[str, Any]:
        exam = self._open(exam_id)
        q = self._q(exam, qid)
        value = str(text or "").strip()[:300]
        if not value:
            q.answer = None
            return {"saved": True, "answer": None}
        result = check_answer(q.problem.answer, value)
        if not result.understood:
            return {"saved": False, "message_ka": result.message_ka or "პასუხი ვერ წავიკითხე.",
                    "format_ka": q.problem.public()["answer_format_ka"]}
        q.answer = value
        return {"saved": True, "answer": value}

    def flag(self, exam_id: Any, qid: Any, flagged: bool) -> dict[str, Any]:
        exam = self._open(exam_id)
        q = self._q(exam, qid)
        q.flagged = bool(flagged)
        return {"flagged": q.flagged}

    def submit(self, exam_id: Any) -> dict[str, Any]:
        exam = self._get(exam_id)
        if not exam.finished:
            self._grade(exam, reason="submitted")
        return {"result_id": exam.result_id}

    # ------------------------------------------------------------ grading
    def _grade(self, exam: LiveExam, reason: str) -> None:
        if exam.current_since is not None and reason != "time":
            self._account_time(exam)
        elif exam.current_since is not None:          # time ran out: count only up to the deadline
            exam.questions[exam.current].time_ms += max(0, int((exam.deadline - exam.current_since).total_seconds() * 1000))
        exam.finished = True
        finished_at = min(self.clock.now(), exam.deadline)
        streak = self.profile.effective_streak() if self.profile.exists() else 0
        rows = []
        score = 0.0
        xp_total = 0
        for q in exam.questions:
            p = q.problem
            correct = bool(q.answer) and check_answer(p.answer, q.answer).correct
            gained = q.points if correct else 0
            score += gained
            diag = None
            if q.answer and not correct:
                if q.fmt == "choice":
                    mid = q.choice_why.get(q.answer.lower() if q.answer.lower() in IDS else
                                           IDS[LABELS.index(q.answer)] if q.answer in LABELS else "")
                    if mid:
                        diag = next((d for v, d in candidates(q.original) if d.id == mid), None)
                else:
                    diag = diagnose(q.original, q.answer)
            xp = xp_for_attempt(p.difficulty, 1.0, streak) if correct else 0
            if q.answer:   # unanswered questions cost points but are not counted as practice attempts
                aid = self.attempts.add(session_id=exam.session_id, answered_at=self.clock.now_iso(),
                                        study_day=self.profile.today().isoformat(), generator_id=p.generator_id,
                                        seed=p.seed, topic_id=p.topic_id, skills=json.dumps(p.skills),
                                        difficulty=p.difficulty, user_answer=q.answer, is_correct=int(correct),
                                        hints_used=0, solution_viewed=0, time_ms=q.time_ms, xp_awarded=xp)
                xp_total += xp
                if not correct:
                    self.mistakes.add(attempt_id=aid, generator_id=p.generator_id, seed=p.seed, topic_id=p.topic_id,
                                      problem_snapshot=json.dumps(q.original.snapshot(), ensure_ascii=False),
                                      user_answer=self._shown_answer(q), correct_answer=q.original.answer_latex,
                                      why_wrong=diag.id if diag else "exam_wrong", created_at=self.clock.now_iso())
            topic = self.content.topics.get(p.topic_id)
            rows.append({
                "qid": q.qid, "number": q.qid + 1, "section": q.section, "format": q.fmt, "points": q.points,
                "gained": gained, "correct": correct, "answered": bool(q.answer), "flagged": q.flagged,
                "time_s": round(q.time_ms / 1000, 1), "difficulty": p.difficulty,
                "topic_id": p.topic_id, "topic_name_ka": topic.name_ka if topic else p.topic_id,
                "category_id": topic.category_id if topic else None,
                "prompt_ka": p.prompt_ka, "prompt_latex": p.prompt_latex, "choices": p.choices,
                "user_answer": self._shown_answer(q), "answer_latex": p.answer_latex,
                "steps": [s.to_dict() for s in q.original.steps], "writeup": writeup(q.original),
                "diagnosis": diag.to_dict() if diag else None,
                "formula_cards": [{"id": f, "name_ka": self.content.formulas[f].name_ka}
                                  for f in q.original.formula_refs if f in self.content.formulas],
            })
        if xp_total:
            self.profile.add_xp(xp_total)
        if any(r["answered"] for r in rows):
            self.profile.register_study_day()
        max_score = sum(q.points for q in exam.questions)
        report = self._report(exam, rows, score, max_score, reason, finished_at, xp_total)
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT INTO exam_results (session_id, blueprint_id, started_at, finished_at, score, max_score, "
                             "detail_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (exam.session_id, exam.blueprint["id"], exam.started_at.isoformat(timespec="seconds"),
                              finished_at.isoformat(timespec="seconds"), score, max_score,
                              json.dumps(report, ensure_ascii=False)))
            exam.result_id = int(cur.lastrowid)
            tx.execute("UPDATE study_sessions SET ended_at = ? WHERE id = ?", (self.clock.now_iso(), exam.session_id))
        self.profile.log("exam_done", str(exam.result_id), {"score": score, "max": max_score})
        report["new_achievements"] = self.achievements.evaluate()
        if report["new_achievements"]:
            with self.db.transaction() as tx:
                tx.execute("UPDATE exam_results SET detail_json = ? WHERE id = ?",
                           (json.dumps(report, ensure_ascii=False), exam.result_id))

    @staticmethod
    def _shown_answer(q: Question) -> str | None:
        if not q.answer:
            return None
        if q.fmt == "choice":
            a = q.answer.strip().lower()
            idx = IDS.index(a) if a in IDS else LABELS.index(q.answer.strip()) if q.answer.strip() in LABELS else None
            if idx is not None:
                opt = q.problem.choices[idx]
                return f"{opt['label']}) {opt['latex']}"
        return q.answer

    def _report(self, exam: LiveExam, rows: list[dict[str, Any]], score: float, max_score: float, reason: str,
                finished_at: datetime, xp: int) -> dict[str, Any]:
        ratio = score / max_score if max_score else 0
        sections = []
        for s in exam.blueprint["sections"]:
            rs = [r for r in rows if r["section"] == s["id"]]
            got = sum(r["gained"] for r in rs)
            mx = sum(r["points"] for r in rs)
            sections.append({"id": s["id"], "name_ka": s["name_ka"], "score": got, "max_score": mx,
                             "correct": sum(r["correct"] for r in rs), "count": len(rs),
                             "time_s": round(sum(r["time_s"] for r in rs), 1)})
        cats: dict[str, dict[str, Any]] = {}
        topics: dict[str, dict[str, Any]] = {}
        for r in rows:
            cid = r["category_id"] or "?"
            c = cats.setdefault(cid, {"id": cid, "name_ka": self.content.categories[cid].name_ka if cid in self.content.categories else cid,
                                      "score": 0, "max_score": 0, "count": 0, "correct": 0})
            t = topics.setdefault(r["topic_id"], {"topic_id": r["topic_id"], "name_ka": r["topic_name_ka"], "count": 0, "correct": 0})
            c["score"] += r["gained"]
            c["max_score"] += r["points"]
            c["count"] += 1
            c["correct"] += int(r["correct"])
            t["count"] += 1
            t["correct"] += int(r["correct"])
        used_s = sum(r["time_s"] for r in rows)
        slow = sorted(rows, key=lambda r: -r["time_s"])[:3]
        weak = sorted((t for t in topics.values() if t["correct"] / t["count"] < 0.5),
                      key=lambda t: (t["correct"] / t["count"], -t["count"]))
        unanswered = [r["number"] for r in rows if not r["answered"]]
        duration = int((finished_at - exam.started_at).total_seconds())
        advice = []
        if reason == "time" and unanswered:
            advice.append(f"დრო ამოიწურა და {len(unanswered)} კითხვა უპასუხოდ დარჩა. ივარჯიშე დროით: ჯერ ყველა მარტივი, "
                          "მერე რთული; ერთ ამოცანაზე დიდხანს ნუ გაჩერდები — მონიშნე და დაბრუნდი.")
        elif unanswered:
            advice.append(f"{len(unanswered)} კითხვა უპასუხოდ დატოვე. არჩევით კითხვებში პასუხი მაინც მონიშნე — "
                          "ცარიელი ყოველთვის 0 ქულაა.")
        if weak:
            advice.append("ყველაზე მეტად გაიმეორე: " + ", ".join(t["name_ka"] for t in weak[:3]) + ".")
        sec_c = next((s for s in sections if s["id"] == "C"), None)
        if sec_c and sec_c["count"] and sec_c["correct"] == 0:
            advice.append("რთულ ამოცანებში ქულა ვერ აიღე — ივარჯიშე მე-5 და მე-6 სირთულეზე ვარჯიშის რეჟიმში.")
        if ratio >= 0.75:
            advice.append("ძალიან კარგი შედეგია. შემდეგ ჯერზე სცადე უფრო სწრაფად — დარჩენილი დრო შემოწმებას მოახმარე.")
        return {
            "name_ka": exam.blueprint["name_ka"], "blueprint_id": exam.blueprint["id"],
            "category_name_ka": self.content.categories[exam.category_id].name_ka if exam.category_id else None,
            "reason": reason, "score": score, "max_score": max_score, "percent": round(ratio, 4), "band_ka": band(ratio),
            "correct": sum(r["correct"] for r in rows), "count": len(rows), "answered": sum(r["answered"] for r in rows),
            "unanswered": unanswered, "duration_s": duration, "minutes": exam.blueprint["minutes"],
            "time_used_s": round(used_s, 1), "avg_time_s": round(used_s / len(rows), 1) if rows else 0,
            "slowest": [{"number": r["number"], "time_s": r["time_s"], "topic_name_ka": r["topic_name_ka"],
                         "correct": r["correct"]} for r in slow],
            "sections": sections, "categories": sorted(cats.values(), key=lambda c: c["score"] / c["max_score"] if c["max_score"] else 0),
            "topics": sorted(topics.values(), key=lambda t: t["correct"] / t["count"]), "weak_topics": weak[:5],
            "advice_ka": advice, "xp": xp, "questions": rows, "note_ka": self.note_ka,
        }

    def report(self, result_id: Any) -> dict[str, Any]:
        try:
            rid = int(result_id)
        except (TypeError, ValueError):
            rid = -1
        row = self.db.query_one("SELECT * FROM exam_results WHERE id = ?", (rid,))
        if row is None:
            raise NotFoundError(str(result_id), message_ka="გამოცდის შედეგი ვერ მოიძებნა.")
        d = json.loads(row["detail_json"])
        d["id"] = row["id"]
        d["finished_at"] = row["finished_at"]
        prev = self.db.query("SELECT score, max_score FROM exam_results WHERE blueprint_id = ? AND id < ? ORDER BY id DESC LIMIT 1",
                             (row["blueprint_id"], rid))
        d["previous_percent"] = round(prev[0]["score"] / prev[0]["max_score"], 4) if prev and prev[0]["max_score"] else None
        return d

    def best_percent(self) -> float:
        v = self.db.scalar("SELECT MAX(score * 1.0 / max_score) FROM exam_results WHERE max_score > 0 "
                           "AND blueprint_id IN ('full', 'short')")
        return float(v or 0)

    def completed(self) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM exam_results"))
