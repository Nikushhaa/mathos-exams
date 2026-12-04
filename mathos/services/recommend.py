"""Recommendation — "what should I study today?": one clear recommendation with a reason.

Decision order
--------------
1. A weak topic (≥3 attempts, mastery < 60 %). If one of its prerequisites is
   itself weak (< 50 %), recommend the prerequisite first — fixing the
   foundation is faster than drilling the harder topic.
2. Otherwise, the next topic along the curriculum path (prerequisites first,
   then exam weight) that has not been studied yet.
3. Otherwise (everything started), the topic with the lowest mastery.

Scoring per ARCHITECTURE §9 refines this in Phase 9 once reviews exist.
"""

from __future__ import annotations

from typing import Any

from mathos.content.models import ContentLibrary

WEAK_THRESHOLD = 0.6
PREREQ_WEAK_THRESHOLD = 0.5


def curriculum_path(content: ContentLibrary) -> list[str]:
    """Topological order of topics: prerequisites before dependants; ties by category/topic order."""
    order_key = {t.id: (content.categories[t.category_id].order, t.order) for t in content.topics.values()}
    remaining = {t.id: set(p for p in t.prerequisites if p in content.topics) for t in content.topics.values()}
    path: list[str] = []
    while remaining:
        ready = sorted((t for t, pre in remaining.items() if not pre), key=lambda t: order_key[t])
        if not ready:  # cycle — validator reports it; fall back to declared order
            ready = sorted(remaining, key=lambda t: order_key[t])
        nxt = ready[0]
        path.append(nxt)
        del remaining[nxt]
        for pre in remaining.values():
            pre.discard(nxt)
    return path


class RecommendationService:
    def __init__(self, content: ContentLibrary) -> None:
        self.content = content
        self._path = curriculum_path(content)

    @property
    def path(self) -> list[str]:
        """Topic ids in teaching order (prerequisites first)."""
        return list(self._path)

    def recommend(self, table: list[dict[str, Any]], studied: set[str]) -> dict[str, Any]:
        by_id = {r["topic_id"]: r for r in table}
        weak = sorted((r for r in table if r["attempts"] >= 3 and r["mastery"] < WEAK_THRESHOLD),
                      key=lambda r: (r["mastery"], -r["exam_weight"]))
        if weak:
            target = weak[0]
            topic = self.content.topics[target["topic_id"]]
            for pre_id in topic.prerequisites:
                pre = by_id.get(pre_id)
                if pre and pre["attempts"] >= 3 and pre["mastery"] < PREREQ_WEAK_THRESHOLD:
                    return self._result(pre_id, "prerequisite",
                                        f"«{topic.name_ka}» გიჭირს, რადგან მისი საფუძველი — «{pre['name_ka']}» — "
                                        f"ჯერ კარგად არ არის ათვისებული ({round(pre['mastery'] * 100)}%). "
                                        "ჯერ ის გავიმეოროთ: ფორმულები და მარტივი ამოცანები.", minutes=10)
            return self._result(target["topic_id"], "weak",
                                f"ამ თემაში შენი ათვისება {round(target['mastery'] * 100)}%-ია. "
                                "დღეს 5–10 წუთი დაუთმე მის გამეორებას.", minutes=10)

        started = {r["topic_id"] for r in table if r["attempts"] > 0} | studied
        for topic_id in self._path:
            if topic_id not in started:
                topic = self.content.topics[topic_id]
                if not started:
                    reason = "დავიწყოთ საფუძვლებიდან — ყველაფერი დანარჩენი ამაზე დგას."
                elif topic.prerequisites:
                    names = ", ".join(f"«{self.content.topics[p].name_ka}»" for p in topic.prerequisites)
                    reason = f"შემდეგი თემა პროგრამაში. ეყრდნობა: {names}."
                else:
                    reason = "შემდეგი თემა პროგრამაში — წინასწარ ცოდნას არ საჭიროებს."
                return self._result(topic_id, "next", reason, minutes=15)

        lowest = min(table, key=lambda r: r["mastery"])
        return self._result(lowest["topic_id"], "maintain",
                            "ყველა თემა დაწყებული გაქვს. ეს ყველაზე ნაკლებად ათვისებულია — გავაძლიეროთ.", minutes=10)

    def _result(self, topic_id: str, kind: str, reason_ka: str, minutes: int) -> dict[str, Any]:
        topic = self.content.topics[topic_id]
        formulas = [f.summary() for f in self.content.formulas_of_topic(topic_id)]
        return {"topic_id": topic_id, "name_ka": topic.name_ka, "kind": kind, "reason_ka": reason_ka,
                "minutes": minutes, "formulas": formulas,
                "headline_ka": f"დღეს გირჩევთ: {topic.name_ka}"}
