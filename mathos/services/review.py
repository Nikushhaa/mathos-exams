"""Phase 9: formula review with spaced repetition (SM-2 family).

A card = a formula's ``review`` block ("S = ?" → "S = ½ah"). The student
recalls the formula, opens the answer and grades honestly; the grade sets the
next due date. Forgotten cards come back the same day; known ones space out
1 → 3 → ~7 → ~18 days …

Cards enter the deck when the student opens a formula card (due the next day,
so the first review is a real recall), with the "გამეორებაში დამატება" button,
or as a batch of new cards for the topics he is studying.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from mathos.content.models import ContentLibrary
from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database

GRADES = {0: "არ მახსოვდა", 1: "ძლივს გავიხსენე", 2: "გავიხსენე", 3: "ადვილად"}
MIN_EASE, START_EASE = 1.3, 2.5
AGAIN_MINUTES = 10
FIRST_REVIEW_HOURS = 20
NEW_BATCH = 5
MAX_QUEUE = 30


class ReviewError(MathOSError):
    code = "review"


def schedule(ease: float, interval: float, reps: int, grade: int) -> tuple[float, float, int, int]:
    """Pure SM-2 step → (ease, interval_days, reps, lapse_increment). interval 0 ⇒ again in minutes."""
    if grade == 0:
        return max(MIN_EASE, ease - 0.2), 0.0, 0, 1
    if grade == 1:
        new = 1.0 if reps == 0 else max(1.0, interval * 1.2)
        return max(MIN_EASE, ease - 0.15), round(new, 2), reps + 1, 0
    if grade == 2:
        new = 1.0 if reps == 0 else 3.0 if reps == 1 else interval * ease
        return ease, round(new, 2), reps + 1, 0
    new = 3.0 if reps == 0 else max(4.0, interval * ease * 1.3)
    return min(3.0, ease + 0.15), round(new, 2), reps + 1, 0


def interval_label(days: float) -> str:
    if days <= 0:
        return f"{AGAIN_MINUTES} წთ"
    if days < 1.5:
        return "ხვალ"
    if days < 30:
        return f"{round(days)} დღე"
    return f"{round(days / 30, 1)} თვე".replace(".", ",")


class ReviewService:
    def __init__(self, content: ContentLibrary, db: Database, clock: Clock) -> None:
        self.content = content
        self.db = db
        self.clock = clock

    # ---------------------------------------------------------- deck
    def _row(self, formula_id: str) -> dict[str, Any] | None:
        r = self.db.query_one("SELECT * FROM review_items WHERE item_type='formula' AND item_id=?", (formula_id,))
        return dict(r) if r else None

    def in_deck(self, formula_id: str) -> bool:
        return self._row(formula_id) is not None

    def add(self, formula_id: str, *, due_now: bool = False) -> bool:
        """Add a formula card to the deck (no-op if it is already there). Returns True if added."""
        f = self.content.formulas.get(formula_id)
        if f is None:
            raise NotFoundError(formula_id, message_ka="ფორმულა ვერ მოიძებნა.")
        if not f.raw.get("review"):
            return False
        due = self.clock.now() if due_now else self.clock.now() + timedelta(hours=FIRST_REVIEW_HOURS)
        with self.db.transaction() as tx:
            cur = tx.execute("INSERT OR IGNORE INTO review_items (item_type, item_id, ease, interval_days, reps, lapses, due_at) "
                             "VALUES ('formula', ?, ?, 0, 0, 0, ?)", (formula_id, START_EASE, due.isoformat(timespec="seconds")))
            return cur.rowcount == 1

    def remove(self, formula_id: str) -> bool:
        with self.db.transaction() as tx:
            return tx.execute("DELETE FROM review_items WHERE item_type='formula' AND item_id=?", (formula_id,)).rowcount == 1

    def add_new_batch(self, topic_ids: list[str], limit: int = NEW_BATCH) -> list[str]:
        """Put up to ``limit`` new cards (due now) from the given topics — core formulas first — into the deck."""
        added: list[str] = []
        seen: set[str] = set()
        for tid in topic_ids:
            for f in self.content.formulas_of_topic(tid):
                if len(added) >= limit:
                    return added
                if f.id in seen or self.in_deck(f.id):
                    continue
                seen.add(f.id)
                if self.add(f.id, due_now=True):
                    added.append(f.id)
        return added

    # ---------------------------------------------------------- queue
    def queue(self, limit: int = MAX_QUEUE) -> dict[str, Any]:
        now = self.clock.now().isoformat(timespec="seconds")
        rows = self.db.query("SELECT * FROM review_items WHERE item_type='formula' AND due_at <= ? "
                             "ORDER BY reps = 0, due_at LIMIT ?", (now, int(limit)))
        cards = [self._card(dict(r)) for r in rows if r["item_id"] in self.content.formulas]
        return {"cards": cards, "stats": self.stats()}

    def _card(self, r: dict[str, Any]) -> dict[str, Any]:
        f = self.content.formulas[r["item_id"]]
        rev = f.raw["review"]
        previews = {g: interval_label(schedule(r["ease"], r["interval_days"], r["reps"], g)[1]) for g in GRADES}
        return {"formula_id": f.id, "name_ka": f.name_ka, "category_id": f.category_id,
                "prompt_ka": rev.get("prompt_ka", ""), "prompt_latex": rev.get("prompt_latex"),
                "answer_latex": rev.get("answer_latex", f.latex), "formula_latex": f.latex,
                "is_new": r["reps"] == 0 and r["last_reviewed"] is None, "reps": r["reps"], "lapses": r["lapses"],
                "grades": [{"grade": g, "label_ka": GRADES[g], "next_ka": previews[g]} for g in GRADES]}

    def stats(self) -> dict[str, Any]:
        now = self.clock.now().isoformat(timespec="seconds")
        row = self.db.query_one(
            "SELECT COUNT(*) total, COALESCE(SUM(due_at <= ?), 0) due, COALESCE(SUM(reps >= 3), 0) learned, "
            "MIN(CASE WHEN due_at > ? THEN due_at END) next_due FROM review_items WHERE item_type='formula'", (now, now))
        today = self.clock.study_day().isoformat()
        done_today = int(self.db.scalar("SELECT COUNT(*) FROM activity WHERE kind='review' AND study_day=?", (today,)))
        return {"total": int(row["total"]), "due": int(row["due"]), "learned": int(row["learned"]),
                "next_due": row["next_due"], "done_today": done_today, "available": len(self.content.formulas)}

    # ---------------------------------------------------------- grading
    def grade(self, formula_id: str, grade: Any) -> dict[str, Any]:
        try:
            g = int(grade)
        except (TypeError, ValueError):
            g = -1
        if g not in GRADES:
            raise ReviewError("bad grade", message_ka="შეფასება უნდა იყოს 0–3.")
        r = self._row(formula_id)
        if r is None:
            raise NotFoundError(formula_id, message_ka="ეს ბარათი გამეორების სიაში არ არის.")
        ease, interval, reps, lapse = schedule(r["ease"], r["interval_days"], r["reps"], g)
        now = self.clock.now()
        due = now + (timedelta(minutes=AGAIN_MINUTES) if interval == 0 else timedelta(days=interval))
        with self.db.transaction() as tx:
            tx.execute("UPDATE review_items SET ease=?, interval_days=?, reps=?, lapses=lapses+?, due_at=?, last_grade=?, "
                       "last_reviewed=? WHERE item_type='formula' AND item_id=?",
                       (ease, interval, reps, lapse, due.isoformat(timespec="seconds"), g,
                        now.isoformat(timespec="seconds"), formula_id))
            tx.execute("INSERT INTO activity (at, study_day, kind, ref_id, detail_json) VALUES (?, ?, 'review', ?, ?)",
                       (now.isoformat(timespec="seconds"), self.clock.study_day().isoformat(), formula_id, f'{{"grade": {g}}}'))
        return {"formula_id": formula_id, "grade": g, "next_ka": interval_label(interval), "due_at": due.isoformat(timespec="seconds"),
                "reps": reps, "learned": reps >= 3}

    def reviews_done(self) -> int:
        return int(self.db.scalar("SELECT COUNT(*) FROM activity WHERE kind='review'"))

    @staticmethod
    def parse_due(text: str | None) -> datetime | None:
        return datetime.fromisoformat(text) if text else None
