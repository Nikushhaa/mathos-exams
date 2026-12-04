"""Typed views over the JSON content.

The raw dictionaries are kept (``raw``) because the UI renders formula cards
directly from them; the typed fields are what the Python side reasons about
(references, search, recommendations).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Topic:
    id: str
    name_ka: str
    summary_ka: str
    category_id: str
    exam_weight: int
    prerequisites: tuple[str, ...]
    formulas: tuple[str, ...]
    aliases: tuple[str, ...]
    order: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name_ka": self.name_ka, "summary_ka": self.summary_ka,
            "category_id": self.category_id, "exam_weight": self.exam_weight,
            "prerequisites": list(self.prerequisites), "formulas": list(self.formulas),
            "aliases": list(self.aliases), "order": self.order,
        }


@dataclass(frozen=True)
class Category:
    id: str
    name_ka: str
    icon: str
    order: int
    topic_ids: tuple[str, ...]


@dataclass(frozen=True)
class Formula:
    id: str
    name_ka: str
    category_id: str
    topics: tuple[str, ...]
    latex: str
    related: tuple[str, ...]
    aliases: tuple[str, ...]
    source_file: str
    raw: dict[str, Any] = field(repr=False, compare=False)

    def summary(self) -> dict[str, Any]:
        return {"id": self.id, "name_ka": self.name_ka, "category_id": self.category_id,
                "latex": self.latex, "topics": list(self.topics), "aliases": list(self.aliases)}


@dataclass
class ContentLibrary:
    version: int
    categories: dict[str, Category]
    topics: dict[str, Topic]
    formulas: dict[str, Formula]

    def topics_of(self, category_id: str) -> list[Topic]:
        return [self.topics[t] for t in self.categories[category_id].topic_ids]

    def formulas_of_topic(self, topic_id: str) -> list[Formula]:
        """Topic's formulas, most relevant first: the topic's declared core formulas (in
        curriculum order), then cards whose main topic this is, then other related cards."""
        declared = list(self.topics[topic_id].formulas)
        cards = [f for f in self.formulas.values() if topic_id in f.topics or f.id in declared]

        def rank(f: Formula) -> tuple:
            if f.id in declared:
                return (0, declared.index(f.id), "")
            return (1 if f.topics and f.topics[0] == topic_id else 2, 0, f.name_ka)

        return sorted(cards, key=rank)

    def curriculum_tree(self) -> list[dict[str, Any]]:
        tree = []
        for cat in sorted(self.categories.values(), key=lambda c: c.order):
            tree.append({
                "id": cat.id, "name_ka": cat.name_ka, "icon": cat.icon,
                "topics": [
                    {**t.to_dict(), "formula_count": len(self.formulas_of_topic(t.id))}
                    for t in self.topics_of(cat.id)
                ],
            })
        return tree

    def stats(self) -> dict[str, int]:
        return {"categories": len(self.categories), "topics": len(self.topics),
                "formulas": len(self.formulas)}
