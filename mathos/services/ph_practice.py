"""Physics practice with the multiple-choice player shared with English, history and geography:

* ``ph_drill`` (f2) — generated from the cards: terms, formulas, units, constants (``config["dir"]``) → ``ph_drill_attempts``;
* ``ph_tests`` (f4) — the closed questions with five options (tasks 1–35) → ``ph_test_attempts``;
* ``ph_calc`` (f5) — generated calculation problems with worked solutions → ``ph_calc_attempts``;
* ``ph_graphs`` (f6) — questions with a figure: graphs, circuits, a lens, a lever… → ``ph_graph_attempts``.

Texts may contain ``$…$`` math, drawn with KaTeX by the player. The matching tasks 36–37 (f3) are ``PhMatchingService``.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.en_grammar import EnGrammarService
from mathos.services.profile import ProfileService
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.physics import PhysicsLibrary

GROUPS = ("terms", "formulas", "units", "constants")
TABLES = {"ph_drill": "ph_drill_attempts", "ph_tests": "ph_test_attempts", "ph_calc": "ph_calc_attempts", "ph_graphs": "ph_graph_attempts"}
log = logging.getLogger(__name__)


class PhPracticeService(EnGrammarService):
    PREFIX = "practice"
    DIRS = GROUPS
    TABLE = "ph_drill_attempts"

    def __init__(self, library: PhysicsLibrary, *args: Any, kind: str = "ph_drill") -> None:
        if kind not in TABLES:
            raise ValueError(kind)
        super().__init__(library, *args, kind=kind)  # type: ignore[arg-type]
        self.TABLE = TABLES[kind]

    @property
    def bank(self) -> dict[str, Exercise]:
        return {"ph_drill": self.lib.drill, "ph_tests": self.lib.tests, "ph_calc": self.lib.calc, "ph_graphs": self.lib.graphs}[self.kind]

    @property
    def topics(self) -> dict[str, dict[str, Any]]:
        return self.lib.card_topics

    def _note(self) -> str:
        if self.kind == "ph_graphs":
            return ("გრაფიკები და ნახაზები აპისთვის არის დახატული: ყველა საჭირო რიცხვი ნახაზიდან იკითხება (ბადის ხაზებზე) ან პირობაშია მოცემული. "
                    "ყოველ პასუხს ახსნა მოსდევს.")
        return {"ph_drill": self.lib.cards_note_ka, "ph_tests": self.lib.tests_note_ka}.get(self.kind) or (
            "ამოცანები აპისთვის არის შედგენილი: რიცხვები ისეა შერჩეული, რომ პასუხი ზუსტი გამოვიდეს; ყოველ პასუხს ამოხსნა მოსდევს "
            "(ფორმულა, ჩასმა, შედეგი). სადაც მითითებულია, $g = 10$ მ/წმ².")

    def overview(self) -> dict[str, Any]:
        o = super().overview()
        if self.kind == "ph_drill":
            o["groups"] = {g: sum(1 for e in self.bank.values() if e.kind == g) for g in GROUPS}
        return o

    def topic(self, topic_id: Any) -> dict[str, Any]:
        if str(topic_id) not in self.topics:
            raise NotFoundError(str(topic_id), message_ka="საკითხი ვერ მოიძებნა.")
        return self.stats()["topics"][str(topic_id)]


# ===================================================================== f3: matching tasks 36–37
XP_PER_POINT = 3
TASK = "matching"


class PhMatchingError(MathOSError):
    code = "matching"


def score_columns(answer: list[list[str]], chosen: list[list[str]]) -> tuple[int, list[bool]]:
    """NAEC rule: a column (numbered item) is right only if exactly its letters are marked; score = right columns − 1."""
    right = [set(a) == set(c) for a, c in zip(answer, chosen)]
    return max(0, sum(right) - 1), right


class PhMatchingService:
    def __init__(self, library: PhysicsLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib, self.db, self.profile, self.clock = library, db, profile, clock

    def _task(self, task_id: Any) -> dict[str, Any]:
        t = self.lib.matching.get(str(task_id))
        if t is None:
            raise NotFoundError(str(task_id), message_ka="დავალება ვერ მოიძებნა.")
        return t

    def _best(self) -> dict[str, dict[str, int]]:
        rows = self.db.query("SELECT set_id, COUNT(*) n, MAX(score) best FROM ph_tasks WHERE task = ? GROUP BY set_id", (TASK,))
        return {r["set_id"]: {"attempts": int(r["n"]), "best": int(r["best"])} for r in rows}

    def list(self) -> dict[str, Any]:
        best = self._best()
        items = [{"id": t["id"], "kind": t["kind"], "title_ka": t["title_ka"], "topic": t["topic"],
                  "topic_name_ka": self.lib.cards[t["topic"]]["name_ka"], "total": 5,
                  "attempts": best.get(t["id"], {}).get("attempts", 0), "best": best.get(t["id"], {}).get("best")}
                 for t in self.lib.matching.values()]
        return {"items": items, "note_ka": self.lib.matching_note_ka, "tried": sum(1 for i in items if i["attempts"]),
                "done": sum(1 for i in items if i["best"] == 5)}

    def get(self, task_id: Any) -> dict[str, Any]:
        t = self._task(task_id)
        lst = self.list()
        ids = [i["id"] for i in lst["items"]]
        i = ids.index(t["id"])
        me = lst["items"][i]
        return {**self.lib.matching_public(t["id"]), "best": me["best"], "attempts": me["attempts"], "total": 5,
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None, "note_ka": lst["note_ka"]}

    def grade(self, task_id: str, chosen: Any) -> dict[str, Any]:
        """Grades without saving (the exam simulation uses this too)."""
        t = self._task(task_id)
        letters = self.lib.letters
        clean = [sorted({x for x in (chosen[i] if isinstance(chosen, list) and i < len(chosen) and isinstance(chosen[i], list) else [])
                         if x in letters}, key=letters.index) for i in range(6)]
        score, right = score_columns(t["answer"], clean)
        return {"score": score, "total": 5, "chosen": clean,
                "columns": [{"n": i + 1, "item_ka": t["left"][i], "answer": t["answer"][i], "chosen": clean[i], "correct": right[i],
                             "explain_ka": t["explain_ka"][i]} for i in range(6)]}

    def submit(self, task_id: Any, chosen: Any, time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        t = self._task(task_id)
        res = self.grade(t["id"], chosen)
        if not any(res["chosen"]):
            raise PhMatchingError("empty", message_ka="ჯერ ცხრილში ერთი ნიშანი მაინც დასვი.")
        prev = self._best().get(t["id"], {}).get("best") or 0
        xp = XP_PER_POINT * max(0, res["score"] - prev)
        try:
            ms = max(0, min(int(time_ms), 24 * 3_600_000))
        except (TypeError, ValueError):
            ms = 0
        self.profile.register_study_day()
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO ph_tasks (task, set_id, submitted_at, study_day, score, total, answers_json, time_ms, xp_awarded) "
                       "VALUES (?,?,?,?,?,?,?,?,?)", (TASK, t["id"], self.clock.now_iso(), self.profile.today().isoformat(), res["score"], 5,
                                                      json.dumps(res["chosen"], ensure_ascii=False), ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("ph_task", t["id"], {"task": TASK, "score": res["score"], "xp": xp})
        log.info("Physics matching '%s': %d/5", t["id"], res["score"])
        right = sum(c["correct"] for c in res["columns"])
        return {**res, "xp": xp, "level": level, "best_before": prev or None, "right_columns": right,
                "advice_ka": ("ყველა სვეტი სწორია — შესანიშნავია!" if right == 6 else
                              "ერთი სვეტი არასწორია — წესით ეს 1 ქულას გაკლებს (5 − 1 = 4)." if right == 5 else
                              "ყოველ შეცდომასთან ახსნაა. გახსოვდეს: ერთ ციფრს შეიძლება ერთზე მეტი ასო შეესაბამებოდეს, ან არც ერთი.")}

    def stats(self) -> dict[str, Any]:
        lst = self.list()
        return {"items": len(lst["items"]), "tried": lst["tried"], "done": lst["done"]}
