"""Practice sessions (ARCHITECTURE.md §7, Phase 5).

A session is a planned list of ``(generator, difficulty, seed)`` slots. Problems
are generated lazily when the student reaches them, held in memory, and every
*answered* problem is written to ``attempts`` — the source of truth for mastery,
statistics, XP and streaks.

Rules that keep the numbers honest:

* only the **first understood answer** counts; an input we could not read is
  not a wrong answer (the student is asked to rewrite it);
* opening the full solution before answering records the problem as not solved
  (``solution_viewed = 1``) — it still counts as practice for the streak;
* each hint lowers the score (1.0 → 0.8 → 0.6 → 0.4), and therefore the XP.
"""

from __future__ import annotations

import json
import logging
import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.data.repositories import AttemptRepo, MistakeRepo, SessionRepo
from mathos.generators import DIFFICULTY_NAMES_KA, Generator, Problem, all_generators, by_topic, get
from mathos.generators.explain import diagnose, writeup
from mathos.mathcore.answers import check_answer, preview_latex
from mathos.services.achievements import AchievementService
from mathos.services.mastery import AttemptFact, attempt_score
from mathos.services.profile import ProfileService
from mathos.services.progression import xp_for_attempt
from mathos.services.stats import StatsService

log = logging.getLogger(__name__)

MIN_COUNT, MAX_COUNT = 1, 40
MAX_TIME_LIMIT_MIN = 180
KEEP_SESSIONS = 8
SLOW_FACTOR_MS = 4 * 60 * 1000   # beyond 4 min a single problem counts as "slow"

WRONG_INTRO_KA = "არასწორია. მოდი, ერთად გავარჩიოთ."
RIGHT_MESSAGES_KA = ["სწორია! ყოჩაღ.", "სწორია! კარგი მუშაობაა.", "სწორია — ასე გააგრძელე!", "ზუსტად ასეა. სწორია!"]
HINT_RIGHT_KA = "სწორია! (მინიშნებით — შემდეგ ჯერზე სცადე მის გარეშე.)"


class PracticeError(MathOSError):
    code = "practice"


@dataclass
class Slot:
    generator_id: str
    difficulty: int
    seed: int
    problem: Problem | None = None
    shown_at: datetime | None = None
    hints_used: int = 0
    solution_viewed: bool = False
    answered: bool = False
    is_correct: bool | None = None
    user_answer: str | None = None
    xp: int = 0
    time_ms: int = 0
    attempt_id: int | None = None
    level_info: dict[str, Any] | None = None          # XP/level after this answer (for the UI)
    unlocked: list[dict[str, Any]] = field(default_factory=list)   # achievements unlocked by it
    diagnosis: dict[str, str] | None = None                         # recognised misconception (wrong answers)
    mistake_id: int | None = None                                   # set when re-solving a notebook mistake
    daily: tuple[str, int] | None = None                            # (mission day, item index) for daily-mission slots
    extra: dict[str, Any] = field(default_factory=dict)             # e.g. {"mission_completed": {...}}


@dataclass
class PracticeSession:
    id: int
    config: dict[str, Any]
    slots: list[Slot]
    started_at: datetime
    adaptive: bool
    time_limit_s: int = 0
    current: int = 0
    finished: bool = False
    ended_at: datetime | None = None
    level: int = 1                      # current difficulty for adaptive sessions
    new_achievements: list[dict[str, Any]] = field(default_factory=list)


class ExerciseService:
    def __init__(self, content: ContentLibrary, db: Database, sessions: SessionRepo, attempts: AttemptRepo,
                 mistakes: MistakeRepo, profile: ProfileService, stats: StatsService,
                 achievements: AchievementService, clock: Clock) -> None:
        self.content = content
        self.db = db
        self.sessions = sessions
        self.attempts = attempts
        self.mistakes = mistakes
        self.profile = profile
        self.stats = stats
        self.achievements = achievements
        self.clock = clock
        self._live: dict[int, PracticeSession] = {}
        self.on_answer: list = []          # callbacks(session, slot) — e.g. the daily mission tracker

    # ============================================================ options
    def options(self) -> dict[str, Any]:
        """What can be practised: categories → topics that have generators."""
        gens = by_topic()
        mastery = {r["topic_id"]: r for r in self.stats.topic_table()} if self.profile.exists() else {}
        cats = []
        for cat in self.content.categories.values():
            topics = []
            for t in self.content.topics_of(cat.id):
                if t.id not in gens:
                    continue
                row = mastery.get(t.id, {})
                topics.append({"id": t.id, "name_ka": t.name_ka, "generators": len(gens[t.id]),
                               "mastery": row.get("mastery", 0.0), "attempts": row.get("attempts", 0)})
            if topics:
                cats.append({"id": cat.id, "name_ka": cat.name_ka, "icon": cat.icon, "topics": topics})
        return {"categories": cats,
                "difficulties": [{"level": k, "name_ka": v} for k, v in DIFFICULTY_NAMES_KA.items()],
                "generator_count": len(all_generators())}

    # ============================================================ start
    def start(self, config: dict[str, Any]) -> dict[str, Any]:
        self.profile.require()
        cfg = self._normalize_config(config)
        rng = random.Random()
        if cfg["scope"] == "mistakes":
            slots = self._mistake_slots(cfg, rng)
            cfg["count"] = len(slots)
            adaptive, start_level = False, slots[0].difficulty
        else:
            pool = self._pool(cfg)
            seeds = [rng.randrange(1, 2**31) for _ in range(cfg["count"])]
            order = self._spread(pool, cfg["count"], rng)
            adaptive = cfg["difficulty"] == "auto"
            start_level = self._start_level(cfg) if adaptive else int(cfg["difficulty"])
            slots = [Slot(g.id, start_level, s) for g, s in zip(order, seeds)]
        return self.open_session(cfg, slots, adaptive=adaptive, start_level=start_level)

    def open_session(self, cfg: dict[str, Any], slots: list[Slot], *, adaptive: bool = False,
                     start_level: int = 1) -> dict[str, Any]:
        """Open a session over prepared slots (used by practice, mistakes and the daily mission)."""
        if not slots:
            raise PracticeError("empty", message_ka="ამოცანები ვერ მომზადდა.")
        cfg.setdefault("time_limit_min", 0)
        cfg["count"] = len(slots)
        now = self.clock.now()
        sid = self.sessions.open(cfg.get("mode", "practice"), self.profile.today().isoformat(), self.clock.now_iso(),
                                 {"config": cfg})
        session = PracticeSession(sid, cfg, slots, now, adaptive, cfg["time_limit_min"] * 60, level=start_level)
        self._live[sid] = session
        while len(self._live) > KEEP_SESSIONS:
            self._live.pop(min(self._live))
        self.profile.log("practice_start", cfg.get("topic_id") or cfg.get("category_id") or cfg["scope"])
        return self.state(sid)

    def _normalize_config(self, config: dict[str, Any]) -> dict[str, Any]:
        config = dict(config or {})
        scope = config.get("scope", "topic")
        if scope not in ("topic", "category", "mixed", "mistakes"):
            raise PracticeError("bad scope", message_ka="უცნობი რეჟიმი.")
        diff = config.get("difficulty", "auto")
        if diff != "auto":
            try:
                diff = int(diff)
            except (TypeError, ValueError):
                raise PracticeError("bad difficulty", message_ka="სირთულე უნდა იყოს 1-დან 6-მდე.") from None
            if not 1 <= diff <= 6:
                raise PracticeError("bad difficulty", message_ka="სირთულე უნდა იყოს 1-დან 6-მდე.")
        try:
            count = int(config.get("count", 10))
            limit = int(config.get("time_limit_min", 0) or 0)
        except (TypeError, ValueError):
            raise PracticeError("bad numbers", message_ka="ამოცანების რაოდენობა და დრო რიცხვები უნდა იყოს.") from None
        out = {"scope": scope, "difficulty": diff, "count": max(MIN_COUNT, min(MAX_COUNT, count)),
               "time_limit_min": max(0, min(MAX_TIME_LIMIT_MIN, limit))}
        if scope == "mistakes":
            ids = config.get("mistake_ids") or []
            try:
                out["mistake_ids"] = [int(i) for i in ids][:MAX_COUNT]
            except (TypeError, ValueError):
                raise PracticeError("bad ids", message_ka="შეცდომების სია არასწორია.") from None
            out["variant"] = "similar" if config.get("variant") == "similar" else "exact"
            out["difficulty"] = "mixed"
        elif scope == "topic":
            tid = config.get("topic_id")
            if tid not in self.content.topics:
                raise NotFoundError(str(tid), message_ka="თემა ვერ მოიძებნა.")
            out["topic_id"] = tid
        elif scope == "category":
            cid = config.get("category_id")
            if cid not in self.content.categories:
                raise NotFoundError(str(cid), message_ka="კატეგორია ვერ მოიძებნა.")
            out["category_id"] = cid
        return out

    def _mistake_slots(self, cfg: dict[str, Any], rng: random.Random) -> list[Slot]:
        """Slots that re-create notebook mistakes: the exact problem, or a fresh one of the same type."""
        rows = self.mistakes.list("all")
        if cfg["mistake_ids"]:
            wanted = set(cfg["mistake_ids"])
            rows = [r for r in rows if r["id"] in wanted]
        else:
            rows = [r for r in rows if not r["resolved"]][:cfg["count"]]
        known = all_generators()
        slots = []
        for r in rows:
            if r["generator_id"] not in known:
                continue
            try:
                difficulty = int(json.loads(r["problem_snapshot"]).get("difficulty", 2))
            except (ValueError, TypeError):
                difficulty = 2
            seed = r["seed"] if cfg["variant"] == "exact" else rng.randrange(1, 2**31)
            slots.append(Slot(r["generator_id"], difficulty, seed, mistake_id=r["id"]))
        if not slots:
            raise PracticeError("no mistakes", message_ka="გასამეორებელი შეცდომები არ არის — ყოჩაღ!")
        rng.shuffle(slots)
        return slots

    def _pool(self, cfg: dict[str, Any]) -> list[Generator]:
        gens = list(all_generators().values())
        if cfg["scope"] == "topic":
            pool = [g for g in gens if g.topic_id == cfg["topic_id"]]
        elif cfg["scope"] == "category":
            pool = [g for g in gens if g.topic_id in self.content.topics
                    and self.content.topics[g.topic_id].category_id == cfg["category_id"]]
        else:
            pool = gens
        if not pool:
            raise PracticeError("no generators", message_ka="ამ თემისთვის სავარჯიშოები ჯერ არ არის მომზადებული.")
        return sorted(pool, key=lambda g: g.id)

    @staticmethod
    def _spread(pool: list[Generator], count: int, rng: random.Random) -> list[Generator]:
        """Round-robin over a shuffled pool so a session covers different problem types."""
        out: list[Generator] = []
        while len(out) < count:
            batch = pool[:]
            rng.shuffle(batch)
            out.extend(batch)
        return out[:count]

    def _start_level(self, cfg: dict[str, Any]) -> int:
        """Adaptive start: one step above the reliably-solved ceiling of the chosen topic(s)."""
        results = self.stats.topic_results()
        if cfg["scope"] == "topic":
            r = results.get(cfg["topic_id"])
            ceiling = r.ceiling if r else 0
        else:
            ceilings = [r.ceiling for t, r in results.items()
                        if cfg["scope"] == "mixed" or (t in self.content.topics
                                                       and self.content.topics[t].category_id == cfg.get("category_id"))]
            ceiling = min(ceilings) if ceilings else 0
        return max(1, min(6, ceiling + 1))

    # ============================================================ state
    def _get(self, session_id: Any) -> PracticeSession:
        try:
            sid = int(session_id)
        except (TypeError, ValueError):
            sid = -1
        session = self._live.get(sid)
        if session is None:
            raise NotFoundError(str(session_id), message_ka="სესია ვერ მოიძებნა (შესაძლოა პროგრამა გადაიტვირთა). დაიწყე ახალი.")
        return session

    def _slot(self, session: PracticeSession) -> Slot:
        slot = session.slots[session.current]
        if slot.problem is None:
            gen = get(slot.generator_id)
            slot.difficulty = session.level if session.adaptive else slot.difficulty
            slot.problem = gen.generate(slot.seed, slot.difficulty)
            slot.shown_at = self.clock.now()
        return slot

    def _time_left(self, session: PracticeSession) -> int | None:
        if not session.time_limit_s:
            return None
        used = (self.clock.now() - session.started_at).total_seconds()
        return max(0, int(session.time_limit_s - used))

    def _check_time(self, session: PracticeSession) -> None:
        left = self._time_left(session)
        if left is not None and left <= 0 and not session.finished:
            self._finish(session, reason="time")

    def state(self, session_id: Any) -> dict[str, Any]:
        session = self._get(session_id)
        self._check_time(session)
        out: dict[str, Any] = {
            "session_id": session.id, "config": session.config, "count": len(session.slots),
            "index": session.current, "finished": session.finished, "time_left_s": self._time_left(session),
            "time_limit_s": session.time_limit_s or None, "adaptive": session.adaptive,
            "progress": [self._slot_status(s) for s in session.slots],
            "xp_total": sum(s.xp for s in session.slots),
        }
        if session.finished:
            out["summary"] = self.summary(session.id)
            return out
        slot = self._slot(session)
        p = slot.problem
        assert p is not None
        topic = self.content.topics.get(p.topic_id)
        out["problem"] = {
            **p.public(), "title_ka": get(slot.generator_id).title_ka,
            "topic_name_ka": topic.name_ka if topic else p.topic_id,
            "hints_shown": [h.to_dict() for h in p.hints[:slot.hints_used]],
            "answered": slot.answered, "solution_viewed": slot.solution_viewed,
            "formula_refs": [{"id": f, "name_ka": self.content.formulas[f].name_ka}
                             for f in p.formula_refs if f in self.content.formulas],
        }
        if slot.answered or slot.solution_viewed:
            out["result"] = self._result_payload(slot)
        return out

    @staticmethod
    def _slot_status(slot: Slot) -> str:
        if slot.solution_viewed:
            return "revealed"
        if slot.answered:
            return "correct" if slot.is_correct else "wrong"
        return "open" if slot.problem is not None else "pending"

    # ============================================================ actions
    def hint(self, session_id: Any) -> dict[str, Any]:
        session = self._live_open(session_id)
        slot = self._slot(session)
        p = slot.problem
        assert p is not None
        if slot.answered or slot.solution_viewed:
            raise PracticeError("closed", message_ka="ამ ამოცანაზე პასუხი უკვე გაცემულია.")
        if slot.hints_used >= len(p.hints):
            raise PracticeError("no more hints", message_ka="მინიშნებები ამოიწურა — შეგიძლია ნახო სრული ამოხსნა.")
        slot.hints_used += 1
        return {"hint": p.hints[slot.hints_used - 1].to_dict(), "hints_used": slot.hints_used,
                "hints_left": len(p.hints) - slot.hints_used}

    def reveal(self, session_id: Any) -> dict[str, Any]:
        """Show the full solution without answering: recorded as not solved."""
        session = self._live_open(session_id)
        slot = self._slot(session)
        if slot.answered or slot.solution_viewed:
            return self._result_payload(slot)
        slot.solution_viewed = True
        slot.is_correct = False
        slot.answered = True
        self._record(session, slot, user_answer=None)
        return self._result_payload(slot)

    def submit(self, session_id: Any, answer: Any) -> dict[str, Any]:
        session = self._live_open(session_id)
        slot = self._slot(session)
        p = slot.problem
        assert p is not None
        if slot.answered:
            raise PracticeError("closed", message_ka="ამ ამოცანაზე პასუხი უკვე გაცემულია. გადადი შემდეგზე.")
        text = str(answer if answer is not None else "")[:500]
        if not text.strip():
            raise PracticeError("empty", message_ka="ჯერ ჩაწერე პასუხი.")
        result = check_answer(p.answer, text)
        if not result.understood:
            return {"understood": False, "message_ka": result.message_ka or "პასუხი ვერ წავიკითხე — სცადე სხვაგვარად ჩაწერა.",
                    "format_ka": p.public()["answer_format_ka"]}
        slot.answered = True
        slot.is_correct = bool(result.correct)
        slot.user_answer = text
        if not slot.is_correct:
            diag = diagnose(p, text)
            slot.diagnosis = diag.to_dict() if diag else None
        self._record(session, slot, user_answer=text)
        self._adapt(session, slot)
        payload = self._result_payload(slot)
        payload["understood"] = True
        payload["normalized"] = result.normalized
        payload["message_ka"] = result.message_ka
        return payload

    def next(self, session_id: Any) -> dict[str, Any]:
        session = self._get(session_id)
        self._check_time(session)
        if session.finished:
            return self.state(session.id)
        if session.current + 1 >= len(session.slots):
            self._finish(session, reason="done")
        else:
            session.current += 1
        return self.state(session.id)

    def finish(self, session_id: Any) -> dict[str, Any]:
        session = self._get(session_id)
        if not session.finished:
            self._finish(session, reason="stopped")
        return self.summary(session.id)

    def _live_open(self, session_id: Any) -> PracticeSession:
        session = self._get(session_id)
        self._check_time(session)
        if session.finished:
            raise PracticeError("finished", message_ka="სესია დასრულებულია." +
                                (" დრო ამოიწურა." if session.config.get("_end") == "time" else ""))
        return session

    # ============================================================ recording
    def _record(self, session: PracticeSession, slot: Slot, user_answer: str | None) -> None:
        p = slot.problem
        assert p is not None and slot.shown_at is not None
        now = self.clock.now()
        slot.time_ms = max(0, int((now - slot.shown_at).total_seconds() * 1000))
        fact = AttemptFact(answered_at=now, difficulty=p.difficulty, is_correct=bool(slot.is_correct),
                           hints_used=slot.hints_used, solution_viewed=slot.solution_viewed,
                           slow=slot.time_ms > SLOW_FACTOR_MS)
        score = attempt_score(fact)
        self.profile.register_study_day()
        streak = self.profile.effective_streak()
        slot.xp = xp_for_attempt(p.difficulty, score, streak) if score > 0 else 0
        day = self.profile.today().isoformat()
        slot.attempt_id = self.attempts.add(
            session_id=session.id, answered_at=self.clock.now_iso(), study_day=day,
            generator_id=p.generator_id, seed=p.seed, topic_id=p.topic_id, skills=json.dumps(p.skills),
            difficulty=p.difficulty, user_answer=user_answer, is_correct=int(bool(slot.is_correct)),
            hints_used=slot.hints_used, solution_viewed=int(slot.solution_viewed), time_ms=slot.time_ms,
            xp_awarded=slot.xp)
        if slot.mistake_id is not None:          # re-solving a notebook entry: update it, don't duplicate it
            self.mistakes.record_retry(slot.mistake_id, solved=bool(slot.is_correct) and not slot.solution_viewed)
        elif not slot.is_correct:
            self.mistakes.add(attempt_id=slot.attempt_id, generator_id=p.generator_id, seed=p.seed,
                              topic_id=p.topic_id, problem_snapshot=json.dumps(p.snapshot(), ensure_ascii=False),
                              user_answer=user_answer, correct_answer=p.answer_latex,
                              why_wrong="solution_viewed" if slot.solution_viewed
                              else (slot.diagnosis["id"] if slot.diagnosis else "wrong_answer"),
                              created_at=self.clock.now_iso())
        slot.level_info = self.profile.add_xp(slot.xp) if slot.xp else None
        for callback in self.on_answer:
            extra = callback(session, slot)
            if extra:
                slot.extra.update(extra)
                if extra.get("level"):
                    slot.level_info = extra["level"]
        slot.unlocked = self.achievements.evaluate()
        session.new_achievements.extend(slot.unlocked)

    def _adapt(self, session: PracticeSession, slot: Slot) -> None:
        """Adaptive difficulty: +1 after two clean solutions in a row, −1 after a miss."""
        if not session.adaptive:
            return
        answered = [s for s in session.slots[:session.current + 1] if s.answered]
        if not slot.is_correct:
            session.level = max(1, session.level - 1)
            return
        last_two = answered[-2:]
        if len(last_two) == 2 and all(s.is_correct and s.hints_used == 0 and s.difficulty == session.level
                                      for s in last_two):
            session.level = min(6, session.level + 1)

    def _result_payload(self, slot: Slot) -> dict[str, Any]:
        p = slot.problem
        assert p is not None
        if slot.is_correct:
            msg = HINT_RIGHT_KA if slot.hints_used else RIGHT_MESSAGES_KA[slot.seed % len(RIGHT_MESSAGES_KA)]
        elif slot.solution_viewed:
            msg = "აი, სრული ამოხსნა. ყურადღებით გაიარე ყოველი ნაბიჯი — შემდეგ მსგავს ამოცანას თავად ამოხსნი."
        else:
            msg = WRONG_INTRO_KA
        return {"correct": bool(slot.is_correct), "solution_viewed": slot.solution_viewed,
                "mistake_resolved": bool(slot.mistake_id is not None and slot.is_correct and not slot.solution_viewed),
                "verdict_ka": msg, "user_answer": slot.user_answer, "xp": slot.xp,
                "level": slot.level_info, "new_achievements": slot.unlocked,
                "diagnosis": slot.diagnosis, "writeup": writeup(p), "mission": slot.extra.get("mission"),
                **p.solution(),
                "formula_cards": [{"id": f, "name_ka": self.content.formulas[f].name_ka}
                                  for f in p.formula_refs if f in self.content.formulas]}

    # ============================================================ finish
    def _finish(self, session: PracticeSession, reason: str) -> None:
        session.finished = True
        session.ended_at = self.clock.now()
        session.config["_end"] = reason
        summary = self._build_summary(session)
        with self.db.transaction() as tx:
            tx.execute("UPDATE study_sessions SET ended_at = ?, config_json = ? WHERE id = ?",
                       (self.clock.now_iso(), json.dumps({"config": session.config, "summary": summary},
                                                         ensure_ascii=False), session.id))
        self.profile.log("practice_done", str(session.id),
                         {"correct": summary["correct"], "answered": summary["answered"]})

    def summary(self, session_id: Any) -> dict[str, Any]:
        return self._build_summary(self._get(session_id))

    def _build_summary(self, session: PracticeSession) -> dict[str, Any]:
        answered = [s for s in session.slots if s.answered]
        correct = [s for s in answered if s.is_correct]
        by_topic: dict[str, dict[str, Any]] = {}
        for s in answered:
            assert s.problem is not None
            row = by_topic.setdefault(s.problem.topic_id, {
                "topic_id": s.problem.topic_id,
                "name_ka": self.content.topics[s.problem.topic_id].name_ka if s.problem.topic_id in self.content.topics else s.problem.topic_id,
                "answered": 0, "correct": 0})
            row["answered"] += 1
            row["correct"] += int(bool(s.is_correct))
        end = session.ended_at or self.clock.now()
        wrong = [{"index": i, "prompt_ka": s.problem.prompt_ka, "prompt_latex": s.problem.prompt_latex,
                  "answer_latex": s.problem.answer_latex, "user_answer": s.user_answer,
                  "solution_viewed": s.solution_viewed}
                 for i, s in enumerate(session.slots) if s.answered and not s.is_correct and s.problem]
        weak = sorted((r for r in by_topic.values() if r["answered"] and r["correct"] / r["answered"] < 0.6),
                      key=lambda r: r["correct"] / r["answered"])
        return {
            "session_id": session.id, "mode": session.config.get("mode", "practice"),
            "count": len(session.slots), "answered": len(answered),
            "correct": len(correct), "accuracy": round(len(correct) / len(answered), 4) if answered else None,
            "xp": sum(s.xp for s in session.slots), "hints_used": sum(s.hints_used for s in session.slots),
            "duration_s": int((end - session.started_at).total_seconds()), "reason": session.config.get("_end"),
            "by_topic": list(by_topic.values()), "wrong": wrong, "weak_topics": weak,
            "achievements": session.new_achievements,
            "advice_ka": _advice(len(answered), len(correct), weak),
        }

    # ============================================================ helpers
    @staticmethod
    def preview(text: Any, kind: str = "number") -> dict[str, Any]:
        return {"latex": preview_latex(str(text or "")[:300], kind if kind in ("number", "expression", "set", "tuple", "choice") else "number")}


def _advice(answered: int, correct: int, weak: list[dict[str, Any]]) -> str:
    if not answered:
        return "ამჯერად არცერთ ამოცანას არ უპასუხე. დაიწყე მარტივი სირთულით — პირველი ნაბიჯი ყველაზე მნიშვნელოვანია."
    ratio = correct / answered
    if weak:
        names = ", ".join(w["name_ka"] for w in weak[:2])
        tip = f" გაიმეორე თემა: {names} — ჯერ ფორმულების ბარათი, მერე ისევ ვარჯიში."
    else:
        tip = ""
    if ratio >= 0.9:
        return "შესანიშნავი შედეგია! სცადე ერთი საფეხურით რთული სირთულე." + tip
    if ratio >= 0.6:
        return "კარგი შედეგია. შეცდომები გადახედე — თითოეულში ერთი კონკრეტული ნაბიჯია გამოსასწორებელი." + tip
    return "ეს თემა ჯერ კიდევ სავარჯიშოა — ეს ნორმალურია. ყოველი შეცდომის ამოხსნა ნაბიჯ-ნაბიჯ გაიარე და სცადე უფრო მარტივი სირთულე." + tip
