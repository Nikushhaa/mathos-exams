"""Georgian language and literature — the official exam program and test format.

Source of truth: ``content/georgian/program.json`` (copied from the NAEC 2026
exam program: language sections, literary terms, periods, authors and works)
and ``content/georgian/exam_format.json`` (structure and scoring of the 2026
test). Nothing here is invented: every list mirrors the official documents,
which are cited in the files themselves.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.content.search import tokenize, tokens_match
from mathos.subjects.georgian_cards import GeorgianCards, load_cards
from mathos.subjects.georgian_editing import EditingContent, load_editing
from mathos.subjects.georgian_essay import EssayContent, load_essay
from mathos.subjects.georgian_language import LanguageContent, load_language
from mathos.subjects.georgian_reading import ReadingContent, load_reading
from mathos.subjects.georgian_quiz import QuestionBank, load_questions

_GEORGIAN = re.compile(r"[ა-ჿ]")

# Build plan for the subject (shown in the app; status updated as phases ship).
PHASES: list[dict[str, str]] = [
    {"id": "g1", "name_ka": "საგნების ჩარჩო და ოფიციალური პროგრამა", "status": "done"},
    {"id": "g2", "name_ka": "ნაწარმოებების ბარათები, ავტორები, ტერმინები და მკითხველი", "status": "done"},
    {"id": "g3", "name_ka": "ლიტერატურის კითხვები და ვარჯიში", "status": "done"},
    {"id": "g4", "name_ka": "ენის საკითხები: წესები და სავარჯიშოები", "status": "done"},
    {"id": "g5", "name_ka": "ტექსტის რედაქტირება", "status": "done"},
    {"id": "g6", "name_ka": "წაკითხულის გააზრება", "status": "done"},
    {"id": "g7", "name_ka": "თხზულება: წერა, რუბრიკა, სურვილისამებრ AI-შეფასება", "status": "done"},
    {"id": "g8", "name_ka": "გამოცდის სიმულაცია და პროგრესი", "status": "done"},
]


@dataclass
class GeorgianLibrary:
    program: dict[str, Any]
    exam_format: dict[str, Any]
    problems: list[str] = field(default_factory=list)
    authors: dict[str, dict[str, Any]] = field(default_factory=dict)
    works: dict[str, dict[str, Any]] = field(default_factory=dict)
    cards: GeorgianCards = field(default_factory=GeorgianCards)
    quiz: QuestionBank = field(default_factory=QuestionBank)
    lang: LanguageContent = field(default_factory=LanguageContent)
    editing: EditingContent = field(default_factory=EditingContent)
    reading: ReadingContent = field(default_factory=ReadingContent)
    essay: EssayContent = field(default_factory=EssayContent)

    # ------------------------------------------------------------ queries
    def kind_name(self, kind: str) -> str:
        return self.program.get("kinds", {}).get(kind, kind)

    def work_card(self, work: dict[str, Any]) -> dict[str, Any]:
        author = self.authors[work["author_id"]]
        return {**{k: v for k, v in work.items()}, "kind_ka": self.kind_name(work["kind"]),
                "author_name_ka": author["name_ka"], "has_card": work["id"] in self.cards.works,
                "has_text": work["id"] in self.cards.texts}

    def overview(self) -> dict[str, Any]:
        kinds: dict[str, int] = {}
        for w in self.works.values():
            kinds[w["kind"]] = kinds.get(w["kind"], 0) + 1
        return {
            "year": self.program.get("year"),
            "source": self.program.get("source"),
            "counts": {"language_sections": len(self.program.get("language", [])),
                       "language_items": sum(len(s["items_ka"]) for s in self.program.get("language", [])),
                       "terms": sum(len(g["terms_ka"]) for g in self.program.get("literature_terms", [])),
                       "periods": len(self.program.get("periods_ka", [])),
                       "authors": len(self.authors), "works": len(self.works)},
            "kinds": [{"kind": k, "name_ka": self.kind_name(k), "count": n} for k, n in kinds.items()],
            "exam": self.exam_summary(),
            "phases": PHASES,
        }

    def exam_summary(self) -> dict[str, Any]:
        f = self.exam_format
        return {"total_points": f.get("total_points"), "minutes": f.get("minutes"),
                "parts": [{"id": p["id"], "name_ka": p["name_ka"], "points": p["points"], "tasks": len(p["tasks"])}
                          for p in f.get("parts", [])]}

    def language(self) -> list[dict[str, Any]]:
        """Program sections with their items; each item links to its rule topic (stage g4)."""
        out = []
        for sec in self.program.get("language", []):
            topics = [{"id": f"{sec['id']}-{i}", "item_ka": item,
                       "title_ka": self.lang.topics.get(f"{sec['id']}-{i}", {}).get("title_ka"),
                       "exercises": self.lang.topics.get(f"{sec['id']}-{i}", {}).get("exercise_count", 0)}
                      for i, item in enumerate(sec["items_ka"], 1)]
            out.append({**sec, "topics": topics})
        return out

    def language_topic(self, topic_id: str) -> dict[str, Any] | None:
        t = self.lang.topics.get(topic_id)
        if t is None:
            return None
        sec_topics = [k for k in self.lang.topics if k.startswith(t["section"] + "-")]
        sec_topics.sort(key=lambda k: int(k.rsplit("-", 1)[1]))
        i = sec_topics.index(topic_id)
        neighbour = lambda k: {"id": k, "title_ka": self.lang.topics[k]["title_ka"]}  # noqa: E731
        return {**{k: v for k, v in t.items() if k != "exercises"}, "id": topic_id,
                "prev": neighbour(sec_topics[i - 1]) if i > 0 else None,
                "next": neighbour(sec_topics[i + 1]) if i + 1 < len(sec_topics) else None}

    def literature(self) -> dict[str, Any]:
        return {
            "terms": self.program.get("literature_terms", []),
            "definitions": self.term_cards(),
            "periods_ka": self.program.get("periods_ka", []),
            "authors": [{"id": a["id"], "name_ka": a["name_ka"], "order": a["order"],
                         "works": [self.work_card(w) for w in a["works"]]} for a in self.authors.values()],
            "kinds": [{"kind": k, "name_ka": v} for k, v in self.program.get("kinds", {}).items()],
        }

    def work(self, work_id: str) -> dict[str, Any] | None:
        w = self.works.get(work_id)
        if w is None:
            return None
        author = self.authors[w["author_id"]]
        siblings = [self.work_card(x) for x in author["works"] if x["id"] != work_id]
        a_card = self.cards.authors.get(author["id"], {})
        text = self.cards.texts.get(work_id)
        return {**self.work_card(w), "author": {"id": author["id"], "name_ka": author["name_ka"],
                                                "years_ka": a_card.get("years_ka"), "period": a_card.get("period")},
                "card": self.cards.works.get(work_id),
                "text_meta": dict(text["meta"]) if text else None,
                "terms_here": [{"term": t, **c} for t, c in self.cards.terms.items() if c.get("example_work") == work_id],
                "other_works": siblings, "source": self.program.get("source")}

    def term_cards(self) -> list[dict[str, Any]]:
        names = {w: self.works[w]["title_ka"] for w in self.works}
        return [{"term": t, **c, "example_title_ka": names.get(c.get("example_work", ""))}
                for t, c in self.cards.terms.items()]

    def text(self, work_id: str) -> dict[str, Any] | None:
        t = self.cards.texts.get(work_id)
        return {"meta": dict(t["meta"]), "body": t["body"]} if t else None

    def author(self, author_id: str) -> dict[str, Any] | None:
        a = self.authors.get(author_id)
        if a is None:
            return None
        return {"id": a["id"], "name_ka": a["name_ka"], "order": a["order"],
                "card": self.cards.authors.get(a["id"]),
                "works": [self.work_card(w) for w in a["works"]]}

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return []
        hits: list[tuple[float, dict[str, Any]]] = []

        def score(text: str) -> float:
            words = tokenize(text)
            matched = sum(1 for q in q_tokens if any(tokens_match(q, w) for w in words))
            return matched / len(q_tokens)

        for w in self.works.values():
            author = self.authors[w["author_id"]]
            s = max(score(w["title_ka"]) * 1.0, score(author["name_ka"]) * 0.8,
                    score(" ".join(w.get("parts_ka", []))) * 0.6)
            if s >= 1.0 or (s > 0 and len(q_tokens) > 1 and s >= 0.5):
                hits.append((s + 0.01, {"kind": "ka_work", "id": w["id"], "title": w["title_ka"],
                                        "subtitle": f"{author['name_ka']} · {self.kind_name(w['kind'])}",
                                        "route": f"/ka/work/{w['id']}"}))
        for a in self.authors.values():
            s = score(a["name_ka"])
            if s >= 1.0:
                hits.append((s + 0.02, {"kind": "ka_author", "id": a["id"], "title": a["name_ka"],
                                        "subtitle": f"ავტორი · {len(a['works'])} ნაწარმოები",
                                        "route": f"/ka/author/{a['id']}"}))
        for sec in self.program.get("language", []):
            s = score(sec["name_ka"])
            if s >= 0.7:
                hits.append((s, {"kind": "ka_language", "id": sec["id"], "title": sec["name_ka"],
                                 "subtitle": "ქართული ენა · პროგრამის ნაწილი", "route": f"/ka/language#{sec['id']}"}))
            for i, item in enumerate(sec["items_ka"], 1):
                tid = f"{sec['id']}-{i}"
                title = self.lang.topics.get(tid, {}).get("title_ka", item)
                s = max(score(item), score(title))
                if s >= 0.7:
                    hits.append((s * 0.95, {"kind": "ka_language", "id": tid, "title": title,
                                            "subtitle": f"ქართული ენა · {sec['name_ka']}", "route": f"/ka/language/{tid}"}))
        for t in self.editing.texts.values():
            if score(t.title_ka) >= 1.0:
                hits.append((0.85, {"kind": "ka_editing", "id": t.id, "title": t.title_ka,
                                    "subtitle": f"ტექსტის რედაქტირება · {len(t.errors)} შეცდომა",
                                    "route": f"/ka/editing/{t.id}"}))
        for r in self.reading.sets.values():
            if score(r.title_ka) >= 1.0:
                hits.append((0.84, {"kind": "ka_reading", "id": r.id, "title": r.title_ka,
                                    "subtitle": f"წაკითხულის გააზრება · {len(r.questions)} კითხვა",
                                    "route": f"/ka/reading/{r.id}"}))
        for group in self.program.get("literature_terms", []):
            for term in group["terms_ka"]:
                if score(term) >= 1.0:  # the term itself (definitions are long — matching them would flood results)
                    hits.append((0.9, {"kind": "ka_term", "id": term, "title": term,
                                       "subtitle": f"ლიტერატურული ტერმინი · {group['name_ka']}",
                                       "route": f"/ka/term/{term}"}))
        hits.sort(key=lambda x: -x[0])
        return [h for _, h in hits[:limit]]


# ---------------------------------------------------------------- loading
def _read(path: Path, problems: list[str]) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"georgian/{path.name}: file not found")
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"georgian/{path.name}: invalid JSON ({exc})")
        return {}
    if not isinstance(data, dict):
        problems.append(f"georgian/{path.name}: root must be an object")
        return {}
    return data


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_GEORGIAN.search(text))


def load_georgian(content_dir: Path) -> GeorgianLibrary:
    problems: list[str] = []
    folder = content_dir / "georgian"
    program = _read(folder / "program.json", problems)
    exam_format = _read(folder / "exam_format.json", problems)
    lib = GeorgianLibrary(program=program, exam_format=exam_format, problems=problems)
    kinds = program.get("kinds", {})

    if program and not (program.get("source") or {}).get("url", "").startswith("https://"):
        problems.append("georgian/program.json: the official source URL is required")
    seen_sections: set[str] = set()
    for sec in program.get("language", []):
        if not sec.get("id") or sec["id"] in seen_sections:
            problems.append("georgian/program.json: language section with missing/duplicate id")
            continue
        seen_sections.add(sec["id"])
        if not _ka(sec.get("name_ka")) or not sec.get("items_ka") or not all(_ka(i) for i in sec["items_ka"]):
            problems.append(f"georgian/program.json: language section '{sec['id']}' needs a Georgian name and items")
    for group in program.get("literature_terms", []):
        if not group.get("terms_ka") or not all(_ka(t) for t in group["terms_ka"]):
            problems.append(f"georgian/program.json: term group '{group.get('id')}' is empty or not Georgian")
    all_terms = [t for g in program.get("literature_terms", []) for t in g.get("terms_ka", [])]
    if len(all_terms) != len(set(all_terms)):
        problems.append("georgian/program.json: a literary term is listed twice")

    for a in program.get("authors", []):
        aid = a.get("id")
        if not aid or aid in lib.authors:
            problems.append(f"georgian/program.json: author with missing/duplicate id '{aid}'")
            continue
        if not _ka(a.get("name_ka")) or not a.get("works"):
            problems.append(f"georgian/program.json: author '{aid}' needs a Georgian name and works")
        lib.authors[aid] = a
        for w in a.get("works", []):
            wid = w.get("id")
            if not wid or wid in lib.works:
                problems.append(f"georgian/program.json: work with missing/duplicate id '{wid}' ({aid})")
                continue
            if not _ka(w.get("title_ka")):
                problems.append(f"georgian/program.json: work '{wid}' needs a Georgian title")
            if w.get("kind") not in kinds:
                problems.append(f"georgian/program.json: work '{wid}' has unknown kind '{w.get('kind')}'")
            if any(not _ka(p) for p in w.get("parts_ka", [])):
                problems.append(f"georgian/program.json: work '{wid}' has a non-Georgian part")
            w["author_id"] = aid
            lib.works[wid] = w
    orders = [a.get("order") for a in lib.authors.values()]
    if orders != sorted(orders):
        problems.append("georgian/program.json: authors must keep the program order")

    if exam_format:
        parts = exam_format.get("parts", [])
        total = sum(int(p.get("points", 0)) for p in parts)
        if total != exam_format.get("total_points"):
            problems.append(f"georgian/exam_format.json: parts add up to {total}, not {exam_format.get('total_points')}")
        tasks = [t for p in parts for t in p.get("tasks", [])]
        if tasks != list(range(1, len(tasks) + 1)):
            problems.append("georgian/exam_format.json: task numbers must run 1, 2, 3 … without gaps")
        if not all(_ka(p.get("description_ka")) for p in parts):
            problems.append("georgian/exam_format.json: every part needs a Georgian description")
        if not all(str(s.get("url", "")).startswith("https://") for s in exam_format.get("sources", [])) \
                or not exam_format.get("sources"):
            problems.append("georgian/exam_format.json: official sources with URLs are required")
    if program and folder.is_dir():
        lib.cards = load_cards(folder, program)
        problems.extend(lib.cards.problems)
        lib.quiz = load_questions(folder, program, lib.cards)
        problems.extend(lib.quiz.problems)
        lib.lang = load_language(folder, program)
        problems.extend(lib.lang.problems)
        for q in lib.lang.questions:
            lib.quiz.questions[q.id] = q
        lib.editing = load_editing(folder, lib.lang.topics)
        problems.extend(lib.editing.problems)
        lib.reading = load_reading(folder, lib.works, lib.cards.texts)
        problems.extend(lib.reading.problems)
        lib.essay = load_essay(folder, lib.reading.sets)
        problems.extend(lib.essay.problems)
    return lib
