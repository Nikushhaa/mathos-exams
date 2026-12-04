"""History practice (stages h3–h4): the same multiple-choice player as English grammar, with history banks.

* ``kind="chrono"`` — questions generated from the topic cards: dates, the order of events, persons and terms
  (``config["dir"]`` = ``dates`` | ``persons`` | ``terms`` narrows it); answers go to ``hi_attempts``.
* ``kind="tests"`` — the hand-written closed questions (exam tasks 1–35) per topic; answers go to ``hi_test_attempts``.
"""

from __future__ import annotations

from typing import Any

from mathos.core.errors import NotFoundError
from mathos.services.en_grammar import EnGrammarService
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.history import HistoryLibrary

GROUPS = ("dates", "persons", "terms")


class HiPracticeService(EnGrammarService):
    PREFIX = "hi"
    DIRS = GROUPS

    def __init__(self, library: HistoryLibrary, *args: Any, kind: str = "chrono") -> None:
        super().__init__(library, *args, kind=kind)  # type: ignore[arg-type]
        self.TABLE = "hi_attempts" if kind == "chrono" else "hi_test_attempts"

    @property
    def bank(self) -> dict[str, Exercise]:
        return self.lib.chrono if self.kind == "chrono" else self.lib.tests

    @property
    def topics(self) -> dict[str, dict[str, Any]]:
        return self.lib.topics

    def _note(self) -> str:
        return self.lib.cards_note_ka if self.kind == "chrono" else self.lib.questions_note_ka

    def overview(self) -> dict[str, Any]:
        o = super().overview()
        if self.kind == "chrono":
            o["groups"] = {g: sum(1 for e in self.bank.values() if e.kind == g) for g in GROUPS}
        return o

    def topic(self, topic_id: Any) -> dict[str, Any]:
        if str(topic_id) not in self.topics:
            raise NotFoundError(str(topic_id), message_ka="საკითხი ვერ მოიძებნა.")
        return self.stats()["topics"][str(topic_id)]
