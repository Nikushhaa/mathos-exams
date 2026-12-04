"""Georgian stage 3: literature questions.

Two sources, both checked by the validator:

* **hand-written questions** — ``content/georgian/questions/<work-id>.json``: plot, characters, theme and
  idea, artistic devices, context. Each has one right answer and three wrong ones (shuffled when shown),
  an explanation, and optionally ``evidence_ka`` — a passage that must occur word for word in the bundled
  text of the work (the same rule as the card quotations);
* **questions generated from the validated program and cards** — who wrote a work, what kind of work it is,
  which work a (verified) quotation comes from, which term a definition belongs to, in which work a
  character appears, to which period an author belongs. They cannot be wrong unless the program or the
  cards are wrong — and those are checked against the official program and the texts.

Every question is identified by a stable id (``hand:<work>.<n>``, ``author:<work>`` …), so practice
history survives content updates; questions removed from the content simply disappear from practice.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.subjects.georgian_cards import GeorgianCards, normalize_quote

TOPICS_KA = {
    "plot": "სიუჟეტი", "character": "პერსონაჟები", "theme": "თემა და იდეა", "device": "მხატვრული ხერხები",
    "context": "კონტექსტი", "author": "ავტორი", "kind": "ჟანრი", "quote": "ციტატა", "term": "ტერმინები",
    "period": "ეპოქა", "language": "ენის საკითხები",
}
FAMILIES = ("hand", "author", "kind", "quote", "term", "char", "period")
# kinds asked about in "kind" questions; 'prose' and 'collection' are too general to be wrong answers
_KIND_CHOICES = ("hagiography", "poem", "lyric", "story", "novel", "play", "article")
_KIND_CLOSE = {"story": {"novel"}, "novel": {"story"}}       # never offered as each other's wrong answer
_MAX_QUOTE = 160
# near-synonymous terms are never offered as each other's wrong answers (the choice would be a quibble)
_TERM_CLOSE = (
    {"იუმორი", "ირონია", "სარკაზმი", "სატირა", "გროტესკი"}, {"ლეგენდა", "თქმულება", "მითი"},
    {"ნოველა", "მოთხრობა", "რომანი"}, {"პოეზია", "ლექსი", "ლირიკა"}, {"ბიოგრაფია", "მემუარი"},
    {"ტაეპი", "სტროფი", "შაირი"}, {"ანდაზა", "აფორიზმი", "იგავ-არაკი"},
    {"ფაბულა", "სიუჟეტი", "კომპოზიცია"}, {"თემა", "იდეა", "მოტივი"}, {"ფინალი", "ეპილოგი"}, {"პროლოგი", "ექსპოზიცია"},
    {"მეტაფორა", "გაპიროვნება", "ხატოვანი თქმა", "ალეგორია", "ტროპი", "მხატვრული სახე", "მხატვრული ენა",
     "შედარება", "ეპითეტი", "პერიფრაზი"},
    {"პიესა", "კომედია", "ტრაგედია", "დრამა"},
)


@dataclass
class Question:
    id: str
    family: str
    topic: str
    q_ka: str
    answer_ka: str
    wrong_ka: list[str]
    explain_ka: str
    work_id: str | None = None
    author_id: str | None = None
    quote_ka: str | None = None          # shown as a block under the question
    lang_topic: str | None = None        # language questions: "morphology-6" …
    section: str | None = None           # language questions: "morphology" …

    def public(self) -> dict[str, Any]:
        return {"id": self.id, "family": self.family, "topic": self.topic, "topic_ka": TOPICS_KA[self.topic],
                "q_ka": self.q_ka, "quote_ka": self.quote_ka, "work_id": self.work_id, "lang_topic": self.lang_topic}

    def options(self, rng: random.Random) -> list[str]:
        opts = [self.answer_ka, *self.wrong_ka]
        rng.shuffle(opts)
        return opts


@dataclass
class QuestionBank:
    questions: dict[str, Question] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    def for_work(self, work_id: str) -> list[Question]:
        return [q for q in self.questions.values() if q.work_id == work_id]

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for q in self.questions.values():
            out[q.family] = out.get(q.family, 0) + 1
        return out


def _ka(text: Any) -> bool:
    return isinstance(text, str) and any("ა" <= ch <= "ჰ" for ch in text)


_GENERIC_NAMES = ("მთხრობელი", "კორესპონდენტი", "ბერი", "მწყემსი", "ამირა", "კაცი ვინმე", "ავტორი")


def _stem(word: str) -> str:
    """Rough Georgian stem: drop the nominative -ი / final vowel so that „ყივჩაღი“ matches „ყივჩაღის“."""
    return word[:-1] if len(word) > 4 and word[-1] in "იაეოუ" else word


def _pick(rng: random.Random, pool: list[str], exclude: set[str], n: int = 3) -> list[str]:
    pool = sorted({p for p in pool if p not in exclude})
    return rng.sample(pool, n) if len(pool) >= n else []


def _short(quote: str) -> str:
    return quote if len(quote) <= _MAX_QUOTE else quote[:_MAX_QUOTE].rsplit(" ", 1)[0] + " …"


def load_questions(folder: Path, program: dict[str, Any], cards: GeorgianCards) -> QuestionBank:
    bank = QuestionBank()
    p = bank.problems
    kinds = program.get("kinds", {})
    authors = {a["id"]: a for a in program.get("authors", [])}
    works = {w["id"]: (w, a) for a in program.get("authors", []) for w in a.get("works", [])}

    def add(q: Question) -> None:
        if q.id in bank.questions:
            p.append(f"georgian questions: duplicate id '{q.id}'")
            return
        opts = [q.answer_ka, *q.wrong_ka]
        if len(q.wrong_ka) != 3 or len(set(opts)) != 4 or not all(_ka(o) for o in opts):
            p.append(f"georgian questions: '{q.id}' needs one answer and three different wrong answers")
            return
        if not _ka(q.q_ka) or not _ka(q.explain_ka):
            p.append(f"georgian questions: '{q.id}' needs a Georgian question and explanation")
            return
        bank.questions[q.id] = q

    # ---------------------------------------------------------------- hand-written
    qdir = folder / "questions"
    for wid in works:
        path = qdir / f"{wid}.json"
        where = f"georgian/questions/{wid}.json"
        if not path.exists():
            p.append(f"{where}: questions are missing")
            continue
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            p.append(f"{where}: invalid JSON ({exc})")
            continue
        if not isinstance(items, list) or len(items) < 2:
            p.append(f"{where}: at least two questions are required")
            continue
        for item in items:
            if not isinstance(item, dict) or not str(item.get("id", "")).startswith(f"{wid}."):
                p.append(f"{where}: every question needs an id '{wid}.<n>'")
                continue
            if item.get("topic") not in ("plot", "character", "theme", "device", "context"):
                p.append(f"{where}: '{item['id']}' has an unknown topic")
                continue
            evidence = item.get("evidence_ka")
            if evidence is not None:
                text = cards.texts.get(wid)
                if text is None:
                    p.append(f"{where}: '{item['id']}' cites evidence but the work has no bundled text")
                elif normalize_quote(evidence) not in text["norm"]:
                    p.append(f"{where}: '{item['id']}' evidence not found word for word: «{evidence[:60]}»")
            add(Question(id=f"hand:{item['id']}", family="hand", topic=item["topic"], q_ka=item.get("q_ka", ""),
                         answer_ka=item.get("answer_ka", ""), wrong_ka=list(item.get("wrong_ka", [])),
                         explain_ka=item.get("explain_ka", ""), work_id=wid, author_id=works[wid][1]["id"]))
    if qdir.is_dir():
        for path in qdir.glob("*.json"):
            if path.stem not in works:
                p.append(f"georgian/questions/{path.name}: not a program work id")

    # ---------------------------------------------------------------- generated
    rng = random.Random(20260)                                  # fixed: the same distractors every start
    author_names = [a["name_ka"] for a in authors.values()]
    titles = {wid: w["title_ka"] for wid, (w, _) in works.items()}
    blobs = {wid: " ".join([*(cards.works.get(wid) or {}).get("summary_ka", []),
                            *(f"{c['name_ka']} {c['description_ka']}" for c in (cards.works.get(wid) or {}).get("characters", []))])
             for wid in works}

    def other_blob(wid: str) -> str:
        return " ".join(b for o, b in blobs.items() if o != wid)
    for wid, (w, a) in works.items():
        title = w["title_ka"]
        add(Question(id=f"author:{wid}", family="author", topic="author", q_ka=f"ვინ არის ნაწარმოების „{title}“ ავტორი?",
                     answer_ka=a["name_ka"], wrong_ka=_pick(rng, author_names, {a["name_ka"]}),
                     explain_ka=f"„{title}“ — ავტორი: {a['name_ka']}.", work_id=wid, author_id=a["id"]))
        kind = w.get("kind")
        if kind in _KIND_CHOICES:
            pool = [kinds[k] for k in _KIND_CHOICES if k != kind and k not in _KIND_CLOSE.get(kind, set())]
            add(Question(id=f"kind:{wid}", family="kind", topic="kind",
                         q_ka=f"რა სახის ნაწარმოებია „{title}“ ({a['name_ka']})?",
                         answer_ka=kinds[kind], wrong_ka=_pick(rng, pool, set()),
                         explain_ka=f"საგამოცდო პროგრამაში „{title}“ ასეა მითითებული: {kinds[kind]}.",
                         work_id=wid, author_id=a["id"]))
        card = cards.works.get(wid) or {}
        others = [t for o, t in titles.items() if o != wid]
        same_author = [titles[x["id"]] for x in a.get("works", []) if x["id"] != wid]
        for i, quote in enumerate(card.get("quotes", []), 1):
            near = rng.sample(same_author, min(1, len(same_author)))
            wrong = near + _pick(rng, others, {title, *near}, 3 - len(near))
            add(Question(id=f"quote:{wid}:{i}", family="quote", topic="quote",
                         q_ka="რომელი ნაწარმოებიდანაა ციტატა?", quote_ka=_short(quote["text_ka"]),
                         answer_ka=f"„{title}“ — {a['name_ka']}",
                         wrong_ka=[f"„{t}“ — {_author_of(works, t)}" for t in wrong],
                         explain_ka=f"ციტატის წყარო: „{title}“ ({a['name_ka']}).", work_id=wid, author_id=a["id"]))
        for c in card.get("characters", []):
            name = c["name_ka"]
            # the name must not occur in any other work's card — otherwise a wrong option could be right
            elsewhere = _stem(name.split()[0]) in other_blob(wid)
            if elsewhere or name in author_names or _stem(name.split()[0]) in title or any(g in name for g in _GENERIC_NAMES):
                continue
            add(Question(id=f"char:{wid}:{name}", family="char", topic="character",
                         q_ka=f"რომელ ნაწარმოებში მოქმედებს {name}?", answer_ka=f"„{title}“",
                         wrong_ka=[f"„{t}“" for t in _pick(rng, others, {title})],
                         explain_ka=f"{name} — {c['description_ka']}", work_id=wid, author_id=a["id"]))
    for aid, a in authors.items():
        period = (cards.authors.get(aid) or {}).get("period")
        if period:
            add(Question(id=f"period:{aid}", family="period", topic="period",
                         q_ka=f"რომელ ეპოქას განეკუთვნება ავტორი — {a['name_ka']}?", answer_ka=period,
                         wrong_ka=_pick(rng, program.get("periods_ka", []), {period}),
                         explain_ka=f"{a['name_ka']} — {period}.", author_id=aid))
    terms = list(cards.terms)
    for term, tcard in cards.terms.items():
        definition = tcard.get("definition_ka", "")
        if any(_stem(word) in definition for word in term.split() if len(word) > 3):
            continue                                             # the definition would give the answer away
        add(Question(id=f"term:{term}", family="term", topic="term", q_ka="რომელ ტერმინს ეკუთვნის ეს განმარტება?",
                     quote_ka=definition, answer_ka=term,
                     wrong_ka=_pick(rng, terms, {term}.union(*(g for g in _TERM_CLOSE if term in g))),
                     explain_ka=f"{term} — {definition}", work_id=tcard.get("example_work")))
    return bank


def _author_of(works: dict[str, tuple[dict[str, Any], dict[str, Any]]], title: str) -> str:
    for w, a in works.values():
        if w["title_ka"] == title:
            return a["name_ka"]
    return ""
