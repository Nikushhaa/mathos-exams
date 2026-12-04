"""Phase 9: the daily mission (დღის დავალება).

Once per study day a personal plan is built and stored (``daily_missions``):

* **mistakes** — open notebook mistakes, re-solved exactly (≈ 20 %, at least one if any);
* **weak** — weakest started topics, one step above their reliable difficulty (≈ 50 %);
* **next** — the recommended next topic on the curriculum path, gently (difficulty 1–2);
* **keep** — strong topics whose memory is fading (lowest retention), to keep them strong.

A new student (no history) gets the first topics of the curriculum path. The plan
size is the daily goal. Items are solved in an ordinary practice session; each
answer marks its item done. Finishing the mission gives a bonus of 50 XP.
"""

from __future__ import annotations

import json
import random
from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.data.db import Database
from mathos.data.repositories import MistakeRepo
from mathos.generators import by_topic
from mathos.services.exercises import ExerciseService, PracticeSession, Slot
from mathos.services.profile import ProfileService
from mathos.services.recommend import RecommendationService
from mathos.services.review import ReviewService
from mathos.services.stats import StatsService

BONUS_XP = 50
REASONS_KA = {
    "mistake": "შეცდომის გამეორება",
    "weak": "სუსტი თემა",
    "next": "ახალი თემა პროგრამიდან",
    "keep": "ძლიერი თემის შენარჩუნება",
    "start": "საფუძვლები",
}


class DailyMissionService:
    def __init__(self, content: ContentLibrary, db: Database, profile: ProfileService, stats: StatsService,
                 recommender: RecommendationService, mistakes: MistakeRepo, exercises: ExerciseService,
                 reviews: ReviewService, clock: Clock) -> None:
        self.content = content
        self.db = db
        self.profile = profile
        self.stats = stats
        self.recommender = recommender
        self.mistakes = mistakes
        self.exercises = exercises
        self.reviews = reviews
        self.clock = clock
        exercises.on_answer.append(self._on_answer)

    # ------------------------------------------------------------ plan
    def _load(self, day: str) -> dict[str, Any] | None:
        row = self.db.query_one("SELECT * FROM daily_missions WHERE study_day = ?", (day,))
        if not row:
            return None
        plan = json.loads(row["plan_json"])
        plan["completed_at"] = row["completed_at"]
        return plan

    def _save(self, day: str, plan: dict[str, Any], *, completed_at: str | None = None) -> None:
        body = {k: v for k, v in plan.items() if k != "completed_at"}
        done = sum(1 for i in plan["items"] if i["done"])
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO daily_missions (study_day, plan_json, completed_count, completed_at) VALUES (?, ?, ?, ?) "
                       "ON CONFLICT(study_day) DO UPDATE SET plan_json = excluded.plan_json, "
                       "completed_count = excluded.completed_count, "
                       "completed_at = COALESCE(daily_missions.completed_at, excluded.completed_at)",
                       (day, json.dumps(body, ensure_ascii=False), done, completed_at))

    def today_plan(self) -> dict[str, Any]:
        self.profile.require()
        day = self.profile.today().isoformat()
        plan = self._load(day)
        if plan is None:
            plan = self._build(day)
            self._save(day, plan)
            plan["completed_at"] = None
        return plan

    def _build(self, day: str) -> dict[str, Any]:
        rng = random.Random(f"daily:{day}")
        goal = max(5, min(30, self.profile.require().daily_goal))
        gens = by_topic()
        table = [r for r in self.stats.topic_table() if r["topic_id"] in gens]
        results = self.stats.topic_results()
        items: list[dict[str, Any]] = []

        def level_for(topic_id: str, bump: int = 1, cap: int = 6) -> int:
            r = results.get(topic_id)
            return max(1, min(cap, (r.ceiling if r else 0) + bump))

        def add(topic_id: str, kind: str, difficulty: int, n: int, mistake: dict | None = None) -> None:
            pool = sorted(gens.get(topic_id, []), key=lambda g: g.id)
            if not pool and not mistake:
                return
            rng.shuffle(pool)
            for k in range(n):
                if len(items) >= goal:
                    return
                if mistake:
                    items.append({"kind": kind, "topic_id": topic_id, "generator_id": mistake["generator_id"],
                                  "difficulty": difficulty, "seed": mistake["seed"], "mistake_id": mistake["id"],
                                  "done": False, "correct": None})
                else:
                    g = pool[k % len(pool)]
                    items.append({"kind": kind, "topic_id": topic_id, "generator_id": g.id, "difficulty": difficulty,
                                  "seed": rng.randrange(1, 2**31), "mistake_id": None, "done": False, "correct": None})

        # 1) mistakes (≈20 %, at least one if any are open)
        open_mistakes = [m for m in self.mistakes.list("open") if m["generator_id"] in {g.id for gl in gens.values() for g in gl}]
        n_mist = min(len(open_mistakes), max(1 if open_mistakes else 0, round(goal * 0.2)))
        for m in open_mistakes[:n_mist]:
            try:
                d = int(json.loads(m["problem_snapshot"]).get("difficulty", 2))
            except (ValueError, TypeError):
                d = 2
            add(m["topic_id"], "mistake", d, 1, mistake=m)

        started = [r for r in table if r["attempts"] > 0]
        # 2) weak topics (≈50 %)
        weak = sorted((r for r in started if r["mastery"] < 0.7), key=lambda r: (r["mastery"], -r["exam_weight"]))[:3]
        slots_weak = round(goal * 0.5)
        for i, r in enumerate(weak):
            share = slots_weak // len(weak) + (1 if i < slots_weak % len(weak) else 0)
            add(r["topic_id"], "weak", level_for(r["topic_id"]), share)
        # 3) next topic on the path (≈20 %)
        rec = self.recommender.recommend(self.stats.topic_table(), set())
        if rec.get("topic_id") in gens and rec["topic_id"] not in {r["topic_id"] for r in weak}:
            add(rec["topic_id"], "next", level_for(rec["topic_id"], bump=1, cap=2), max(1, round(goal * 0.2)))
        # 4) keep strong topics fresh — lowest retention first
        strong = sorted((r for r in started if r["mastery"] >= 0.7),
                        key=lambda r: (results[r["topic_id"]].retention if r["topic_id"] in results else 1))
        for r in strong:
            if len(items) >= goal:
                break
            add(r["topic_id"], "keep", level_for(r["topic_id"], bump=0), 2)
        # 5) fill: more weak practice — or, for a new student, the first topics of the curriculum path
        path = [t for t in self.recommender.path if t in gens]
        sources = [r["topic_id"] for r in weak] or path[:3]
        kind = "weak" if weak else "start"
        i = 0
        while len(items) < goal and sources and i < goal * 3:
            tid = sources[i % len(sources)]
            add(tid, kind, level_for(tid, bump=1, cap=6 if weak else 2), 1)
            i += 1
        rng.shuffle(items)
        # mistakes first: fresh in memory from the notebook
        items.sort(key=lambda it: it["kind"] != "mistake")
        return {"day": day, "goal": goal, "items": items, "bonus_xp": BONUS_XP, "created_at": self.clock.now_iso()}

    # ------------------------------------------------------------ view
    def overview(self) -> dict[str, Any]:
        plan = self.today_plan()
        items = plan["items"]
        done = [i for i in items if i["done"]]
        topics: dict[tuple[str, str], dict[str, Any]] = {}
        for it in items:
            t = topics.setdefault((it["topic_id"], it["kind"]), {"topic_id": it["topic_id"], "kind": it["kind"],
                                                    "reason_ka": REASONS_KA[it["kind"]],
                                                    "name_ka": self.content.topics[it["topic_id"]].name_ka
                                                    if it["topic_id"] in self.content.topics else it["topic_id"],
                                                    "count": 0, "done": 0, "correct": 0, "difficulty": it["difficulty"]})
            t["count"] += 1
            t["done"] += int(it["done"])
            t["correct"] += int(bool(it["correct"]))
        correct = sum(1 for i in done if i["correct"])
        rs = self.reviews.stats()
        return {
            "day": plan["day"], "goal": plan["goal"], "total": len(items), "done": len(done), "correct": correct,
            "accuracy": round(correct / len(done), 4) if done else None,
            "completed": plan.get("completed_at") is not None, "completed_at": plan.get("completed_at"),
            "bonus_xp": plan["bonus_xp"], "groups": list(topics.values()),
            "xp_earned": int(self.db.scalar("SELECT COALESCE(SUM(a.xp_awarded), 0) FROM attempts a JOIN study_sessions s "
                                            "ON a.session_id = s.id WHERE s.mode = 'daily' AND s.study_day = ?",
                                            (plan["day"],))),
            "reviews_due": rs["due"],
            "streak": self.profile.effective_streak(),
            "history": self._history(),
        }

    def _history(self, days: int = 14) -> list[dict[str, Any]]:
        rows = self.db.query("SELECT study_day, completed_count, completed_at, plan_json FROM daily_missions "
                             "ORDER BY study_day DESC LIMIT ?", (days,))
        out = []
        for r in rows:
            total = len(json.loads(r["plan_json"])["items"])
            out.append({"day": r["study_day"], "done": r["completed_count"], "total": total,
                        "completed": r["completed_at"] is not None})
        return out

    def completed_count(self) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM daily_missions WHERE completed_at IS NOT NULL"))

    # ------------------------------------------------------------ run
    def start(self) -> dict[str, Any]:
        plan = self.today_plan()
        slots = []
        for idx, it in enumerate(plan["items"]):
            if it["done"]:
                continue
            slots.append(Slot(it["generator_id"], it["difficulty"], it["seed"], mistake_id=it["mistake_id"],
                              daily=(plan["day"], idx)))
        if not slots:
            from mathos.services.exercises import PracticeError
            raise PracticeError("done", message_ka="დღევანდელი დავალება უკვე შესრულებულია — ყოჩაღ! ხვალ ახალი დაგხვდება.")
        cfg = {"scope": "daily", "mode": "daily", "difficulty": "mixed", "time_limit_min": 0, "day": plan["day"]}
        return self.exercises.open_session(cfg, slots, adaptive=False, start_level=slots[0].difficulty)

    def _on_answer(self, session: PracticeSession, slot: Slot) -> dict[str, Any] | None:
        if not slot.daily:
            return None
        day, idx = slot.daily
        plan = self._load(day)
        if plan is None or idx >= len(plan["items"]) or plan["items"][idx]["done"]:
            return None
        plan["items"][idx]["done"] = True
        plan["items"][idx]["correct"] = bool(slot.is_correct) and not slot.solution_viewed
        finished_now = all(i["done"] for i in plan["items"]) and plan.get("completed_at") is None
        completed_at = self.clock.now_iso() if finished_now else None
        self._save(day, plan, completed_at=completed_at)
        done = sum(1 for i in plan["items"] if i["done"])
        out: dict[str, Any] = {"mission": {"done": done, "total": len(plan["items"]), "completed": finished_now}}
        if finished_now:
            out["level"] = self.profile.add_xp(BONUS_XP)
            out["mission"]["bonus_xp"] = BONUS_XP
            self.profile.log("mission_completed", day)
        return out
