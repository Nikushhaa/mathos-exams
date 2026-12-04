"""Physics (stage f1): the official 2026 exam program and the test format.

``content/physics/program.json`` mirrors NAEC's "2026 წლის ერთიანი ეროვნული გამოცდების პროგრამა ფიზიკაში": the four
skills checked (with their points) and ten topics with their items — the document's sentences, "its unit" joined to
the item before (built by ``tools/ph_program_build.py``). Stage f2: ``cards.json`` — one card per topic (overview,
statements, formulas in LaTeX, quantities with SI units, terms, constants; ``tools/ph_cards_build.py``) and the drill
generated from it (``physics_gen``). Stages f3–f5: ``matching.json`` (tasks 36–37: six items, six options, an item may
match several or none; score = correct columns − 1), ``questions.json`` (closed questions with five options, tasks 1–35)
and generated calculation problems with worked solutions (``physics_calc``). Stage f6: questions with a figure — graphs,
circuits, a lens, a lever (``physics_graphs``). Stage f7: ``problems.json`` — problems 38–41 with a scoring scheme of
1-point steps (``physics_problems``). Stage f8 (the exam simulation) is ``services/ph_exam.py``. ``exam_format.json``: 63 points, 3 hours (NAEC 2026 table);
1–35 multiple choice with five options, 36–37 matching (5 points each), 38–41 problems with the solution shown
(3 + 5 + 5 + 5), pass mark 25 % = 16 points (NAEC's physics guide). ``load_physics`` checks numbering, sums and sources.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.content.search import tokenize, tokens_match
from mathos.subjects.english_vocab import Exercise
from mathos.subjects import physics_problems as pp
from mathos.subjects.physics_calc import build_calc
from mathos.subjects.physics_gen import build_drill
from mathos.subjects.physics_graphs import build_graphs

PHASES: list[dict[str, str]] = [
    {"id": "f1", "name_ka": "საგნის ჩარჩო, ოფიციალური პროგრამა და გამოცდის ფორმატი", "status": "done"},
    {"id": "f2", "name_ka": "საკითხების ბარათები: კანონები, ფორმულები, სიდიდეები და ერთეულები", "status": "done"},
    {"id": "f3", "name_ka": "ფორმულები და ერთეულები: ვარჯიში და შესაბამისობის დავალებები (36–37)", "status": "done"},
    {"id": "f4", "name_ka": "დახურული დავალებები (1–35) საკითხების მიხედვით", "status": "done"},
    {"id": "f5", "name_ka": "საანგარიშო ამოცანები ნაბიჯ-ნაბიჯ ამოხსნით", "status": "done"},
    {"id": "f6", "name_ka": "გრაფიკები, სქემები და ნახაზები: მოძრაობა, წრედები, სხივები, აირის პროცესები", "status": "done"},
    {"id": "f7", "name_ka": "ამოცანები 38–41: ამოხსნის გზა და შეფასება ნაბიჯების მიხედვით", "status": "done"},
    {"id": "f8", "name_ka": "გამოცდის სიმულაცია და პროგრესი", "status": "done"},
]

_KA = re.compile(r"[ა-ჿ]")


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


def _short(text: str, limit: int = 110) -> str:
    if len(text) <= limit:
        return text
    cut = max(text.rfind(", ", 0, limit), text.rfind("; ", 0, limit))
    return (text[:cut] if cut > 40 else text[:limit].rsplit(" ", 1)[0]) + " …"


@dataclass
class PhysicsLibrary:
    program: dict[str, Any]
    exam_format: dict[str, Any]
    problems: list[str] = field(default_factory=list)
    cards: dict[str, dict[str, Any]] = field(default_factory=dict)       # topic id → card (with n, name_ka)
    cards_note_ka: str = ""
    drill: dict[str, Exercise] = field(default_factory=dict)             # f2: terms, formulas, units, constants
    tests: dict[str, Exercise] = field(default_factory=dict)             # f4: closed questions, five options
    tests_note_ka: str = ""
    calc: dict[str, Exercise] = field(default_factory=dict)              # f5: calculation problems
    graphs: dict[str, Exercise] = field(default_factory=dict)            # f6: questions with a figure
    tasks: dict[str, dict[str, Any]] = field(default_factory=dict)       # f7: problems 38–41
    tasks_note_ka: str = ""
    matching: dict[str, dict[str, Any]] = field(default_factory=dict)    # f3: tasks 36–37
    matching_note_ka: str = ""
    letters: list[str] = field(default_factory=list)

    def matching_public(self, task_id: str) -> dict[str, Any] | None:
        t = self.matching.get(task_id)
        if t is None:
            return None
        return {k: t[k] for k in ("id", "kind", "topic", "title_ka", "intro_ka", "left", "right")} | {"letters": self.letters,
                                                                                                    "topic_name_ka": self.cards.get(t["topic"], {}).get("name_ka", "")}

    def task_public(self, task_id: str) -> dict[str, Any] | None:
        t = self.tasks.get(task_id)
        return pp.public(t, self.cards.get(t["topic"], {}).get("name_ka", "")) if t else None

    @property
    def card_topics(self) -> dict[str, dict[str, Any]]:
        return {c["id"]: {"title_ka": c["name_ka"], "name_en": f"საკითხი {c['n']}", "route": f"/ph/cards/{c['id']}"} for c in self.cards.values()}

    def card_list(self) -> list[dict[str, Any]]:
        return [{"id": c["id"], "n": c["n"], "name_ka": c["name_ka"], "facts": len(c["facts_ka"]), "formulas": len(c["formulas"]),
                 "quantities": len(c["quantities"]), "terms": len(c["terms"]),
                 "drill": sum(1 for e in self.drill.values() if e.topic == c["id"]),
                 "tests": sum(1 for e in self.tests.values() if e.topic == c["id"]),
                 "calc": sum(1 for e in self.calc.values() if e.topic == c["id"]),
                 "graphs": sum(1 for e in self.graphs.values() if e.topic == c["id"]),
                 "problems": sum(1 for t in self.tasks.values() if t["topic"] == c["id"])} for c in self.cards.values()]

    def card(self, topic_id: str) -> dict[str, Any] | None:
        c = self.cards.get(topic_id)
        if c is None:
            return None
        ids = list(self.cards)
        i = ids.index(topic_id)
        topic = next((t for t in self.topics() if t["id"] == topic_id), {})
        return {**c, "program_items_ka": topic.get("items_ka", []), "prev": ids[i - 1] if i else None,
                "next": ids[i + 1] if i + 1 < len(ids) else None,
                "drill": sum(1 for e in self.drill.values() if e.topic == topic_id),
                "tests": sum(1 for e in self.tests.values() if e.topic == topic_id),
                "calc": sum(1 for e in self.calc.values() if e.topic == topic_id),
                "graphs": sum(1 for e in self.graphs.values() if e.topic == topic_id),
                "problems": [{"id": t["id"], "title_ka": t["title_ka"], "points": t["points"]} for t in self.tasks.values() if t["topic"] == topic_id],
                "note_ka": self.cards_note_ka}

    def topics(self) -> list[dict[str, Any]]:
        return list(self.program.get("topics", []))

    def overview(self) -> dict[str, Any]:
        f = self.exam_format
        topics = self.topics()
        return {
            "year": self.program.get("year"), "source": self.program.get("source"),
            "skills": [{"n": s["n"], "name_ka": s["name_ka"]} for s in self.program.get("skills", [])],
            "counts": {"topics": len(topics), "items": sum(len(t["items_ka"]) for t in topics), "cards": len(self.cards),
                       "formulas": sum(len(c["formulas"]) for c in self.cards.values()),
                       "quantities": sum(len(c["quantities"]) for c in self.cards.values()),
                       "terms": sum(len(c["terms"]) for c in self.cards.values()), "drill": len(self.drill),
                       "tests": len(self.tests), "calc": len(self.calc), "matching": len(self.matching), "graphs": len(self.graphs),
                       "problems": len(self.tasks)},
            "topics": [{"id": t["id"], "n": t["n"], "name_ka": t["name_ka"], "items": len(t["items_ka"])} for t in topics],
            "exam": {"total_points": f.get("total_points"), "minutes": f.get("minutes"), "items": f.get("items"), "pass_ka": f.get("pass_ka"),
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
                hits.append((t_score, {"kind": "ph_topic", "id": t["id"], "title": t["name_ka"],
                                       "subtitle": f"საკითხი {t['n']} · {len(t['items_ka'])} ქვესაკითხი",
                                       "route": f"/ph/cards/{t['id']}" if t["id"] in self.cards else f"/ph/program#{t['id']}"}))
            for i, item in enumerate(t["items_ka"]):
                i_score = score(item)
                if i_score >= 0.99:
                    hits.append((i_score * 0.9, {"kind": "ph_item", "id": f"{t['id']}-{i + 1}", "title": _short(item),
                                                 "subtitle": t["name_ka"], "route": f"/ph/program#{t['id']}"}))
        for c in self.cards.values():
            for t in c["terms"]:
                s = score(t["term_ka"])
                if s >= 0.99:
                    hits.append((s * 0.95, {"kind": "ph_term", "id": f"{c['id']}:{t['term_ka']}", "title": t["term_ka"],
                                            "subtitle": f"{c['name_ka']} · {_short(t['def_ka'], 80)}", "route": f"/ph/cards/{c['id']}#terms"}))
            for f in c["formulas"]:
                s = score(f["what_ka"])
                if s >= 0.99:
                    hits.append((s * 0.92, {"kind": "ph_formula", "id": f"{c['id']}:{f['tex']}", "title": f["what_ka"],
                                            "subtitle": c["name_ka"], "latex": f["tex"], "route": f"/ph/cards/{c['id']}#formulas"}))
        for t in self.tasks.values():
            s = score(t["title_ka"])
            if s >= 0.99:
                hits.append((s * 0.9, {"kind": "ph_problem", "id": t["id"], "title": t["title_ka"],
                                       "subtitle": f"ამოცანა {pp.position_name(t['points'])} · {t['points']} ქულა", "route": f"/ph/problems/{t['id']}"}))
        for t in self.exam_format.get("tasks", []):
            t_score = max(score(t["name_ka"]), score(t["type_ka"]))
            if t_score >= 0.7:
                hits.append((t_score * 0.85, {"kind": "ph_task", "id": t["id"], "title": f"{t['numbers']}. {t['name_ka']}",
                                              "subtitle": f"გამოცდის დავალება · {t['points']} ქულა", "route": "/ph/exam-format"}))
        hits.sort(key=lambda x: -x[0])
        return [h for _, h in hits[:limit]]


def _read(path: Path, problems: list[str]) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"physics/{path.name}: file not found")
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"physics/{path.name}: invalid JSON ({exc})")
        return {}
    return data if isinstance(data, dict) else {}


def load_physics(content_dir: Path) -> PhysicsLibrary:
    problems: list[str] = []
    folder = content_dir / "physics"
    program = _read(folder / "program.json", problems)
    fmt = _read(folder / "exam_format.json", problems)
    lib = PhysicsLibrary(program=program, exam_format=fmt, problems=problems)
    if program:
        _load_cards(lib, folder, problems)
        _load_questions(lib, folder, problems)
        _load_matching(lib, folder, problems)
        data = _read(folder / "problems.json", problems)
        if data:
            lib.tasks, bad = pp.check(data, set(lib.cards))
            lib.tasks_note_ka = data.get("note_ka", "")
            problems.extend(bad)
    lib.calc = build_calc()
    lib.graphs = build_graphs()
    if program:
        if not str((program.get("source") or {}).get("url", "")).startswith("https://"):
            problems.append("physics/program.json: the official source URL is required")
        topics = program.get("topics", [])
        if not topics or [t.get("n") for t in topics] != list(range(1, len(topics) + 1)):
            problems.append("physics/program.json: topics must be numbered 1…n")
        seen: set[str] = set()
        for t in topics:
            if (not t.get("id") or t["id"] in seen or not _ka(t.get("name_ka")) or not t.get("items_ka")
                    or not all(_ka(i) for i in t["items_ka"])):
                problems.append(f"physics/program.json: topic '{t.get('id')}' needs a unique id, a Georgian name and items")
            seen.add(t.get("id"))
        skills = program.get("skills", [])
        if not skills or not all(_ka(s.get("name_ka")) and s.get("items_ka") for s in skills):
            problems.append("physics/program.json: the list of skills is required")
    if fmt:
        tasks = fmt.get("tasks", [])
        if [t.get("n") for t in tasks] != list(range(1, len(tasks) + 1)):
            problems.append("physics/exam_format.json: tasks must be numbered 1…n")
        if sum(t.get("points", 0) for t in tasks) != fmt.get("total_points"):
            problems.append("physics/exam_format.json: task points must add up to total_points")
        if sum(t.get("items", 0) for t in tasks) != fmt.get("items"):
            problems.append("physics/exam_format.json: task items must add up to items")
        for t in tasks:
            parts = t.get("parts")
            if parts and sum(p.get("points", 0) for p in parts) != t.get("points"):
                problems.append(f"physics/exam_format.json: the parts of task '{t.get('id')}' must add up to its points")
            if not all(_ka(t.get(k)) for k in ("name_ka", "description_ka", "checks_ka", "scoring_ka")):
                problems.append(f"physics/exam_format.json: task '{t.get('id')}' needs Georgian name, description, checks, scoring")
        if not fmt.get("sources") or not all(str(s.get("url", "")).startswith("https://") for s in fmt["sources"]):
            problems.append("physics/exam_format.json: sources with URLs are required")
    return lib


def _load_cards(lib: PhysicsLibrary, folder: Path, problems: list[str]) -> None:
    data = _read(folder / "cards.json", problems)
    if not data:
        return
    lib.cards_note_ka = data.get("note_ka", "")
    topics = {t["id"]: t for t in lib.topics()}
    if [c.get("id") for c in data.get("cards", [])] != list(topics):
        problems.append("physics/cards.json: needs one card per program topic, in program order")
    for c in data.get("cards", []):
        t = topics.get(c.get("id"))
        if t is None:
            continue
        ok = (_ka(c.get("overview_ka")) and c.get("facts_ka") and all(_ka(f) for f in c["facts_ka"]) and c.get("formulas") and c.get("terms")
              and c.get("quantities") and all(f.get("tex") and _ka(f.get("what_ka")) for f in c["formulas"])
              and all(q.get("sym") and _ka(q.get("name_ka")) and q.get("unit_ka") for q in c["quantities"])
              and all(_ka(x.get("term_ka")) and _ka(x.get("def_ka")) for x in c["terms"])
              and all(k.get("value") and _ka(k.get("what_ka")) for k in c.get("constants", []))
              and all(s.count("$") % 2 == 0 for s in [c["overview_ka"], *c["facts_ka"], *(x["def_ka"] for x in c["terms"])]))
        if not ok:
            problems.append(f"physics/cards.json: card '{c['id']}' needs an overview, statements, formulas, quantities and terms")
            continue
        lib.cards[c["id"]] = {**c, "constants": c.get("constants", []), "n": t["n"], "name_ka": t["name_ka"]}
    try:
        lib.drill = build_drill(list(lib.cards.values()))
    except ValueError as exc:
        problems.append(f"physics/cards.json: {exc}")


def _load_questions(lib: PhysicsLibrary, folder: Path, problems: list[str]) -> None:
    data = _read(folder / "questions.json", problems)
    if not data:
        return
    lib.tests_note_ka = data.get("note_ka", "")
    for sec in data.get("sections", []):
        tid = sec.get("id")
        if tid not in lib.cards:
            problems.append(f"physics/questions.json: unknown topic '{tid}'")
            continue
        for k, q in enumerate(sec.get("questions", [])):
            wrong = tuple(q.get("wrong", []))
            if not (_ka(q.get("q_ka")) and _ka(q.get("explain_ka")) and q.get("answer")) or len(wrong) != 4 or len({q["answer"], *wrong}) != 5:
                problems.append(f"physics/questions.json: question {tid}:{k + 1} needs a question, 1 answer and 4 different wrong options")
                continue
            eid = f"{tid}:q{k + 1}"
            lib.tests[eid] = Exercise(id=eid, topic=tid, q_en="", q_ka=q["q_ka"], answer=q["answer"], wrong=wrong, explain_ka=q["explain_ka"], kind="test")


def _load_matching(lib: PhysicsLibrary, folder: Path, problems: list[str]) -> None:
    data = _read(folder / "matching.json", problems)
    if not data:
        return
    lib.matching_note_ka = data.get("note_ka", "")
    lib.letters = list(data.get("letters", []))
    for t in data.get("tasks", []):
        tid = t.get("id")
        ok = (tid and tid not in lib.matching and t.get("topic") in lib.cards and _ka(t.get("title_ka")) and _ka(t.get("intro_ka"))
              and len(t.get("left", [])) == 6 and len(t.get("right", [])) == 6 and len(lib.letters) == 6
              and len(t.get("answer", [])) == 6 and all(isinstance(a, list) and set(a) <= set(lib.letters) for a in t["answer"])
              and len(t.get("explain_ka", [])) == 6)
        if not ok:
            problems.append(f"physics/matching.json: task '{tid}' needs six items, six options, an answer per item and explanations")
            continue
        lib.matching[tid] = t
