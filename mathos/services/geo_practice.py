"""Geography practice (stages g2–g6): the multiple-choice player shared with English and history, with four banks.

Kinds carry the ``geo_`` prefix so the shared player can tell them from the history banks.

* ``kind="geo_terms"`` (g2) — terms and key numbers from the topic cards (``config["dir"]`` = ``terms`` | ``numbers``);
* ``kind="geo_tests"`` (g4) — the hand-written closed questions per topic (exam tasks 1–27);
* ``kind="geo_calc"`` (g5) — calculations with a worked solution, by calculation type;
* ``kind="geo_charts"`` (g6) — questions on a figure (climate diagram, pyramid, bar/line/pie chart), by figure type.

Each bank keeps its answers in its own table (``geo_term_attempts``, ``geo_test_attempts``, ``geo_calc_attempts``,
``geo_chart_attempts``). The map task (g3) reuses the history map service with the table ``geo_tasks``.
"""

from __future__ import annotations

from typing import Any

from mathos.core.errors import NotFoundError
from mathos.services.en_grammar import EnGrammarService
from mathos.services.hi_maps import HiMapService
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.geography import GeographyLibrary

KINDS = ("geo_terms", "geo_tests", "geo_calc", "geo_charts")
TABLES = {"geo_terms": "geo_term_attempts", "geo_tests": "geo_test_attempts", "geo_calc": "geo_calc_attempts",
          "geo_charts": "geo_chart_attempts"}
NOTES = {"geo_calc": "გამოთვლები აპისთვის არის დაწერილი: რიცხვები საწვრთნელია, ყოველ პასუხს ამოხსნა მოსდევს. ჩვეული მიახლოებები: "
                 "მერიდიანის 1° ≈ 111 კმ; 1° გრძედი = 4 წუთი; ტემპერატურა ≈6 °C-ით ეცემა ყოველ 1 კმ-ზე; წნევა 1 მმ-ით მცირდება ყოველ 10,5 მ-ზე.",
         "geo_charts": "დიაგრამები აპისთვის არის დახატული სასწავლო მონაცემებით (რეალური ქვეყნები და სადგურები არ არის); კლიმატოგრამები "
                   "თითოეული ჰავის ტიპის ტიპურ სურათს მისდევს."}


class GeoPracticeService(EnGrammarService):
    PREFIX = "practice"
    DIRS = ("terms", "numbers")

    def __init__(self, library: GeographyLibrary, *args: Any, kind: str = "geo_terms") -> None:
        if kind not in KINDS:
            raise ValueError(kind)
        super().__init__(library, *args, kind=kind)  # type: ignore[arg-type]
        self.TABLE = TABLES[kind]

    @property
    def bank(self) -> dict[str, Exercise]:
        return {"geo_terms": self.lib.terms, "geo_tests": self.lib.tests, "geo_calc": self.lib.calc,
                "geo_charts": self.lib.charts}[self.kind]

    @property
    def topics(self) -> dict[str, dict[str, Any]]:
        if self.kind == "geo_calc":
            return self.lib.calc_topics()
        if self.kind == "geo_charts":
            return self.lib.chart_topics()
        return self.lib.card_topics

    def _note(self) -> str:
        return {"geo_terms": self.lib.cards_note_ka, "geo_tests": self.lib.questions_note_ka}.get(self.kind) or NOTES[self.kind]

    def overview(self) -> dict[str, Any]:
        o = super().overview()
        if self.kind == "geo_terms":
            o["groups"] = {g: sum(1 for e in self.bank.values() if e.kind == g) for g in self.DIRS}
        return o

    def topic(self, topic_id: Any) -> dict[str, Any]:
        if str(topic_id) not in self.topics:
            raise NotFoundError(str(topic_id), message_ka="საკითხი ვერ მოიძებნა.")
        return self.stats()["topics"][str(topic_id)]


class GeoMapService(HiMapService):
    """Contour maps with numbered objects (stage g3): six closed questions per map, checked at once."""
    TABLE = "geo_tasks"
    LOG = "geo_task"

    def submit(self, map_id: Any, answers: Any, time_ms: Any = 0) -> dict[str, Any]:
        res = super().submit(map_id, answers, time_ms)
        if 4 <= res["score"] < res["total"]:
            res["advice_ka"] = "კარგია. ყოველ შეცდომასთან ახსნაა — ნახე, სად მდებარეობს ობიექტი და რა ორიენტირით იცნობ მას რუკაზე."
        elif res["score"] < 4:
            res["advice_ka"] = ("ჯერ რუკაზე ორიენტირები იპოვე: კონტინენტები, ზღვები, საქართველოს საზღვრები და დიდი მდინარეები. "
                                "მერე თითოეული ციფრი მათთან შეადარე. შეგიძლია ჯერ ბარათები გადახედო.")
        return res
