"""Geography (stages g1–g8, complete): the official 2026 exam program and the test format.

``content/geography/program.json`` mirrors NAEC's "2026 წლის ერთიანი ეროვნული გამოცდის პროგრამა გეოგრაფიაში": the five
skills checked and four sections (introduction, physical geography, human geography, geography of Georgia) with 20
topics and their items, text as in the document. ``exam_format.json``: 59 points, 2 h 40 min (NAEC 2026 table);
27 closed questions (1 point each) and open tasks 28–37 (32 points) — the task types from NAEC's preparation guide,
the composition of the open tasks from the July 2025 test. ``load_geography`` checks the numbering, sums and sources.

Stages g2–g6 (written for the app): ``cards.json`` — one card per program topic (overview, key facts, terms, key
numbers) and the term/number practice generated from it; ``questions.json`` — closed A–D questions per topic (exam
tasks 1–27); ``maps.json`` + ``maps/*.svg`` — contour maps with numbered objects and six questions each; the
calculation and figure banks are generated in ``geography_gen``.
"""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.content.search import tokenize, tokens_match
from mathos.subjects import geography_open as gopen
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.geography_gen import CALC_TOPICS, CHART_TOPICS, build_calc, build_charts, build_terms

PHASES: list[dict[str, str]] = [
    {"id": "g1", "name_ka": "საგნის ჩარჩო, ოფიციალური პროგრამა და გამოცდის ფორმატი", "status": "done"},
    {"id": "g2", "name_ka": "საკითხების ბარათები: ცნებები, ტერმინები, მთავარი ფაქტები და რიცხვები", "status": "done"},
    {"id": "g3", "name_ka": "რუკა და ნომენკლატურა: მსოფლიოსა და საქართველოს ობიექტები რუკაზე", "status": "done"},
    {"id": "g4", "name_ka": "დახურული დავალებები (1–27) საკითხების მიხედვით", "status": "done"},
    {"id": "g5", "name_ka": "გამოთვლები: მასშტაბი, კოორდინატები, აზიმუტი, სიმაღლე, დრო, დემოგრაფიული მაჩვენებლები", "status": "done"},
    {"id": "g6", "name_ka": "თვალსაჩინოებების ანალიზი: დიაგრამები, კლიმატოგრამები, პირამიდები, ტოპოგრაფიული რუკა", "status": "done"},
    {"id": "g7", "name_ka": "ღია დავალებები (28–37) და საქართველოს რეგიონები", "status": "done"},
    {"id": "g8", "name_ka": "გამოცდის სიმულაცია და პროგრესი", "status": "done"},
]

_KA = re.compile(r"[ა-ჿ]")


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


def _short(text: str, limit: int = 110) -> str:
    """Shorten at a comma or semicolon, never inside a word."""
    if len(text) <= limit:
        return text
    cut = max(text.rfind(", ", 0, limit), text.rfind("; ", 0, limit))
    return (text[:cut] if cut > 40 else text[:limit].rsplit(" ", 1)[0]) + " …"


@dataclass
class GeographyLibrary:
    program: dict[str, Any]
    exam_format: dict[str, Any]
    problems: list[str] = field(default_factory=list)
    cards: dict[str, dict[str, Any]] = field(default_factory=dict)      # topic id → card (with n, name_ka, section)
    cards_note_ka: str = ""
    questions_note_ka: str = ""
    terms: dict[str, Exercise] = field(default_factory=dict)            # g2: generated from the cards
    tests: dict[str, Exercise] = field(default_factory=dict)            # g4: hand-written closed questions
    calc: dict[str, Exercise] = field(default_factory=dict)             # g5: generated calculations
    charts: dict[str, Exercise] = field(default_factory=dict)           # g6: generated figures with questions
    maps: dict[str, dict[str, Any]] = field(default_factory=dict)       # g3: contour maps, with "svg_text" and fixed options
    maps_note_ka: str = ""
    open_tasks: dict[str, dict[str, Any]] = field(default_factory=dict)  # g7: open tasks 28–37
    open_figures: dict[str, str] = field(default_factory=dict)           # figure path → svg text
    open_note_ka: str = ""

    def open_public(self, task_id: str) -> dict[str, Any] | None:
        t = self.open_tasks.get(task_id)
        return gopen.public(t, self.open_figures) if t else None

    # ------------------------------------------------------------ practice topics (one dict per bank)
    @property
    def card_topics(self) -> dict[str, dict[str, Any]]:
        return {c["id"]: {"title_ka": c["name_ka"], "name_en": f"საკითხი {c['n']}", "route": f"/geo/cards/{c['id']}"}
                for c in self.cards.values()}

    @staticmethod
    def calc_topics() -> dict[str, dict[str, Any]]:
        return {k: {"title_ka": v, "name_en": "გამოთვლა", "route": "/geo/calc"} for k, v in CALC_TOPICS.items()}

    @staticmethod
    def chart_topics() -> dict[str, dict[str, Any]]:
        return {k: {"title_ka": v, "name_en": "თვალსაჩინოება", "route": "/geo/charts"} for k, v in CHART_TOPICS.items()}

    def card_list(self) -> list[dict[str, Any]]:
        return [{"id": c["id"], "n": c["n"], "name_ka": c["name_ka"], "section": c["section"], "section_n": c["section_n"],
                 "section_name_ka": c["section_name_ka"], "facts": len(c["facts_ka"]), "terms": len(c["terms"]),
                 "numbers": len(c["numbers"]), "drill": sum(1 for e in self.terms.values() if e.topic == c["id"]),
                 "tests": sum(1 for e in self.tests.values() if e.topic == c["id"]),
                 "maps": sum(1 for m in self.maps.values() if m["topic"] == c["id"])} for c in self.cards.values()]

    def card(self, topic_id: str) -> dict[str, Any] | None:
        c = self.cards.get(topic_id)
        if c is None:
            return None
        ids = list(self.cards)
        i = ids.index(topic_id)
        topic = next((t for t in self.topics() if t["id"] == topic_id), {})
        return {**c, "program_items_ka": topic.get("items_ka", []),
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None,
                "drill": sum(1 for e in self.terms.values() if e.topic == topic_id),
                "tests": sum(1 for e in self.tests.values() if e.topic == topic_id),
                "maps": [{"id": m["id"], "title_ka": m["title_ka"]} for m in self.maps.values() if m["topic"] == topic_id],
                "note_ka": self.cards_note_ka}

    def map_public(self, map_id: str) -> dict[str, Any] | None:
        m = self.maps.get(map_id)
        if m is None:
            return None
        c = self.cards.get(m["topic"]) or {}
        return {"id": m["id"], "title_ka": m["title_ka"], "section": m["topic"], "section_name_ka": c.get("name_ka", ""),
                "svg": m["svg_text"], "width": m["width"], "height": m["height"],
                "questions": [{"n": i + 1, "q_ka": q["q_ka"], "options": q["options"]} for i, q in enumerate(m["questions"])]}

    def topics(self) -> list[dict[str, Any]]:
        return [{**t, "section": s["id"], "section_n": s["n"], "section_name_ka": s["name_ka"]}
                for s in self.program.get("sections", []) for t in s["topics"]]

    def overview(self) -> dict[str, Any]:
        f = self.exam_format
        sections = self.program.get("sections", [])
        return {
            "year": self.program.get("year"), "source": self.program.get("source"),
            "skills_ka": self.program.get("skills_ka", []),
            "counts": {"sections": len(sections), "topics": sum(len(s["topics"]) for s in sections),
                       "items": sum(len(t["items_ka"]) for s in sections for t in s["topics"]),
                       "cards": len(self.cards), "facts": sum(len(c["facts_ka"]) for c in self.cards.values()),
                       "terms": sum(len(c["terms"]) for c in self.cards.values()), "drill": len(self.terms),
                       "tests": len(self.tests), "maps": len(self.maps), "calc": len(self.calc), "charts": len(self.charts),
                       "open": len(self.open_tasks), "regions": sum(1 for t in self.open_tasks.values() if t.get("region"))},
            "sections": [{"id": s["id"], "n": s["n"], "name_ka": s["name_ka"],
                          "topics": [{"id": t["id"], "name_ka": t["name_ka"], "items": len(t["items_ka"])} for t in s["topics"]]}
                         for s in sections],
            "exam": {"total_points": f.get("total_points"), "minutes": f.get("minutes"), "items": f.get("items"),
                     "tasks": [{k: t[k] for k in ("n", "id", "numbers", "type_ka", "name_ka", "items", "points", "type")}
                               for t in f.get("tasks", [])]},
            "phases": PHASES,
        }

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        def score(text: str) -> float:
            words = tokenize(text)
            return sum(1 for q in q_tokens if any(tokens_match(q, w) for w in words)) / len(q_tokens)

        hits: list[tuple[float, dict[str, Any]]] = []
        for t in self.topics():
            t_score = score(t["name_ka"])
            if t_score >= 0.7:
                hits.append((t_score, {"kind": "geo_topic", "id": t["id"], "title": t["name_ka"],
                                       "subtitle": f"{t['section_n']}. {t['section_name_ka']} · {len(t['items_ka'])} ქვესაკითხი",
                                       "route": f"/geo/cards/{t['id']}" if t["id"] in self.cards else f"/geo/program#{t['id']}"}))
            for i, item in enumerate(t["items_ka"]):
                i_score = score(item)
                if i_score >= 0.99:
                    hits.append((i_score * 0.9, {"kind": "geo_item", "id": f"{t['id']}-{i + 1}", "title": _short(item),
                                                 "subtitle": t["name_ka"], "route": f"/geo/program#{t['id']}"}))
        for c in self.cards.values():
            for t in c["terms"]:
                t_score = score(t["term_ka"])
                if t_score >= 0.99:
                    hits.append((t_score * 0.95, {"kind": "geo_term", "id": f"{c['id']}:{t['term_ka']}", "title": t["term_ka"],
                                                  "subtitle": f"{c['name_ka']} · {_short(t['def_ka'], 80)}",
                                                  "route": f"/geo/cards/{c['id']}#terms"}))
        for m in self.maps.values():
            m_score = score(m["title_ka"])
            if m_score >= 0.7:
                hits.append((m_score * 0.9, {"kind": "geo_map", "id": m["id"], "title": m["title_ka"],
                                             "subtitle": "რუკა და ნომენკლატურა", "route": f"/geo/map/{m['id']}"}))
        for t in self.exam_format.get("tasks", []):
            t_score = max(score(t["name_ka"]), score(t["type_ka"]))
            if t_score >= 0.7:
                hits.append((t_score * 0.85, {"kind": "geo_task", "id": t["id"], "title": f"{t['numbers']}. {t['name_ka']}",
                                              "subtitle": f"გამოცდის დავალება · {t['points']} ქულა", "route": "/geo/exam-format"}))
        hits.sort(key=lambda x: -x[0])
        return [h for _, h in hits[:limit]]


def _read(path: Path, problems: list[str]) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"geography/{path.name}: file not found")
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"geography/{path.name}: invalid JSON ({exc})")
        return {}
    return data if isinstance(data, dict) else {}


def load_geography(content_dir: Path) -> GeographyLibrary:
    problems: list[str] = []
    folder = content_dir / "geography"
    program = _read(folder / "program.json", problems)
    fmt = _read(folder / "exam_format.json", problems)
    lib = GeographyLibrary(program=program, exam_format=fmt, problems=problems)
    if program:
        _load_cards(lib, folder, problems)
        _load_maps(lib, folder, problems)
        _load_open(lib, folder, problems)
    lib.calc = build_calc()
    lib.charts = build_charts()
    if program:
        if not str((program.get("source") or {}).get("url", "")).startswith("https://"):
            problems.append("geography/program.json: the official source URL is required")
        sections = program.get("sections", [])
        if not sections or [s.get("n") for s in sections] != list(range(1, len(sections) + 1)):
            problems.append("geography/program.json: sections must be numbered 1…n")
        seen: set[str] = set()
        for s in sections:
            if not _ka(s.get("name_ka")) or not s.get("topics"):
                problems.append(f"geography/program.json: section {s.get('n')} needs a Georgian name and topics")
                continue
            for t in s["topics"]:
                if (not t.get("id") or t["id"] in seen or not _ka(t.get("name_ka")) or not t.get("items_ka")
                        or not all(_ka(i) for i in t["items_ka"])):
                    problems.append(f"geography/program.json: topic '{t.get('id')}' needs a unique id, a Georgian name and items")
                seen.add(t.get("id"))
        if not all(_ka(x) for x in program.get("skills_ka", [])) or not program.get("skills_ka"):
            problems.append("geography/program.json: the list of skills is required")
    if fmt:
        tasks = fmt.get("tasks", [])
        if [t.get("n") for t in tasks] != list(range(1, len(tasks) + 1)):
            problems.append("geography/exam_format.json: tasks must be numbered 1…n")
        if sum(t.get("points", 0) for t in tasks) != fmt.get("total_points"):
            problems.append("geography/exam_format.json: task points must add up to total_points")
        if sum(t.get("items", 0) for t in tasks) != fmt.get("items"):
            problems.append("geography/exam_format.json: task items must add up to items")
        for t in tasks:
            parts = t.get("parts")
            if parts and sum(p.get("points", 0) for p in parts) != t.get("points"):
                problems.append(f"geography/exam_format.json: the parts of task '{t.get('id')}' must add up to its points")
            if not all(_ka(t.get(k)) for k in ("name_ka", "description_ka", "checks_ka", "scoring_ka")):
                problems.append(f"geography/exam_format.json: task '{t.get('id')}' needs Georgian name, description, checks, scoring")
        if not fmt.get("sources") or not all(str(s.get("url", "")).startswith("https://") for s in fmt["sources"]):
            problems.append("geography/exam_format.json: sources with URLs are required")
    return lib


def _load_cards(lib: GeographyLibrary, folder: Path, problems: list[str]) -> None:
    cards = _read(folder / "cards.json", problems)
    questions = _read(folder / "questions.json", problems)
    topics = {t["id"]: t for t in lib.topics()}
    if cards:
        lib.cards_note_ka = cards.get("note_ka", "")
        ids = [c.get("id") for c in cards.get("cards", [])]
        if ids != list(topics):
            problems.append("geography/cards.json: needs one card per program topic, in program order")
        for n, c in enumerate(cards.get("cards", []), start=1):
            t = topics.get(c.get("id"))
            if t is None:
                continue
            ok = (_ka(c.get("overview_ka")) and c.get("facts_ka") and all(_ka(f) for f in c["facts_ka"]) and c.get("terms")
                  and all(_ka(x.get("term_ka")) and _ka(x.get("def_ka")) for x in c["terms"])
                  and all(_ka(x.get("what_ka")) and x.get("value_ka") for x in c.get("numbers", [])))
            if not ok:
                problems.append(f"geography/cards.json: card '{c['id']}' needs a Georgian overview, facts and terms")
                continue
            lib.cards[c["id"]] = {**c, "numbers": c.get("numbers", []), "n": n, "name_ka": t["name_ka"], "section": t["section"],
                                  "section_n": t["section_n"], "section_name_ka": t["section_name_ka"]}
        try:
            lib.terms = build_terms(list(lib.cards.values()))
        except ValueError as exc:
            problems.append(f"geography/cards.json: {exc}")
    if questions:
        lib.questions_note_ka = questions.get("note_ka", "")
        for sec in questions.get("sections", []):
            tid = sec.get("id")
            if tid not in lib.cards:
                problems.append(f"geography/questions.json: unknown topic '{tid}'")
                continue
            for k, q in enumerate(sec.get("questions", [])):
                wrong = tuple(q.get("wrong", []))
                if (not all(_ka(q.get(x)) for x in ("q_ka", "explain_ka")) or not q.get("answer") or len(wrong) != 3
                        or len({q["answer"], *wrong}) != 4):
                    problems.append(f"geography/questions.json: question {tid}:{k + 1} needs a question, 1 answer, 3 different wrong options")
                    continue
                eid = f"{tid}:q{k + 1}"
                lib.tests[eid] = Exercise(id=eid, topic=tid, q_en="", q_ka=q["q_ka"], answer=q["answer"], wrong=wrong,
                                          explain_ka=q["explain_ka"], kind="test")


def _load_maps(lib: GeographyLibrary, folder: Path, problems: list[str]) -> None:
    data = _read(folder / "maps.json", problems)
    if not data:
        return
    lib.maps_note_ka = data.get("note_ka", "")
    for m in data.get("maps", []):
        mid = m.get("id")
        where = f"geography/maps.json: map '{mid}'"
        if not mid or mid in lib.maps:
            problems.append(f"{where}: needs a unique id")
            continue
        if m.get("topic") not in lib.cards:
            problems.append(f"{where}: unknown topic '{m.get('topic')}'")
            continue
        try:
            svg = (folder / str(m.get("svg", ""))).read_text(encoding="utf-8")
        except OSError:
            problems.append(f"{where}: SVG file not found")
            continue
        if not svg.lstrip().startswith("<svg") or "<script" in svg.lower():
            problems.append(f"{where}: the SVG must be a plain <svg> image")
            continue
        qs = m.get("questions", [])
        bad = len(qs) != 6 or not _ka(m.get("title_ka"))
        questions = []
        for k, q in enumerate(qs):
            wrong = list(q.get("wrong", []))
            if not (_ka(q.get("q_ka")) and _ka(q.get("explain_ka")) and q.get("answer")) or len(wrong) != 3 or len({q["answer"], *wrong}) != 4:
                bad = True
                break
            options = [q["answer"], *wrong]
            if all(o.split(" ")[0].isdigit() for o in options):
                options.sort(key=lambda o: [int(x) for x in re.findall(r"\d+", o)])     # numbers in order, like a printed test
            else:
                random.Random(f"geo-map:{mid}:{k}").shuffle(options)
            questions.append({**q, "options": options, "correct": options.index(q["answer"])})
        if bad:
            problems.append(f"{where}: needs a Georgian title and six questions with 1 answer and 3 different wrong options")
            continue
        lib.maps[mid] = {**m, "section": m["topic"], "svg_text": svg, "questions": questions}


def _load_open(lib: GeographyLibrary, folder: Path, problems: list[str]) -> None:
    data = _read(folder / "open.json", problems)
    if not data:
        return

    def read_svg(path: str) -> str | None:
        try:
            return (folder / path).read_text(encoding="utf-8")
        except OSError:
            return None

    lib.open_note_ka = data.get("note_ka", "")
    lib.open_tasks, lib.open_figures, found = gopen.check(data, set(lib.cards), read_svg)
    problems.extend(found)
