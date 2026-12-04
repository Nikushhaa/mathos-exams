"""English practice with multiple-choice exercises: grammar (stage e2, ``grammar.json``) and vocabulary
(stage e3: translations and word formation from ``vocabulary.json``). One class, two instances.

Works like the Georgian practice: a session is a list of exercises with options shuffled once; only the
first answer counts and is written to ``en_attempts``; right answers give XP and every answer counts as a
study day. Exercises never seen and those answered wrongly last time come first.
"""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.data.repositories import SessionRepo
from mathos.services.profile import ProfileService
from mathos.services.progression import xp_for_attempt
from mathos.subjects.english import EnglishLibrary
from mathos.subjects.english_vocab import Exercise as GrammarExercise

log = logging.getLogger(__name__)

MIN_COUNT, MAX_COUNT, DEFAULT_COUNT = 3, 30, 10
KEEP_SESSIONS = 8
SCOPES = ("all", "topic", "mistakes", "new")
DIRS = ("en_ka", "ka_en", "wf")          # vocabulary: only this kind of exercise
RIGHT_KA = ["სწორია!", "სწორია — ყოჩაღ!", "ზუსტად ასეა.", "Correct! სწორია."]


class EnPracticeError(MathOSError):
    code = "practice"


@dataclass
class Item:
    exercise: GrammarExercise
    options: list[str]
    shown_at: datetime | None = None
    chosen: int | None = None
    correct: bool | None = None
    xp: int = 0


@dataclass
class Session:
    id: int
    config: dict[str, Any]
    items: list[Item]
    index: int = 0
    finished: bool = False
    level: dict[str, Any] | None = None
    xp_total: int = field(default=0)


class EnGrammarService:
    TABLE = "en_attempts"          # subclasses (history) keep their answers in their own table
    PREFIX = "en"
    DIRS: tuple[str, ...] = DIRS    # allowed values of config["dir"] (= Exercise.kind)

    def __init__(self, library: EnglishLibrary, db: Database, sessions: SessionRepo, profile: ProfileService,
                 clock: Clock, kind: str = "grammar") -> None:
        self.lib = library
        self.kind = kind
        self.db = db
        self.sessions_repo = sessions
        self.profile = profile
        self.clock = clock
        self._live: dict[int, Session] = {}

    @property
    def bank(self) -> dict[str, GrammarExercise]:
        return self.lib.exercises if self.kind == "grammar" else self.lib.vocab.exercises

    @property
    def topics(self) -> dict[str, dict[str, Any]]:
        if self.kind == "grammar":
            return {t["id"]: {"title_ka": t["title_ka"], "name_en": t["name_en"], "route": f"/en/grammar/{t['id']}"}
                    for t in self.lib.grammar.values()}
        return self.lib.vocab.topics

    def _note(self) -> str:
        return self.lib.grammar_note_ka if self.kind == "grammar" else self.lib.vocab.note_ka

    def _in(self) -> tuple[str, tuple[str, ...]]:
        ids = tuple(self.topics) or ("",)
        return f"topic IN ({','.join('?' * len(ids))})", ids

    # ============================================================ history
    def _latest(self) -> dict[str, dict[str, Any]]:
        where, args = self._in()
        rows = self.db.query(f"SELECT exercise_id, is_correct, answered_at FROM {self.TABLE} "
                             f"WHERE id IN (SELECT MAX(id) FROM {self.TABLE} WHERE {where} GROUP BY exercise_id)", args)
        return {r["exercise_id"]: {"correct": bool(r["is_correct"]), "at": r["answered_at"]} for r in rows}

    def stats(self) -> dict[str, Any]:
        """Per-topic progress: an exercise is 'known' when its latest answer was right."""
        latest = self._latest()
        topics = {tid: {"total": 0, "seen": 0, "known": 0} for tid in self.topics}
        for ex in self.bank.values():
            row = topics[ex.topic]
            row["total"] += 1
            if ex.id in latest:
                row["seen"] += 1
                row["known"] += int(latest[ex.id]["correct"])
        bank = self.bank
        where, args = self._in()
        totals = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(is_correct), 0) c, "
                                   f"COALESCE(SUM(xp_awarded), 0) xp FROM {self.TABLE} WHERE {where}", args)
        day = self.db.query_one(f"SELECT COUNT(*) n, COALESCE(SUM(is_correct), 0) c FROM {self.TABLE} "
                                f"WHERE study_day = ? AND {where}", (self.profile.today().isoformat(), *args))
        return {
            "exercises": len(bank), "seen": sum(1 for i in latest if i in bank),
            "known": sum(1 for i, s in latest.items() if s["correct"] and i in bank),
            "mistakes": sum(1 for i, s in latest.items() if not s["correct"] and i in bank),
            "answered": int(totals["n"]), "correct": int(totals["c"]), "xp": int(totals["xp"]),
            "today": {"answered": int(day["n"]), "correct": int(day["c"])},
            "topics": topics,
        }

    def overview(self) -> dict[str, Any]:
        topics = [{"id": tid, **t, "exercises": sum(1 for e in self.bank.values() if e.topic == tid)}
                  for tid, t in self.topics.items()]
        note = self._note()
        return {"topics": topics, "stats": self.stats(), "note_ka": note, "kind": self.kind,
                "count": {"min": MIN_COUNT, "max": MAX_COUNT, "default": DEFAULT_COUNT}, "scopes": list(SCOPES)}

    def topic(self, topic_id: Any) -> dict[str, Any]:
        t = self.lib.grammar_topic(str(topic_id))
        if t is None:
            raise NotFoundError(str(topic_id), message_ka="გრამატიკული საკითხი ვერ მოიძებნა.")
        program = next((g for g in self.lib.program.get("grammar", []) if g["id"] == t["id"]), {})
        return {**t, "program_items_ka": program.get("items_ka", []), "progress": self.stats()["topics"][t["id"]]}

    # ============================================================ sessions
    def start(self, config: Any) -> dict[str, Any]:
        self.profile.require()
        cfg = self._normalize(config)
        pool = self._pool(cfg)
        if not pool:
            msg = ("შეცდომები არ გაქვს — ყველა სავარჯიშოს, რომელიც გააკეთე, ბოლოს სწორად უპასუხე. ყოჩაღ!"
                   if cfg["scope"] == "mistakes" else
                   "აქ ყველა სავარჯიშო უკვე გააკეთე — აირჩიე „ყველა“ ან სხვა საკითხი." if cfg["scope"] == "new"
                   else "ამ არჩევანით სავარჯიშოები ვერ მოიძებნა.")
            raise EnPracticeError("empty", message_ka=msg)
        rng = random.Random()
        chosen = self._choose(pool, cfg["count"], rng)
        sid = self.sessions_repo.open(f"{self.PREFIX}_{self.kind}", self.profile.today().isoformat(), self.clock.now_iso(), cfg)
        self._live[sid] = Session(id=sid, config=cfg, items=[Item(e, e.options(rng)) for e in chosen])
        while len(self._live) > KEEP_SESSIONS:
            self._live.pop(min(self._live))
        log.info(f"{self.PREFIX} {self.kind} practice %d: %s, %d exercises", sid, cfg, len(chosen))
        return self.state(sid)

    def _normalize(self, config: Any) -> dict[str, Any]:
        config = config if isinstance(config, dict) else {}
        scope = config.get("scope", "all")
        if scope not in SCOPES:
            raise EnPracticeError("bad scope", message_ka="ვარჯიშის ტიპი უცნობია.")
        target = config.get("id")
        if target is not None and target not in self.topics:
            raise NotFoundError(str(target), message_ka="საკითხი ვერ მოიძებნა.")
        if scope == "topic" and target is None:
            raise NotFoundError("topic", message_ka="აირჩიე საკითხი.")
        direction = config.get("dir") if config.get("dir") in self.DIRS else None
        try:
            count = int(config.get("count", DEFAULT_COUNT))
        except (TypeError, ValueError):
            count = DEFAULT_COUNT
        return {"scope": scope, "id": target if scope != "all" else None, "count": max(MIN_COUNT, min(MAX_COUNT, count)),
                "dir": direction, "kind": self.kind}

    def _pool(self, cfg: dict[str, Any]) -> list[GrammarExercise]:
        pool = [e for e in self.bank.values() if (cfg["id"] is None or e.topic == cfg["id"])
                and (cfg.get("dir") is None or e.kind == cfg["dir"])]
        if cfg["scope"] in ("mistakes", "new"):
            latest = self._latest()
            if cfg["scope"] == "mistakes":
                pool = [e for e in pool if e.id in latest and not latest[e.id]["correct"]]
            else:
                pool = [e for e in pool if e.id not in latest]
        return pool

    def _choose(self, pool: list[GrammarExercise], count: int, rng: random.Random) -> list[GrammarExercise]:
        latest = self._latest()
        now = self.clock.now()

        def weight(e: GrammarExercise) -> float:
            s = latest.get(e.id)
            if s is None:
                return 3.0
            if not s["correct"]:
                return 4.0
            try:
                days = (now - datetime.fromisoformat(s["at"])).total_seconds() / 86400
            except ValueError:
                days = 30
            return 0.3 + min(days, 30) / 15

        picked: list[GrammarExercise] = []
        candidates = list(pool)
        per_topic: dict[str, int] = {}
        while candidates and len(picked) < count:
            weights = [weight(e) / (1 + 2 * per_topic.get(e.topic, 0)) for e in candidates]
            e = rng.choices(candidates, weights=weights, k=1)[0]
            candidates.remove(e)
            picked.append(e)
            per_topic[e.topic] = per_topic.get(e.topic, 0) + 1
        return picked

    def _get(self, session_id: Any) -> Session:
        try:
            return self._live[int(session_id)]
        except (KeyError, TypeError, ValueError):
            raise NotFoundError(str(session_id), message_ka="ვარჯიშის სესია ვერ მოიძებნა — დაიწყე თავიდან.") from None

    def state(self, session_id: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if s.finished or s.index >= len(s.items):
            return {"session_id": s.id, "finished": True, "kind": self.kind, "summary": self._summary(s)}
        item = s.items[s.index]
        if item.shown_at is None:
            item.shown_at = self.clock.now()
        topic = self.topics[item.exercise.topic]
        return {"session_id": s.id, "finished": False, "kind": self.kind, "index": s.index, "total": len(s.items),
                "correct_so_far": sum(1 for i in s.items if i.correct), "config": s.config,
                "exercise": {**item.exercise.public(), "options": item.options, "topic_title_ka": topic["title_ka"],
                             "topic_name_en": topic["name_en"]},
                "answered": self._result(item) if item.chosen is not None else None}

    def answer(self, session_id: Any, choice: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if s.finished or s.index >= len(s.items):
            raise EnPracticeError("finished", message_ka="სესია დასრულებულია.")
        item = s.items[s.index]
        if item.chosen is not None:                     # the first answer counts
            return self._result(item)
        try:
            choice = int(choice)
        except (TypeError, ValueError):
            raise EnPracticeError("bad choice", message_ka="აირჩიე ერთ-ერთი პასუხი.") from None
        if not 0 <= choice < len(item.options):
            raise EnPracticeError("bad choice", message_ka="აირჩიე ერთ-ერთი პასუხი.")
        item.chosen = choice
        item.correct = item.options[choice] == item.exercise.answer
        now = self.clock.now()
        time_ms = int((now - (item.shown_at or now)).total_seconds() * 1000)
        self.profile.register_study_day()
        item.xp = xp_for_attempt(1, 1.0, self.profile.effective_streak()) if item.correct else 0
        e = item.exercise
        with self.db.transaction() as tx:
            tx.execute(f"INSERT INTO {self.TABLE} (session_id, answered_at, study_day, exercise_id, topic, user_answer, "
                       "is_correct, time_ms, xp_awarded) VALUES (?,?,?,?,?,?,?,?,?)",
                       (s.id, self.clock.now_iso(), self.profile.today().isoformat(), e.id, e.topic,
                        item.options[choice], int(item.correct), max(0, time_ms), item.xp))
        if item.xp:
            s.xp_total += item.xp
            s.level = self.profile.add_xp(item.xp)
        return self._result(item)

    def _result(self, item: Item) -> dict[str, Any]:
        e = item.exercise
        return {"chosen": item.chosen, "correct": item.correct, "correct_index": item.options.index(e.answer),
                "message_ka": random.choice(RIGHT_KA) if item.correct else "არასწორია.",
                "explain_ka": e.explain_ka, "xp": item.xp, "topic_route": self.topics[e.topic]["route"]}

    def next(self, session_id: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if not s.finished:
            if s.items[s.index].chosen is None:
                raise EnPracticeError("unanswered", message_ka="ჯერ უპასუხე სავარჯიშოს.")
            s.index += 1
            if s.index >= len(s.items):
                self._finish(s)
        return self.state(session_id)

    def stop(self, session_id: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if not s.finished:
            self._finish(s)
        return self.state(session_id)

    def _finish(self, s: Session) -> None:
        s.finished = True
        answered = [i for i in s.items if i.chosen is not None]
        self.profile.log(f"{self.PREFIX}_{self.kind}", str(s.id), {"answered": len(answered),
                                                  "correct": sum(1 for i in answered if i.correct), "xp": s.xp_total})

    def _summary(self, s: Session) -> dict[str, Any]:
        answered = [i for i in s.items if i.chosen is not None]
        correct = sum(1 for i in answered if i.correct)
        wrong: dict[str, int] = {}
        for i in answered:
            if not i.correct:
                wrong[i.exercise.topic] = wrong.get(i.exercise.topic, 0) + 1
        review = [{"id": t, "title_ka": self.topics[t]["title_ka"], "route": self.topics[t]["route"], "wrong": n}
                  for t, n in sorted(wrong.items(), key=lambda x: -x[1])]
        pct = correct / len(answered) if answered else 0
        advice = ("შესანიშნავია! შეგიძლია სხვა საკითხზე გადახვიდე." if answered and pct >= 0.9 else
                  "კარგია. გადახედე ქვემოთ ჩამოთვლილ წესებს და გაიმეორე შეცდომები." if pct >= 0.6 else
                  "ჯერ წესები გადაიკითხე, მერე „ჩემი შეცდომები“ გაიმეორე." if answered else
                  "სესია სავარჯიშოზე პასუხის გარეშე დასრულდა.")
        return {"answered": len(answered), "total": len(s.items), "correct": correct, "xp": s.xp_total,
                "level": s.level, "review_topics": review, "advice_ka": advice, "config": s.config,
                "kind": self.kind}
