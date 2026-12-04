"""Load content JSON files into a :class:`ContentLibrary`.

Loading is tolerant (collects problems instead of crashing on the first one);
:mod:`mathos.content.validator` then decides what is fatal.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from mathos.content.models import Category, ContentLibrary, Formula, Topic
from mathos.core.errors import ContentError

log = logging.getLogger(__name__)


class ContentLoader:
    def __init__(self, content_dir: Path) -> None:
        self.content_dir = content_dir
        self.problems: list[str] = []

    # ------------------------------------------------------------------ public
    def load(self) -> ContentLibrary:
        self.problems.clear()
        curriculum = self._read_json(self.content_dir / "curriculum.json")
        if curriculum is None:
            raise ContentError("curriculum.json missing or unreadable",
                               message_ka="სასწავლო პროგრამის ფაილი ვერ ჩაიტვირთა.")
        categories, topics = self._parse_curriculum(curriculum)
        formulas = self._load_formulas()
        library = ContentLibrary(version=int(curriculum.get("version", 1)),
                                 categories=categories, topics=topics, formulas=formulas)
        log.info("Content loaded: %s (%d load problems)", library.stats(), len(self.problems))
        return library

    # ----------------------------------------------------------------- helpers
    def _read_json(self, path: Path) -> dict[str, Any] | None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self.problems.append(f"{path.name}: file not found")
            return None
        except (OSError, json.JSONDecodeError) as exc:
            self.problems.append(f"{path.relative_to(self.content_dir)}: invalid JSON ({exc})")
            return None
        if not isinstance(data, dict):
            self.problems.append(f"{path.name}: root must be an object")
            return None
        return data

    def _parse_curriculum(self, data: dict[str, Any]) -> tuple[dict[str, Category], dict[str, Topic]]:
        categories: dict[str, Category] = {}
        topics: dict[str, Topic] = {}
        for cat_index, cat in enumerate(data.get("categories", [])):
            cat_id = cat.get("id")
            if not cat_id:
                self.problems.append(f"curriculum: category #{cat_index} has no id")
                continue
            if cat_id in categories:
                self.problems.append(f"curriculum: duplicate category id '{cat_id}'")
                continue
            topic_ids: list[str] = []
            for t_index, t in enumerate(cat.get("topics", [])):
                t_id = t.get("id")
                if not t_id:
                    self.problems.append(f"curriculum: topic #{t_index} in '{cat_id}' has no id")
                    continue
                if t_id in topics:
                    self.problems.append(f"curriculum: duplicate topic id '{t_id}'")
                    continue
                topics[t_id] = Topic(
                    id=t_id,
                    name_ka=t.get("name_ka", ""),
                    summary_ka=t.get("summary_ka", ""),
                    category_id=cat_id,
                    exam_weight=int(t.get("exam_weight", 1)),
                    prerequisites=tuple(t.get("prerequisites", [])),
                    formulas=tuple(t.get("formulas", [])),
                    aliases=tuple(t.get("aliases", [])),
                    order=t_index,
                )
                topic_ids.append(t_id)
            categories[cat_id] = Category(
                id=cat_id, name_ka=cat.get("name_ka", ""), icon=cat.get("icon", "dot"),
                order=int(cat.get("order", cat_index)), topic_ids=tuple(topic_ids),
            )
        return categories, topics

    def _load_formulas(self) -> dict[str, Formula]:
        formulas: dict[str, Formula] = {}
        formula_dir = self.content_dir / "formulas"
        for path in sorted(formula_dir.rglob("*.json")):
            data = self._read_json(path)
            if data is None:
                continue
            rel = str(path.relative_to(self.content_dir)).replace("\\", "/")
            f_id = data.get("id")
            if not f_id:
                self.problems.append(f"{rel}: formula has no id")
                continue
            if f_id in formulas:
                self.problems.append(f"{rel}: duplicate formula id '{f_id}' "
                                     f"(also in {formulas[f_id].source_file})")
                continue
            if path.stem != f_id:
                self.problems.append(f"{rel}: file name must equal id '{f_id}'")
            formulas[f_id] = Formula(
                id=f_id,
                name_ka=data.get("name_ka", ""),
                category_id=data.get("category", ""),
                topics=tuple(data.get("topics", [])),
                latex=data.get("latex", ""),
                related=tuple(data.get("related", [])),
                aliases=tuple(data.get("aliases", [])),
                source_file=rel,
                raw=data,
            )
        return formulas
