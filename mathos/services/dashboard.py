"""Dashboard aggregate: everything the home screen needs in ONE call."""

from __future__ import annotations

from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.data.repositories import ActivityRepo, MistakeRepo, ReviewRepo
from mathos.generators import by_topic
from mathos.services.achievements import AchievementService
from mathos.services.profile import ProfileService
from mathos.services.recommend import RecommendationService
from mathos.services.stats import StatsService

VIEW_KINDS = ("view_topic", "view_formula")


class DashboardService:
    def __init__(self, content: ContentLibrary, profile: ProfileService, stats: StatsService,
                 recommend: RecommendationService, achievements: AchievementService,
                 activity: ActivityRepo, reviews: ReviewRepo, mistakes: MistakeRepo, clock: Clock) -> None:
        self.content = content
        self.profile = profile
        self.stats = stats
        self.recommender = recommend
        self.achievements = achievements
        self.activity = activity
        self.reviews = reviews
        self.mistakes = mistakes
        self.clock = clock

    def studied_topics(self) -> set[str]:
        topics = {t for t in self.activity.viewed_ids("view_topic") if t in self.content.topics}
        for f_id in self.activity.viewed_ids("view_formula"):
            f = self.content.formulas.get(f_id)
            if f:
                topics.update(t for t in f.topics if t in self.content.topics)
        return topics

    mission_provider = None          # set by Application: () -> dict (daily mission overview)

    def mission_status(self) -> dict[str, Any] | None:
        if self.mission_provider is None:
            return None
        o = self.mission_provider()
        return {"done": o["done"], "total": o["total"], "completed": o["completed"], "bonus_xp": o["bonus_xp"]}

    @staticmethod
    def _with_practice(rec: dict[str, Any]) -> dict[str, Any]:
        rec["has_practice"] = rec.get("topic_id") in by_topic()
        return rec

    def continue_item(self) -> dict[str, Any] | None:
        for item in self.activity.recent(limit=10, kinds=VIEW_KINDS):
            if item["kind"] == "view_formula" and item["ref_id"] in self.content.formulas:
                f = self.content.formulas[item["ref_id"]]
                return {"kind": "formula", "id": f.id, "name_ka": f.name_ka, "latex": f.latex, "at": item["at"]}
            if item["kind"] == "view_topic" and item["ref_id"] in self.content.topics:
                t = self.content.topics[item["ref_id"]]
                return {"kind": "topic", "id": t.id, "name_ka": t.name_ka, "at": item["at"]}
        return None

    def build(self) -> dict[str, Any]:
        summary = self.profile.summary()
        table = self.stats.topic_table()
        cat_mastery = self.stats.category_mastery(table)
        unlocked = [a for a in self.achievements.overview() if a["unlocked_at"]]
        unlocked.sort(key=lambda a: a["unlocked_at"], reverse=True)
        goal = summary["daily_goal"]
        done_today = summary["today"]["attempted"]
        return {
            "profile": summary,
            "goal": {"target": goal, "done": done_today, "progress": round(min(1.0, done_today / goal), 4)},
            "recommendation": self._with_practice(self.recommender.recommend(table, self.studied_topics())),
            "weakest": self.stats.weakest(3, table),
            "overall_mastery": self.stats.overall_mastery(table),
            "categories": [
                {"id": c.id, "name_ka": c.name_ka, "mastery": cat_mastery.get(c.id, 0.0)}
                for c in sorted(self.content.categories.values(), key=lambda c: c.order)
            ],
            "continue": self.continue_item(),
            "reviews_due": self.reviews.count_due(self.clock.now().isoformat(timespec="seconds")),
            "mission": self.mission_status(),
            "open_mistakes": self.mistakes.count_open(),
            "week": self.profile.week_activity(7),
            "recent_achievements": unlocked[:3],
            "achievements_total": len(self.achievements.definitions),
            "achievements_unlocked": len(unlocked),
        }
