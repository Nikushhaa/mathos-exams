"""Georgian stage 3: literature practice (questions with four options).

A session is a list of questions chosen for the student, each with its options shuffled once. Only the
**first** answer to a question counts; it is written to ``ka_attempts`` (kept apart from the mathematics
``attempts`` so that mathematics mastery, statistics and exam numbers stay untouched). A right answer
gives XP (shared profile level) and every answer counts as study for the streak.

Choosing questions: questions never seen and questions answered wrongly last time come first, then the
ones answered right longest ago — so practice keeps returning to what is not known yet.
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
from mathos.subjects.georgian import GeorgianLibrary
from mathos.subjects.georgian_quiz import TOPICS_KA, Question

log = logging.getLogger(__name__)

MIN_COUNT, MAX_COUNT, DEFAULT_COUNT = 3, 30, 10
KEEP_SESSIONS = 8
SCOPES = ("all", "author", "work", "topic", "mistakes", "new", "language", "lang_section", "lang_topic")
TARGETED = ("author", "work", "topic", "lang_section", "lang_topic")
PARTS = ("literature", "language")       # optional id of "mistakes" / "new": only that part of the subject
RIGHT_KA = ["სწორია!", "სწორია — ყოჩაღ!", "ზუსტად ასეა.", "სწორია, კარგი მუშაობაა!"]


class KaPracticeError(MathOSError):
    code = "practice"


@dataclass
class Item:
    question: Question
    options: list[str]
    shown_at: datetime | None = None
    chosen: int | None = None
    correct: bool | None = None
    xp: int = 0


@dataclass
class KaSession:
    id: int
    config: dict[str, Any]
    items: list[Item]
    index: int = 0
    finished: bool = False
    level: dict[str, Any] | None = None
    xp_total: int = field(default=0)


class KaPracticeService:
    def __init__(self, library: GeorgianLibrary, db: Database, sessions: SessionRepo, profile: ProfileService,
                 clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.sessions_repo = sessions
        self.profile = profile
        self.clock = clock
        self._live: dict[int, KaSession] = {}

    # ============================================================ history
    def _latest(self) -> dict[str, dict[str, Any]]:
        """question_id → {correct, at, tries} for every question answered at least once."""
        rows = self.db.query(
            "SELECT question_id, is_correct, answered_at, "
            "(SELECT COUNT(*) FROM ka_attempts b WHERE b.question_id = a.question_id) AS tries "
            "FROM ka_attempts a WHERE id IN (SELECT MAX(id) FROM ka_attempts GROUP BY question_id)")
        return {r["question_id"]: {"correct": bool(r["is_correct"]), "at": r["answered_at"], "tries": r["tries"]}
                for r in rows}

    def stats(self) -> dict[str, Any]:
        """Per-work and per-topic progress: a question is 'known' when its latest answer was right."""
        latest = self._latest()
        bank = self.lib.quiz.questions
        works: dict[str, dict[str, int]] = {}
        topics: dict[str, dict[str, int]] = {}
        lang_topics: dict[str, dict[str, int]] = {}
        lang_sections: dict[str, dict[str, int]] = {}
        parts: dict[str, dict[str, int]] = {}
        for q in bank.values():
            state = latest.get(q.id)
            part = "language" if q.family == "lang" else "literature"
            for key, table in ((q.work_id, works), (q.topic, topics), (q.lang_topic, lang_topics),
                               (q.section, lang_sections), (part, parts)):
                if key is None:
                    continue
                row = table.setdefault(key, {"total": 0, "seen": 0, "known": 0})
                row["total"] += 1
                if state:
                    row["seen"] += 1
                    row["known"] += int(state["correct"])
        totals = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(is_correct), 0) c, "
                                   "COALESCE(SUM(xp_awarded), 0) xp FROM ka_attempts")
        today = self.profile.today().isoformat()
        day = self.db.query_one("SELECT COUNT(*) n, COALESCE(SUM(is_correct), 0) c FROM ka_attempts WHERE study_day = ?",
                                (today,))
        known = sum(1 for qid, s in latest.items() if s["correct"] and qid in bank)
        return {
            "questions": len(bank), "seen": sum(1 for qid in latest if qid in bank), "known": known,
            "mistakes": sum(1 for qid, s in latest.items() if not s["correct"] and qid in bank),
            "answered": int(totals["n"]), "correct": int(totals["c"]), "xp": int(totals["xp"]),
            "today": {"answered": int(day["n"]), "correct": int(day["c"])},
            "works": works, "lang_topics": lang_topics, "lang_sections": lang_sections,
            "literature": {**{"total": 0, "seen": 0, "known": 0}, **parts.get("literature", {})},
            "language": {**{"total": 0, "seen": 0, "known": 0}, **parts.get("language", {})},
            "lang_mistakes": sum(1 for qid, s in latest.items() if not s["correct"] and qid in bank
                                 and bank[qid].family == "lang"),
            "topics": [{"topic": t, "name_ka": TOPICS_KA[t], **v} for t, v in topics.items()],
        }

    def options(self) -> dict[str, Any]:
        return {
            "scopes": list(SCOPES), "count": {"min": MIN_COUNT, "max": MAX_COUNT, "default": DEFAULT_COUNT},
            "authors": [{"id": a["id"], "name_ka": a["name_ka"]} for a in self.lib.authors.values()],
            "works": [{"id": w["id"], "title_ka": w["title_ka"], "author_id": w["author_id"]} for w in self.lib.works.values()],
            "topics": [{"topic": t, "name_ka": n} for t, n in TOPICS_KA.items() if t != "language"],
            "lang_sections": [{"id": sec["id"], "name_ka": sec["name_ka"],
                               "topics": [{"id": t["id"], "title_ka": t["title_ka"]} for t in sec["topics"] if t["title_ka"]]}
                              for sec in self.lib.language()],
            "stats": self.stats(),
        }

    # ============================================================ sessions
    def start(self, config: Any) -> dict[str, Any]:
        self.profile.require()
        cfg = self._normalize(config)
        pool = self._pool(cfg)
        if not pool:
            msg = ("შეცდომები არ გაქვს — ყველა კითხვას, რომელსაც უპასუხე, ბოლოს სწორად უპასუხე. ყოჩაღ!"
                   if cfg["scope"] == "mistakes" else
                   "ყველა კითხვას უკვე უპასუხე — აირჩიე სხვა ნაწარმოები ან „ყველა კითხვა“." if cfg["scope"] == "new"
                   else "ამ არჩევანით კითხვები ვერ მოიძებნა.")
            raise KaPracticeError("empty", message_ka=msg)
        rng = random.Random()
        chosen = self._choose(pool, cfg["count"], rng)
        sid = self.sessions_repo.open("ka_practice", self.profile.today().isoformat(), self.clock.now_iso(), cfg)
        session = KaSession(id=sid, config=cfg, items=[Item(q, q.options(rng)) for q in chosen])
        self._live[sid] = session
        while len(self._live) > KEEP_SESSIONS:
            self._live.pop(min(self._live))
        log.info("Georgian practice %d: %s, %d questions", sid, cfg, len(chosen))
        return self.state(sid)

    def _normalize(self, config: Any) -> dict[str, Any]:
        config = config if isinstance(config, dict) else {}
        scope = config.get("scope", "all")
        if scope not in SCOPES:
            raise KaPracticeError("bad scope", message_ka="ვარჯიშის ტიპი უცნობია.")
        target = config.get("id")
        if scope == "author" and target not in self.lib.authors:
            raise NotFoundError(str(target), message_ka="ავტორი ვერ მოიძებნა.")
        if scope == "work" and target not in self.lib.works:
            raise NotFoundError(str(target), message_ka="ნაწარმოები ვერ მოიძებნა.")
        if scope == "topic" and target not in TOPICS_KA:
            raise NotFoundError(str(target), message_ka="თემა ვერ მოიძებნა.")
        if scope == "lang_section" and target not in {s["id"] for s in self.lib.program.get("language", [])}:
            raise NotFoundError(str(target), message_ka="ენის ნაწილი ვერ მოიძებნა.")
        if scope == "lang_topic" and target not in self.lib.lang.topics:
            raise NotFoundError(str(target), message_ka="ენის საკითხი ვერ მოიძებნა.")
        try:
            count = int(config.get("count", DEFAULT_COUNT))
        except (TypeError, ValueError):
            count = DEFAULT_COUNT
        if scope in ("mistakes", "new") and target not in (None, *PARTS):
            raise NotFoundError(str(target), message_ka="საგნის ასეთი ნაწილი არ არსებობს.")
        return {"scope": scope, "id": target if scope in TARGETED or scope in ("mistakes", "new") else None,
                "count": max(MIN_COUNT, min(MAX_COUNT, count))}

    def _pool(self, cfg: dict[str, Any]) -> list[Question]:
        qs = list(self.lib.quiz.questions.values())
        scope, target = cfg["scope"], cfg["id"]
        if scope == "all":
            qs = [q for q in qs if q.family != "lang"]            # "mixed" = literature; language has its own scopes
        elif scope == "language":
            qs = [q for q in qs if q.family == "lang"]
        elif scope == "lang_section":
            qs = [q for q in qs if q.section == target]
        elif scope == "lang_topic":
            qs = [q for q in qs if q.lang_topic == target]
        elif scope == "author":
            qs = [q for q in qs if q.author_id == target]
        elif scope == "work":
            qs = [q for q in qs if q.work_id == target]
        elif scope == "topic":
            qs = [q for q in qs if q.topic == target]
        if scope in ("mistakes", "new") and target:
            qs = [q for q in qs if (q.family == "lang") == (target == "language")]
        if scope == "mistakes":
            latest = self._latest()
            qs = [q for q in qs if q.id in latest and not latest[q.id]["correct"]]
        elif scope == "new":
            latest = self._latest()
            qs = [q for q in qs if q.id not in latest]
        return qs

    def _choose(self, pool: list[Question], count: int, rng: random.Random) -> list[Question]:
        latest = self._latest()
        now = self.clock.now()

        def weight(q: Question) -> float:
            s = latest.get(q.id)
            if s is None:
                return 3.0
            if not s["correct"]:
                return 4.0
            try:
                days = (now - datetime.fromisoformat(s["at"])).total_seconds() / 86400
            except ValueError:
                days = 30
            return 0.3 + min(days, 30) / 15          # right answers come back slowly as time passes

        picked: list[Question] = []
        candidates = list(pool)
        works_used: dict[str | None, int] = {}
        while candidates and len(picked) < count:
            # don't let one work fill a mixed session
            weights = [weight(q) / (1 + 2 * works_used.get(q.work_id or q.lang_topic, 0)) for q in candidates]
            q = rng.choices(candidates, weights=weights, k=1)[0]
            candidates.remove(q)
            picked.append(q)
            works_used[q.work_id or q.lang_topic] = works_used.get(q.work_id or q.lang_topic, 0) + 1
        return picked

    def _get(self, session_id: Any) -> KaSession:
        try:
            session = self._live[int(session_id)]
        except (KeyError, TypeError, ValueError):
            raise NotFoundError(str(session_id), message_ka="ვარჯიშის სესია ვერ მოიძებნა — დაიწყე თავიდან.") from None
        return session

    def state(self, session_id: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if s.finished or s.index >= len(s.items):
            return {"session_id": s.id, "finished": True, "summary": self._summary(s)}
        item = s.items[s.index]
        if item.shown_at is None:
            item.shown_at = self.clock.now()
        return {"session_id": s.id, "finished": False, "index": s.index, "total": len(s.items),
                "correct_so_far": sum(1 for i in s.items if i.correct), "config": s.config,
                "question": {**item.question.public(), "options": item.options,
                             **({"work_title_ka": self.lib.works[item.question.work_id]["title_ka"]}
                                if item.question.work_id in self.lib.works else {}),
                             **({"lang_title_ka": self.lib.lang.topics[item.question.lang_topic]["title_ka"]}
                                if item.question.lang_topic in self.lib.lang.topics else {})},
                "answered": self._result(item) if item.chosen is not None else None}

    def answer(self, session_id: Any, choice: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if s.finished or s.index >= len(s.items):
            raise KaPracticeError("finished", message_ka="სესია დასრულებულია.")
        item = s.items[s.index]
        if item.chosen is not None:                     # the first answer counts — repeated clicks change nothing
            return self._result(item)
        try:
            choice = int(choice)
        except (TypeError, ValueError):
            raise KaPracticeError("bad choice", message_ka="აირჩიე ერთ-ერთი პასუხი.") from None
        if not 0 <= choice < len(item.options):
            raise KaPracticeError("bad choice", message_ka="აირჩიე ერთ-ერთი პასუხი.")
        item.chosen = choice
        item.correct = item.options[choice] == item.question.answer_ka
        now = self.clock.now()
        time_ms = int((now - (item.shown_at or now)).total_seconds() * 1000)
        self.profile.register_study_day()
        item.xp = xp_for_attempt(1, 1.0, self.profile.effective_streak()) if item.correct else 0
        q = item.question
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO ka_attempts (session_id, answered_at, study_day, question_id, family, work_id, "
                       "author_id, user_answer, is_correct, time_ms, xp_awarded) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (s.id, self.clock.now_iso(), self.profile.today().isoformat(), q.id, q.family, q.work_id,
                        q.author_id, item.options[choice], int(item.correct), max(0, time_ms), item.xp))
        if item.xp:
            s.xp_total += item.xp
            s.level = self.profile.add_xp(item.xp)
        return self._result(item)

    def _result(self, item: Item) -> dict[str, Any]:
        q = item.question
        return {"chosen": item.chosen, "correct": item.correct, "correct_index": item.options.index(q.answer_ka),
                "lang_route": f"/ka/language/{q.lang_topic}" if q.lang_topic else None,
                "message_ka": random.choice(RIGHT_KA) if item.correct else "არასწორია.",
                "explain_ka": q.explain_ka, "xp": item.xp,
                "work_route": f"/ka/work/{q.work_id}" if q.work_id in self.lib.works else None}

    def next(self, session_id: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if not s.finished:
            if s.items[s.index].chosen is None:
                raise KaPracticeError("unanswered", message_ka="ჯერ უპასუხე კითხვას.")
            s.index += 1
            if s.index >= len(s.items):
                self._finish(s)
        return self.state(session_id)

    def stop(self, session_id: Any) -> dict[str, Any]:
        s = self._get(session_id)
        if not s.finished:
            self._finish(s)
        return self.state(session_id)

    def _finish(self, s: KaSession) -> None:
        s.finished = True
        answered = [i for i in s.items if i.chosen is not None]
        self.profile.log("ka_practice", str(s.id), {"answered": len(answered),
                                                   "correct": sum(1 for i in answered if i.correct), "xp": s.xp_total})

    def _summary(self, s: KaSession) -> dict[str, Any]:
        answered = [i for i in s.items if i.chosen is not None]
        correct = sum(1 for i in answered if i.correct)
        wrong_works: dict[str, int] = {}
        for i in answered:
            if not i.correct and i.question.work_id in self.lib.works:
                wrong_works[i.question.work_id] = wrong_works.get(i.question.work_id, 0) + 1
        review = [{"id": w, "title_ka": self.lib.works[w]["title_ka"], "wrong": n}
                  for w, n in sorted(wrong_works.items(), key=lambda x: -x[1])]
        wrong_lang: dict[str, int] = {}
        for i in answered:
            if not i.correct and i.question.lang_topic in self.lib.lang.topics:
                wrong_lang[i.question.lang_topic] = wrong_lang.get(i.question.lang_topic, 0) + 1
        review_lang = [{"id": t, "title_ka": self.lib.lang.topics[t]["title_ka"], "wrong": n}
                       for t, n in sorted(wrong_lang.items(), key=lambda x: -x[1])]
        pct = correct / len(answered) if answered else 0
        what = ("ბარათებს და წესებს" if review and review_lang else "წესებს" if review_lang else "ბარათებს")
        what_nom = ("ბარათები და წესები" if review and review_lang else "წესები" if review_lang else "ბარათები")
        advice = ("შესანიშნავია! შეგიძლია უფრო რთულ თემაზე გადახვიდე." if answered and pct >= 0.9 else
                  f"კარგია. გადახედე ქვემოთ ჩამოთვლილ {what} და გაიმეორე შეცდომები." if pct >= 0.6 else
                  f"ჯერ {what_nom} გადაიკითხე, მერე „ჩემი შეცდომები“ გაიმეორე." if answered else
                  "სესია კითხვაზე პასუხის გარეშე დასრულდა.")
        return {"answered": len(answered), "total": len(s.items), "correct": correct, "xp": s.xp_total,
                "level": s.level, "review_works": review, "review_lang": review_lang, "advice_ka": advice,
                "config": s.config}
