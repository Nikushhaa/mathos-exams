"""Phase 8: the mistake notebook (ჩემი შეცდომები).

Every wrong answer (and every "show solution") is stored with the full problem
snapshot. Because problems are deterministic, the notebook can re-create the
exact problem for a retry and recompute its explanation (misconception
diagnosis, steps, exam write-up) — nothing has to be trusted from old text.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.repositories import MistakeRepo
from mathos.generators import DIFFICULTY_NAMES_KA, all_generators
from mathos.generators.explain import diagnose, writeup

MAX_NOTE = 1000

WHY_LABELS_KA = {
    "solution_viewed": "ამოხსნა ნანახია პასუხამდე",
    "wrong_answer": "არასწორი პასუხი",
}


class MistakeError(MathOSError):
    code = "mistakes"


class MistakeService:
    def __init__(self, content: ContentLibrary, repo: MistakeRepo) -> None:
        self.content = content
        self.repo = repo

    # ------------------------------------------------------------- list
    def list(self, status: str = "open", category_id: str | None = None, topic_id: str | None = None) -> dict[str, Any]:
        status = status if status in ("open", "resolved", "all") else "open"
        rows = self.repo.list(status)
        everything = self.repo.list("all")
        items = [self._summary(r) for r in rows]
        if category_id:
            items = [i for i in items if i["category_id"] == category_id]
        if topic_id:
            items = [i for i in items if i["topic_id"] == topic_id]
        open_rows = [r for r in everything if not r["resolved"]]
        by_cat = Counter(self._category(r["topic_id"]) for r in open_rows)
        by_topic = Counter(r["topic_id"] for r in open_rows)
        return {
            "status": status,
            "items": items,
            "counts": {"open": len(open_rows), "resolved": len(everything) - len(open_rows), "all": len(everything)},
            "categories": [{"id": c.id, "name_ka": c.name_ka, "open": by_cat.get(c.id, 0)}
                           for c in self.content.categories.values() if by_cat.get(c.id)],
            "topics": sorted(({"id": t, "name_ka": self._topic_name(t), "open": n} for t, n in by_topic.items()),
                             key=lambda x: -x["open"]),
        }

    def _category(self, topic_id: str) -> str | None:
        t = self.content.topics.get(topic_id)
        return t.category_id if t else None

    def _topic_name(self, topic_id: str) -> str:
        t = self.content.topics.get(topic_id)
        return t.name_ka if t else topic_id

    def _summary(self, r: dict[str, Any]) -> dict[str, Any]:
        snap = _snapshot(r)
        why = r["why_wrong"] or "wrong_answer"
        problem = self._problem(r)
        label = WHY_LABELS_KA.get(why)
        if label is None and problem is not None and r["user_answer"]:
            diag = diagnose(problem, r["user_answer"])
            label = diag.title_ka if diag else WHY_LABELS_KA["wrong_answer"]
        gen = all_generators().get(r["generator_id"])
        difficulty = int(snap.get("difficulty", 0) or 0)
        return {
            "id": r["id"], "created_at": r["created_at"], "topic_id": r["topic_id"],
            "topic_name_ka": self._topic_name(r["topic_id"]), "category_id": self._category(r["topic_id"]),
            "title_ka": gen.title_ka if gen else r["generator_id"],
            "difficulty": difficulty, "difficulty_ka": DIFFICULTY_NAMES_KA.get(difficulty, ""),
            "prompt_ka": snap.get("prompt_ka", ""), "prompt_latex": snap.get("prompt_latex"),
            "user_answer": r["user_answer"], "correct_answer_latex": r["correct_answer"],
            "why_id": why, "why_ka": label or WHY_LABELS_KA["wrong_answer"],
            "resolved": bool(r["resolved"]), "times_retried": r["times_retried"], "note": r["note"] or "",
            "can_retry": gen is not None,
        }

    def _problem(self, r: dict[str, Any]):
        gen = all_generators().get(r["generator_id"])
        if gen is None:
            return None
        snap = _snapshot(r)
        try:
            problem = gen.generate(r["seed"], int(snap.get("difficulty", 2)))
        except Exception:  # noqa: BLE001 — a changed generator must not break the notebook
            return None
        # the generator may have evolved since the mistake was saved: only trust it if it is the same problem
        if problem.prompt_ka != snap.get("prompt_ka") or problem.prompt_latex != snap.get("prompt_latex"):
            return None
        return problem

    # ----------------------------------------------------------- detail
    def detail(self, mistake_id: Any) -> dict[str, Any]:
        r = self._row(mistake_id)
        out = self._summary(r)
        problem = self._problem(r)
        if problem is not None:
            diag = diagnose(problem, r["user_answer"]) if r["user_answer"] else None
            out.update({"steps": [s.to_dict() for s in problem.steps], "answer_latex": problem.answer_latex,
                        "writeup": writeup(problem), "diagnosis": diag.to_dict() if diag else None,
                        "formula_cards": [{"id": f, "name_ka": self.content.formulas[f].name_ka}
                                          for f in problem.formula_refs if f in self.content.formulas]})
        else:  # fall back to the stored snapshot
            snap = _snapshot(r)
            out.update({"steps": snap.get("steps", []), "answer_latex": snap.get("answer_latex", r["correct_answer"]),
                        "writeup": None, "diagnosis": None, "formula_cards": []})
        return out

    # ---------------------------------------------------------- actions
    def set_resolved(self, mistake_id: Any, resolved: bool) -> dict[str, Any]:
        r = self._row(mistake_id)
        self.repo.update(r["id"], resolved=int(bool(resolved)))
        return self._summary(self._row(r["id"]))

    def set_note(self, mistake_id: Any, note: Any) -> dict[str, Any]:
        r = self._row(mistake_id)
        text = str(note or "").strip()
        if len(text) > MAX_NOTE:
            raise MistakeError("note too long", message_ka=f"ჩანაწერი ძალიან გრძელია (მაქს. {MAX_NOTE} სიმბოლო).")
        self.repo.update(r["id"], note=text or None)
        return self._summary(self._row(r["id"]))

    def delete(self, mistake_id: Any) -> bool:
        r = self._row(mistake_id)
        return self.repo.delete(r["id"])

    def _row(self, mistake_id: Any) -> dict[str, Any]:
        try:
            mid = int(mistake_id)
        except (TypeError, ValueError):
            mid = -1
        row = self.repo.get(mid)
        if row is None:
            raise NotFoundError(str(mistake_id), message_ka="შეცდომა ვერ მოიძებნა.")
        return row


def _snapshot(r: dict[str, Any]) -> dict[str, Any]:
    try:
        return json.loads(r["problem_snapshot"]) or {}
    except (TypeError, ValueError):
        return {}
