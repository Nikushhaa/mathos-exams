"""The list of school subjects shown on the start screen (``content/subjects.json``)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SUBJECT_STATUSES = ("ready", "building", "planned")


@dataclass(frozen=True)
class Subject:
    id: str
    name_ka: str
    short_ka: str
    mark: str
    tagline_ka: str
    description_ka: str
    status: str
    home: str | None

    @property
    def available(self) -> bool:
        return self.status != "planned" and bool(self.home)

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "available": self.available}


@dataclass
class SubjectRegistry:
    subjects: list[Subject]
    problems: list[str]

    def get(self, subject_id: Any) -> Subject | None:
        return next((s for s in self.subjects if s.id == subject_id), None)

    def available_ids(self) -> list[str]:
        return [s.id for s in self.subjects if s.available]


def load_subjects(path: Path) -> SubjectRegistry:
    problems: list[str] = []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return SubjectRegistry([], [f"subjects.json unreadable: {exc}"])
    subjects: list[Subject] = []
    seen: set[str] = set()
    for i, item in enumerate(raw.get("subjects", [])):
        sid = item.get("id")
        if not sid or sid in seen:
            problems.append(f"subjects.json: subject #{i} has a missing or duplicate id")
            continue
        status = item.get("status")
        if status not in SUBJECT_STATUSES:
            problems.append(f"subjects.json: '{sid}' has unknown status '{status}'")
            continue
        missing = [k for k in ("name_ka", "short_ka", "mark", "tagline_ka", "description_ka") if not item.get(k)]
        if missing:
            problems.append(f"subjects.json: '{sid}' lacks {', '.join(missing)}")
        if status != "planned" and not str(item.get("home") or "").startswith("/"):
            problems.append(f"subjects.json: '{sid}' is {status} but has no home route")
        seen.add(sid)
        subjects.append(Subject(id=sid, name_ka=item.get("name_ka", ""), short_ka=item.get("short_ka", ""),
                                mark=item.get("mark", ""), tagline_ka=item.get("tagline_ka", ""),
                                description_ka=item.get("description_ka", ""), status=status, home=item.get("home")))
    if "math" not in seen:
        problems.append("subjects.json: the 'math' subject is required")
    return SubjectRegistry(subjects, problems)
