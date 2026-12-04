"""History: the official 2026 exam program and the test format (stage h1), topic cards (h2), chronology/persons
practice generated from the cards (h3), hand-written closed questions per topic (h4) and the historical-map task
(h5: ``maps.json`` + ``maps/*.svg`` — schematic maps drawn for the app on Natural Earth coastlines, six closed
questions each, like exam task 36).

``content/history/program.json`` mirrors NAEC's "2026 წლის ერთიანი ეროვნული საგამოცდო პროგრამა ისტორიაში" — eleven
exam topics, each with the detailed list of items (text as in the document). ``exam_format.json`` describes the
test: 60 points, 2 h 40 min (NAEC 2026 table of maximum points and time); the four task types and their points
come from NAEC's 2025 preparation guide and the July 2025 test (35 closed tasks, a historical map with six
questions, the analysis of an event — 5 points — and a written source — 14 points). ``load_history`` checks the
sums and the sources.

``cards.json`` (overview, key facts, dates, persons, terms per topic) and ``questions.json`` (closed A–D questions)
are written for the app from standard textbook facts; nothing is copied from NAEC tests. The chronology bank is
generated deterministically from the cards (stable ids, so progress survives restarts): date → event, event → date,
"which came first", the right order of three events, person ↔ role and term ↔ definition. Distractor dates never
overlap the right one (ranges and approximate dates get a margin), so every question has exactly one right answer.
"""

from __future__ import annotations

import itertools
import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.content.search import tokenize, tokens_match
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.history_open import check_events, check_sources

PHASES: list[dict[str, str]] = [
    {"id": "h1", "name_ka": "საგნის ჩარჩო, ოფიციალური პროგრამა და გამოცდის ფორმატი", "status": "done"},
    {"id": "h2", "name_ka": "საკითხების ბარათები: მთავარი ფაქტები, თარიღები, პირები და ტერმინები", "status": "done"},
    {"id": "h3", "name_ka": "ქრონოლოგია და პირები: თარიღების და თანმიმდევრობის ვარჯიში", "status": "done"},
    {"id": "h4", "name_ka": "დახურული დავალებები (1–35) საკითხების მიხედვით", "status": "done"},
    {"id": "h5", "name_ka": "ისტორიული რუკის ანალიზი (36)", "status": "done"},
    {"id": "h6", "name_ka": "ისტორიული მოვლენის ანალიზი და შეფასება (37)", "status": "done"},
    {"id": "h7", "name_ka": "წერილობითი წყაროს ანალიზი (38)", "status": "done"},
    {"id": "h8", "name_ka": "გამოცდის სიმულაცია და პროგრესი", "status": "done"},
]

_KA = re.compile(r"[ა-ჿ]")


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


@dataclass
class HistoryLibrary:
    program: dict[str, Any]
    exam_format: dict[str, Any]
    problems: list[str] = field(default_factory=list)
    cards: dict[str, dict[str, Any]] = field(default_factory=dict)        # section id → card (with n, name_ka)
    cards_note_ka: str = ""
    questions_note_ka: str = ""
    chrono: dict[str, Exercise] = field(default_factory=dict)            # generated (h3)
    tests: dict[str, Exercise] = field(default_factory=dict)             # hand-written closed questions (h4)
    maps: dict[str, dict[str, Any]] = field(default_factory=dict)        # map task (h5), with "svg_text" and fixed options
    maps_note_ka: str = ""
    events: dict[str, dict[str, Any]] = field(default_factory=dict)      # task 37 (h6)
    events_note_ka: str = ""
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)     # task 38 (h7)
    sources_note_ka: str = ""

    def map_public(self, map_id: str) -> dict[str, Any] | None:
        m = self.maps.get(map_id)
        if m is None:
            return None
        sec = self.cards.get(m["section"]) or {}
        return {"id": m["id"], "title_ka": m["title_ka"], "section": m["section"], "section_name_ka": sec.get("name_ka", ""),
                "svg": m["svg_text"], "width": m["width"], "height": m["height"],
                "questions": [{"n": i + 1, "q_ka": q["q_ka"], "options": q["options"]} for i, q in enumerate(m["questions"])]}

    @property
    def topics(self) -> dict[str, dict[str, Any]]:
        return {c["id"]: {"title_ka": c["name_ka"], "name_en": f"საკითხი {c['n']}", "route": f"/hi/cards/{c['id']}"}
                for c in self.cards.values()}

    def card_list(self) -> list[dict[str, Any]]:
        return [{"id": c["id"], "n": c["n"], "name_ka": c["name_ka"], "facts": len(c["facts_ka"]), "dates": len(c["dates"]),
                 "persons": len(c["persons"]), "terms": len(c["terms"]),
                 "chrono": sum(1 for e in self.chrono.values() if e.topic == c["id"]),
                 "tests": sum(1 for e in self.tests.values() if e.topic == c["id"])} for c in self.cards.values()]

    def card(self, section_id: str) -> dict[str, Any] | None:
        c = self.cards.get(section_id)
        if c is None:
            return None
        ids = list(self.cards)
        i = ids.index(section_id)
        program = next((s for s in self.program.get("sections", []) if s["id"] == section_id), {})
        dates = sorted(c["dates"], key=lambda d: d["year"])
        return {**c, "dates": dates, "program_items_ka": program.get("items_ka", []),
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None,
                "chrono": sum(1 for e in self.chrono.values() if e.topic == section_id),
                "tests": sum(1 for e in self.tests.values() if e.topic == section_id), "note_ka": self.cards_note_ka}

    def overview(self) -> dict[str, Any]:
        f = self.exam_format
        sections = self.program.get("sections", [])
        return {
            "year": self.program.get("year"), "source": self.program.get("source"),
            "counts": {"sections": len(sections), "items": sum(len(s["items_ka"]) for s in sections),
                       "cards": len(self.cards), "dates": sum(len(c["dates"]) for c in self.cards.values()),
                       "persons": sum(len(c["persons"]) for c in self.cards.values()),
                       "terms": sum(len(c["terms"]) for c in self.cards.values()),
                       "chrono": len(self.chrono), "tests": len(self.tests), "maps": len(self.maps),
                       "events": len(self.events), "sources": len(self.sources)},
            "sections": [{"id": s["id"], "n": s["n"], "name_ka": s["name_ka"], "items": len(s["items_ka"])} for s in sections],
            "exam": {"total_points": f.get("total_points"), "minutes": f.get("minutes"), "items": f.get("items"),
                     "pass_ka": f.get("pass_ka"),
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
        for s in self.program.get("sections", []):
            s_score = score(s["name_ka"])
            if s_score >= 0.7:
                hits.append((s_score, {"kind": "hi_section", "id": s["id"], "title": f"{s['n']}. {s['name_ka']}",
                                       "subtitle": f"საგამოცდო საკითხი · {len(s['items_ka'])} ქვესაკითხი",
                                       "route": f"/hi/program#{s['id']}"}))
            for i, item in enumerate(s["items_ka"]):
                i_score = score(item)
                if i_score >= 0.99:
                    hits.append((i_score * 0.9, {"kind": "hi_item", "id": f"{s['id']}-{i + 1}", "title": _short(item),
                                                 "subtitle": f"{s['n']}. {s['name_ka']}", "route": f"/hi/program#{s['id']}"}))
        for c in self.cards.values():
            route = f"/hi/cards/{c['id']}"
            sub = f"{c['n']}. {c['name_ka']}"
            for p in c["persons"]:
                p_score = score(p["name_ka"])
                if p_score >= 0.99:
                    hits.append((p_score * 1.05, {"kind": "hi_person", "id": f"{c['id']}:{p['name_ka']}", "title": p["name_ka"],
                                                  "subtitle": f"{p['about_ka']} · {sub}", "route": route + "#persons"}))
            for t in c["terms"]:
                t_score = score(t["term_ka"])
                if t_score >= 0.99:
                    hits.append((t_score * 1.05, {"kind": "hi_term", "id": f"{c['id']}:{t['term_ka']}", "title": t["term_ka"],
                                                  "subtitle": f"{_short(t['def_ka'], 90)} · {sub}", "route": route + "#terms"}))
            for d in c["dates"]:
                d_score = max(score(d["event_ka"]), score(d["when_ka"]))
                if d_score >= 0.99:
                    hits.append((d_score * 0.95, {"kind": "hi_date", "id": f"{c['id']}:{d['when_ka']}", "title": d["event_ka"],
                                                  "subtitle": f"{d['when_ka']} · {sub}", "route": route + "#dates"}))
        for e in self.events.values():
            e_score = score(e["event_ka"])
            if e_score >= 0.7:
                hits.append((e_score * 0.95, {"kind": "hi_event", "id": e["id"], "title": e["event_ka"],
                                              "subtitle": "მოვლენის ანალიზი (37-ე დავალება)", "route": f"/hi/event/{e['id']}"}))
        for src in self.sources.values():
            s_score = max(score(src["title_ka"]), score(src["author_ka"]))
            if s_score >= 0.7:
                hits.append((s_score, {"kind": "hi_source", "id": src["id"], "title": src["title_ka"],
                                       "subtitle": f"{src['author_ka']} · წყაროს ანალიზი (38-ე დავალება)", "route": f"/hi/source/{src['id']}"}))
        for m in self.maps.values():
            m_score = score(m["title_ka"])
            if m_score >= 0.7:
                hits.append((m_score, {"kind": "hi_map", "id": m["id"], "title": m["title_ka"],
                                       "subtitle": "ისტორიული რუკა · 6 კითხვა", "route": f"/hi/map/{m['id']}"}))
        for t in self.exam_format.get("tasks", []):
            t_score = max(score(t["name_ka"]), score(t["type_ka"]))
            if t_score >= 0.7:
                hits.append((t_score * 0.85, {"kind": "hi_task", "id": t["id"], "title": f"{t['numbers']}. {t['name_ka']}",
                                              "subtitle": f"გამოცდის დავალება · {t['points']} ქულა", "route": "/hi/exam-format"}))
        hits.sort(key=lambda x: -x[0])
        return [h for _, h in hits[:limit]]


# ====================================================================== chronology bank (h3)
_RANGE = re.compile(r"(\d+)\s*[–-]\s*(\d+)")
APPROX_MARGIN = 100           # years added around an approximate date before comparing
ORDER_GAP_APPROX = 300        # "which came first" / ordering: minimum distance when a date is approximate
EARLY_PER_SECTION = 4
ORDER_PER_SECTION = 4


def date_span(d: dict[str, Any]) -> tuple[float, float]:
    """The years a date entry covers: "1914–1918 წწ." → (1914, 1918); "ძვ.წ. 431–404" → (-431, -404); approximate
    dates (a century, "IV–III სს. მიჯნა") get ±APPROX_MARGIN."""
    start = float(int(d["year"]) if float(d["year"]).is_integer() else int(d["year"] // 1))
    end = start
    m = _RANGE.search(d["when_ka"])
    if m and not d.get("approx"):
        a, b = int(m.group(1)), int(m.group(2))
        if d["year"] < 0:                     # BC: "431–404" means -431 … -404
            end = float(-b)
        else:
            if b < 100 and a >= 100:           # "1939–40" style (not used, but safe)
                b = a // 100 * 100 + b
            end = float(b)
    if d.get("approx"):
        return start - APPROX_MARGIN, start + APPROX_MARGIN
    return min(start, end), max(start, end)


def dates_clash(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True when two date entries could be confused — the same text, the same year ("1918 წ." and "1918 წ. 26 მაისი"),
    or overlapping spans (a range or an approximate date involved)."""
    if a["when_ka"] == b["when_ka"]:
        return True
    (a0, a1), (b0, b1) = date_span(a), date_span(b)
    return a0 <= b1 and b0 <= a1


def _well_apart(ds: list[dict[str, Any]]) -> bool:
    for i, a in enumerate(ds):
        for b in ds[i + 1:]:
            if dates_clash(a, b):
                return False
            gap = abs(a["year"] - b["year"])
            if (a.get("approx") or b.get("approx")) and gap < ORDER_GAP_APPROX:
                return False
    return True


def _pool(cards: list[dict[str, Any]], i: int, key: str) -> list[tuple[int, dict[str, Any]]]:
    """Items of section i first, then the neighbouring sections (for distractors when a topic has few)."""
    order = sorted(range(len(cards)), key=lambda j: (abs(j - i), j))
    return [(j, x) for j in order for x in cards[j][key]]


def _pick(rng: random.Random, candidates: list[str], answer: str, n: int = 3) -> list[str]:
    seen, out = {answer}, []
    for c in candidates:                       # candidates come nearest-first; shuffle within the first block
        if c not in seen:
            seen.add(c)
            out.append(c)
    head = out[: max(n, 6)]
    rng.shuffle(head)
    return head[:n]


def _dot(text: str) -> str:
    return text if text.endswith((".", "!", "?", "“")) else text + "."


def build_chronology(cards: list[dict[str, Any]]) -> dict[str, Exercise]:
    bank: dict[str, Exercise] = {}

    def add(e: Exercise) -> None:
        if len(e.wrong) == 3 and len({e.answer, *e.wrong}) == 4:
            bank[e.id] = e

    for i, c in enumerate(cards):
        sid = c["id"]
        rng = random.Random(f"hi-chrono:{sid}")
        near_dates = _pool(cards, i, "dates")
        for k, d in enumerate(c["dates"]):
            others = [x for _, x in near_dates if not dates_clash(x, d) and x["event_ka"] != d["event_ka"]]
            add(Exercise(id=f"{sid}:d2e:{k}", topic=sid, q_en="", q_ka=f"რა მოხდა — {d['when_ka']}?", answer=d["event_ka"],
                         wrong=tuple(_pick(rng, [x["event_ka"] for x in others], d["event_ka"])), kind="dates",
                         explain_ka=_dot(f"{d['when_ka']} — {d['event_ka']}")))
            # event → date: keep distractors in the same era, but never overlapping the right date
            wrong_when = [x["when_ka"] for x in sorted(others, key=lambda x: abs(x["year"] - d["year"]))]
            add(Exercise(id=f"{sid}:e2d:{k}", topic=sid, q_en="", q_ka=f"როდის მოხდა: {d['event_ka']}?", answer=d["when_ka"],
                         wrong=tuple(_pick(rng, wrong_when, d["when_ka"])), kind="dates",
                         explain_ka=_dot(f"{d['event_ka']} — {d['when_ka']}")))
        own = list(c["dates"])
        made, tries = 0, 0
        while made < EARLY_PER_SECTION and tries < 400 and len(own) >= 4:
            tries += 1
            four = rng.sample(own, 4)
            if not _well_apart(four):
                continue
            first = min(four, key=lambda x: x["year"])
            key = "|".join(sorted(x["when_ka"] for x in four))
            if any(e.id.startswith(f"{sid}:early:") and e.context_en == key for e in bank.values()):
                continue
            add(Exercise(id=f"{sid}:early:{made}", topic=sid, q_en="", q_ka="რომელი მოვლენა მოხდა ყველაზე ადრე?",
                         answer=first["event_ka"], wrong=tuple(x["event_ka"] for x in four if x is not first), kind="dates",
                         explain_ka=_dot("; ".join(f"{x['when_ka']} — {x['event_ka']}" for x in sorted(four, key=lambda x: x["year"]))),
                         context_en=key))
            made += 1
        made, tries = 0, 0
        while made < ORDER_PER_SECTION and tries < 400 and len(own) >= 3:
            tries += 1
            three = rng.sample(own, 3)
            if not _well_apart(three):
                continue
            right = sorted(three, key=lambda x: x["year"])
            key = "|".join(x["when_ka"] for x in right)
            if any(e.id.startswith(f"{sid}:order:") and e.context_en == key for e in bank.values()):
                continue
            letters = {id(x): "აბგ"[n] for n, x in enumerate(three)}
            perms = [p for p in itertools.permutations(three) if list(p) != right]
            rng.shuffle(perms)
            text = lambda seq: " → ".join(letters[id(x)] for x in seq)  # noqa: E731
            q = "დაალაგე ქრონოლოგიურად (ადრინდელიდან გვიანდელისკენ): " + "; ".join(
                f"{letters[id(x)]}) {x['event_ka']}" for x in three)
            add(Exercise(id=f"{sid}:order:{made}", topic=sid, q_en="", q_ka=q, answer=text(right),
                         wrong=tuple(text(p) for p in perms[:3]), kind="dates",
                         explain_ka=_dot("; ".join(f"{x['when_ka']} — {x['event_ka']}" for x in right)), context_en=key))
            made += 1
        near_people = _pool(cards, i, "persons")
        for k, p in enumerate(c["persons"]):
            abouts = [x["about_ka"] for _, x in near_people if x["name_ka"] != p["name_ka"]]
            names = [x["name_ka"] for _, x in near_people if x["about_ka"] != p["about_ka"]]
            add(Exercise(id=f"{sid}:p2a:{k}", topic=sid, q_en="", q_ka=f"ვინ იყო {p['name_ka']}?", answer=p["about_ka"],
                         wrong=tuple(_pick(rng, abouts, p["about_ka"])), kind="persons",
                         explain_ka=_dot(f"{p['name_ka']} — {p['about_ka']}")))
            add(Exercise(id=f"{sid}:a2p:{k}", topic=sid, q_en="", q_ka=f"ვის ეხება ეს აღწერა: „{p['about_ka']}“?", answer=p["name_ka"],
                         wrong=tuple(_pick(rng, names, p["name_ka"])), kind="persons",
                         explain_ka=_dot(f"{p['name_ka']} — {p['about_ka']}")))
        near_terms = _pool(cards, i, "terms")
        for k, t in enumerate(c["terms"]):
            defs = [x["def_ka"] for _, x in near_terms if x["term_ka"] != t["term_ka"]]
            terms = [x["term_ka"] for _, x in near_terms if x["def_ka"] != t["def_ka"] and x["term_ka"] != t["term_ka"]]
            add(Exercise(id=f"{sid}:t2d:{k}", topic=sid, q_en="", q_ka=f"რას ნიშნავს „{t['term_ka']}“?", answer=t["def_ka"],
                         wrong=tuple(_pick(rng, defs, t["def_ka"])), kind="terms",
                         explain_ka=_dot(f"{t['term_ka']} — {t['def_ka']}")))
            add(Exercise(id=f"{sid}:d2t:{k}", topic=sid, q_en="", q_ka=f"რომელი ტერმინი შეესაბამება განმარტებას: „{t['def_ka']}“?",
                         answer=t["term_ka"], wrong=tuple(_pick(rng, terms, t["term_ka"])), kind="terms",
                         explain_ka=_dot(f"{t['term_ka']} — {t['def_ka']}")))
    for e in bank.values():                      # context_en only served as a de-duplication key above
        object.__setattr__(e, "context_en", "")
    return bank


def _short(text: str, limit: int = 110) -> str:
    """Shorten at a comma, never in the middle of a name ("გიორგი III" must not become "გიორგი II")."""
    if len(text) <= limit:
        return text
    cut = text.rfind(", ", 0, limit)
    return (text[:cut] if cut > 40 else text[:limit].rsplit(" ", 1)[0]) + " …"


def _read(path: Path, problems: list[str]) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"history/{path.name}: file not found")
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"history/{path.name}: invalid JSON ({exc})")
        return {}
    return data if isinstance(data, dict) else {}


def load_history(content_dir: Path) -> HistoryLibrary:
    problems: list[str] = []
    folder = content_dir / "history"
    program = _read(folder / "program.json", problems)
    fmt = _read(folder / "exam_format.json", problems)
    lib = HistoryLibrary(program=program, exam_format=fmt, problems=problems)
    _load_cards(lib, folder, problems)
    _load_maps(lib, folder, problems)
    sections = set(lib.cards)
    events = _read(folder / "events.json", problems)
    if events:
        lib.events, more = check_events(events, sections)
        lib.events_note_ka = events.get("note_ka", "")
        problems.extend(more)
    sources = _read(folder / "sources.json", problems)
    if sources:
        lib.sources, more = check_sources(sources, sections)
        lib.sources_note_ka = sources.get("note_ka", "")
        problems.extend(more)
    if program:
        if not str((program.get("source") or {}).get("url", "")).startswith("https://"):
            problems.append("history/program.json: the official source URL is required")
        sections = program.get("sections", [])
        if [s.get("n") for s in sections] != list(range(1, len(sections) + 1)) or not sections:
            problems.append("history/program.json: sections must be numbered 1…n")
        seen: set[str] = set()
        for s in sections:
            if (not s.get("id") or s["id"] in seen or not _ka(s.get("name_ka")) or not s.get("items_ka")
                    or not all(_ka(i) for i in s["items_ka"])):
                problems.append(f"history/program.json: section '{s.get('id')}' needs a unique id, a Georgian name and items")
            seen.add(s.get("id"))
    if fmt:
        tasks = fmt.get("tasks", [])
        if [t.get("n") for t in tasks] != list(range(1, len(tasks) + 1)):
            problems.append("history/exam_format.json: tasks must be numbered 1…n")
        if sum(t.get("points", 0) for t in tasks) != fmt.get("total_points"):
            problems.append("history/exam_format.json: task points must add up to total_points")
        for t in tasks:
            parts = t.get("parts")
            if parts and sum(p.get("points", 0) for p in parts) != t.get("points"):
                problems.append(f"history/exam_format.json: the parts of task '{t.get('id')}' must add up to its points")
            if not all(_ka(t.get(k)) for k in ("name_ka", "description_ka", "checks_ka", "scoring_ka")):
                problems.append(f"history/exam_format.json: task '{t.get('id')}' needs Georgian name, description, checks, scoring")
        if not fmt.get("sources") or not all(str(s.get("url", "")).startswith("https://") for s in fmt["sources"]):
            problems.append("history/exam_format.json: sources with URLs are required")
    return lib


def _load_cards(lib: HistoryLibrary, folder: Path, problems: list[str]) -> None:
    cards = _read(folder / "cards.json", problems)
    questions = _read(folder / "questions.json", problems)
    names = {s["id"]: s for s in lib.program.get("sections", []) if s.get("id")}
    if cards:
        lib.cards_note_ka = cards.get("note_ka", "")
        ids = [c.get("id") for c in cards.get("sections", [])]
        if names and ids != list(names):
            problems.append("history/cards.json: needs one card per program section, in program order")
        for c in cards.get("sections", []):
            sec = names.get(c.get("id"))
            if sec is None:
                continue
            bad = (not _ka(c.get("overview_ka")) or not c.get("facts_ka") or not all(_ka(f) for f in c["facts_ka"])
                   or not c.get("dates") or not c.get("persons") or not c.get("terms"))
            for d in c.get("dates", []):
                if not (_ka(d.get("when_ka")) and _ka(d.get("event_ka")) and isinstance(d.get("year"), (int, float))):
                    bad = True
                elif ("ძვ.წ." in d["when_ka"]) != (d["year"] < 0):
                    problems.append(f"history/cards.json: '{c['id']}' date '{d['when_ka']}' has a year with the wrong era")
            for p in c.get("persons", []):
                bad = bad or not (_ka(p.get("name_ka")) and _ka(p.get("about_ka")))
            for t in c.get("terms", []):
                bad = bad or not (_ka(t.get("term_ka")) and _ka(t.get("def_ka")))
            if bad:
                problems.append(f"history/cards.json: card '{c['id']}' needs Georgian overview, facts, dates, persons and terms")
                continue
            lib.cards[c["id"]] = {**c, "n": sec["n"], "name_ka": sec["name_ka"]}
        lib.chrono = build_chronology(list(lib.cards.values()))
    if questions:
        lib.questions_note_ka = questions.get("note_ka", "")
        for sec in questions.get("sections", []):
            sid = sec.get("id")
            if sid not in lib.cards:
                problems.append(f"history/questions.json: unknown section '{sid}'")
                continue
            for k, q in enumerate(sec.get("questions", [])):
                wrong = tuple(q.get("wrong", []))
                if (not all(_ka(q.get(x)) for x in ("q_ka", "answer", "explain_ka")) or len(wrong) != 3
                        or len({q["answer"], *wrong}) != 4):
                    problems.append(f"history/questions.json: question {sid}:{k + 1} needs a question, 1 answer, 3 different wrong options")
                    continue
                lib.tests[f"{sid}:q{k + 1}"] = Exercise(id=f"{sid}:q{k + 1}", topic=sid, q_en="", q_ka=q["q_ka"], answer=q["answer"],
                                                        wrong=wrong, explain_ka=q["explain_ka"], kind="test")


def _load_maps(lib: HistoryLibrary, folder: Path, problems: list[str]) -> None:
    data = _read(folder / "maps.json", problems)
    if not data:
        return
    lib.maps_note_ka = data.get("note_ka", "")
    for m in data.get("maps", []):
        mid = m.get("id")
        where = f"history/maps.json: map '{mid}'"
        if not mid or mid in lib.maps:
            problems.append(f"{where}: needs a unique id")
            continue
        if m.get("section") not in lib.cards:
            problems.append(f"{where}: unknown section '{m.get('section')}'")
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
            if (not all(_ka(q.get(x)) for x in ("q_ka", "answer", "explain_ka")) or len(wrong) != 3
                    or len({q["answer"], *wrong}) != 4):
                bad = True
                break
            options = [q["answer"], *wrong]
            random.Random(f"hi-map:{mid}:{k}").shuffle(options)       # fixed order, like a printed test
            questions.append({**q, "options": options, "correct": options.index(q["answer"])})
        if bad:
            problems.append(f"{where}: needs a Georgian title and six questions with 1 answer and 3 different wrong options")
            continue
        lib.maps[mid] = {**m, "svg_text": svg, "questions": questions}
