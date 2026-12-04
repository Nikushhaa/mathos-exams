"""English (stages e1–e8; e6 listening skipped): the official 2026 exam program, the test format, grammar,
vocabulary, reading, grammar cloze, dialogues, the essay and the exam simulation.

``content/english/program.json`` mirrors the NAEC "2026 წლის ერთიანი ეროვნული გამოცდის პროგრამა უცხოურ
ენებში" (level B1, skills, the grammar list for English); ``exam_format.json`` the test: 7 tasks, 55 items,
70 points, 2 h 30 min (NAEC 2026 maximum points and time; task structure and essay criteria from NAEC's
English preparation guide). Both cite their sources; ``load_english`` validates the sums.

``grammar.json`` (stage e2) has one topic per grammar group of the program, in the same order: rules in
Georgian with English examples, typical mistakes and multiple-choice exercises. It is written for the app
(not taken from the program or from exam papers) and says so in its ``note_ka``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.content.search import tokenize, tokens_match
from mathos.subjects.english_essay import EssayBank, load_essay
from mathos.subjects.english_reading import ReadingBank, load_reading
from mathos.subjects.english_use import UseBank, load_use
from mathos.subjects.english_vocab import Exercise, VocabBank, load_vocab

GrammarExercise = Exercise          # grammar items are ordinary multiple-choice exercises

# Build plan for the subject (shown in the app; status updated as stages ship).
PHASES: list[dict[str, str]] = [
    {"id": "e1", "name_ka": "საგნის ჩარჩო, ოფიციალური პროგრამა და გამოცდის ფორმატი", "status": "done"},
    {"id": "e2", "name_ka": "გრამატიკა: პროგრამის ყველა საკითხის წესი და სავარჯიშოები", "status": "done"},
    {"id": "e3", "name_ka": "ლექსიკა და სიტყვათწარმოება (მე-4 დავალება)", "status": "done"},
    {"id": "e4", "name_ka": "კითხვა: აბზაცების შესაბამისობა და არჩევითი კითხვები (მე-2, მე-3 დავალებები)", "status": "done"},
    {"id": "e5", "name_ka": "გრამატიკული ტექსტი და დიალოგი (მე-5, მე-6 დავალებები)", "status": "done"},
    {"id": "e6", "name_ka": "მოსმენა (1-ლი დავალება) — გამოტოვებულია: აპი ოფლაინია და ჩანაწერები არ აქვს", "status": "skipped"},
    {"id": "e7", "name_ka": "თხზულება: წერა, Fluency/Accuracy, სურვილისამებრ AI-შეფასება", "status": "done"},
    {"id": "e8", "name_ka": "გამოცდის სიმულაცია (მე-2–მე-7 დავალებები) და პროგრესი", "status": "done"},
]

_KA = re.compile(r"[ა-ჿ]")
MIN_EXERCISES = 8


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


@dataclass
class EnglishLibrary:
    program: dict[str, Any]
    exam_format: dict[str, Any]
    problems: list[str] = field(default_factory=list)
    grammar: dict[str, dict[str, Any]] = field(default_factory=dict)       # topic id → topic (program order)
    exercises: dict[str, GrammarExercise] = field(default_factory=dict)
    grammar_note_ka: str = ""
    vocab: VocabBank = field(default_factory=VocabBank)
    reading: ReadingBank = field(default_factory=ReadingBank)
    use: UseBank = field(default_factory=UseBank)
    essay: EssayBank = field(default_factory=EssayBank)

    def grammar_list(self) -> list[dict[str, Any]]:
        return [{"id": t["id"], "title_ka": t["title_ka"], "name_en": t.get("name_en", ""),
                 "rules": len(t["rules_ka"]), "exercises": len(t["exercises"])} for t in self.grammar.values()]

    def grammar_topic(self, topic_id: str) -> dict[str, Any] | None:
        t = self.grammar.get(topic_id)
        if t is None:
            return None
        ids = list(self.grammar)
        i = ids.index(topic_id)
        return {k: v for k, v in t.items() if k != "exercises"} | {
            "exercises": len(t["exercises"]), "note_ka": self.grammar_note_ka,
            "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None}

    def overview(self) -> dict[str, Any]:
        f = self.exam_format
        return {
            "year": self.program.get("year"), "level": self.program.get("level"),
            "source": self.program.get("source"),
            "counts": {"grammar_groups": len(self.program.get("grammar", [])),
                       "grammar_items": sum(len(g["items_ka"]) for g in self.program.get("grammar", [])),
                       "skills": len(self.program.get("skills", [])),
                       "grammar_topics": len(self.grammar), "grammar_exercises": len(self.exercises),
                       "vocab_themes": len(self.vocab.themes), "vocab_words": self.vocab.words(),
                       "vocab_exercises": len(self.vocab.exercises), "vocab_texts": len(self.vocab.texts),
                       "reading_texts": len(self.reading.texts),
                       "cloze_texts": len(self.use.cloze), "dialogues": len(self.use.dialogues),
                       "essay_prompts": len(self.essay.prompts)},
            "exam": {"total_points": f.get("total_points"), "minutes": f.get("minutes"), "items": f.get("items"),
                     "tasks": [{k: t[k] for k in ("n", "id", "skill_ka", "name_ka", "items", "points", "type")}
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
        for g in self.program.get("grammar", []):
            topic = self.grammar.get(g["id"])
            s = max(score(g["name_ka"]), score(g["name_en"]), score(" ".join(g["items_ka"])) * 0.8,
                    score(topic["title_ka"]) if topic else 0, score(" ".join(topic["rules_ka"])) * 0.6 if topic else 0)
            if s >= 0.6:
                hits.append((s, {"kind": "en_grammar", "id": g["id"], "title": f"{g['name_ka']} — {g['name_en']}",
                                 "subtitle": "გრამატიკა · " + "; ".join(g["items_ka"])[:90],
                                 "route": f"/en/grammar/{g['id']}" if topic else f"/en/program#{g['id']}"}))
        for t in self.exam_format.get("tasks", []):
            s = max(score(t["name_ka"]), score(t["skill_ka"]))
            if s >= 0.7:
                hits.append((s * 0.9, {"kind": "en_task", "id": t["id"], "title": f"{t['n']}. {t['name_ka']}",
                                       "subtitle": f"გამოცდის დავალება · {t['points']} ქულა", "route": "/en/exam-format"}))
        for th in self.vocab.themes.values():
            s = max(score(th["title_ka"]), score(th["title_en"]))
            if s >= 0.7:
                hits.append((s * 0.95, {"kind": "en_vocab", "id": th["id"], "title": f"{th['title_ka']} — {th['title_en']}",
                                        "subtitle": f"ლექსიკა · {len(th['words'])} სიტყვა", "route": f"/en/vocabulary/{th['id']}"}))
            for w in th["words"]:
                s = max(score(w["en"]), score(w["ka"]) * 0.9)
                if s >= 0.99:
                    hits.append((s * 0.85, {"kind": "en_word", "id": f"{th['id']}:{w['en']}", "title": f"{w['en']} — {w['ka']}",
                                            "subtitle": f"ლექსიკა · {th['title_ka']}", "route": f"/en/vocabulary/{th['id']}"}))
        for t in self.reading.texts.values():
            s = max(score(t["title_en"]), score(t["topic_ka"]))
            if s >= 0.7:
                hits.append((s * 0.9, {"kind": "en_reading", "id": t["id"], "title": t["title_en"],
                                       "subtitle": f"კითხვა · {'მე-2' if t['task'] == 'matching' else 'მე-3'} დავალება · {t['topic_ka']}",
                                       "route": f"/en/reading/{t['id']}"}))
        for pr in self.essay.prompts.values():
            s = max(score(pr["topic_ka"]), score(pr["prompt_en"]) * 0.9)
            if s >= 0.7:
                hits.append((s * 0.85, {"kind": "en_essay", "id": pr["id"], "title": pr["prompt_en"],
                                        "subtitle": f"თხზულების თემა · {pr['topic_ka']}", "route": "/en/essay"}))
        for kind, items in (("cloze", self.use.cloze), ("dialogue", self.use.dialogues)):
            for t in items.values():
                s = max(score(t["title_en"]), score(t["topic_ka"]))
                if s >= 0.7:
                    hits.append((s * 0.9, {"kind": f"en_{kind}", "id": t["id"], "title": t["title_en"],
                                           "subtitle": ("გრამატიკული ტექსტი · მე-5" if kind == "cloze" else "დიალოგი · მე-6")
                                           + f" დავალება · {t['topic_ka']}", "route": f"/en/use/{t['id']}"}))
        hits.sort(key=lambda x: -x[0])
        return [h for _, h in hits[:limit]]


def _read(path: Path, problems: list[str]) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"english/{path.name}: file not found")
        return {}
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"english/{path.name}: invalid JSON ({exc})")
        return {}
    return data if isinstance(data, dict) else {}


def load_english(content_dir: Path) -> EnglishLibrary:
    problems: list[str] = []
    folder = content_dir / "english"
    program = _read(folder / "program.json", problems)
    fmt = _read(folder / "exam_format.json", problems)
    lib = EnglishLibrary(program=program, exam_format=fmt, problems=problems)
    if program:
        if not str((program.get("source") or {}).get("url", "")).startswith("https://"):
            problems.append("english/program.json: the official source URL is required")
        if program.get("level") != "B1":
            problems.append("english/program.json: the program's level is B1")
        seen: set[str] = set()
        for g in program.get("grammar", []):
            if not g.get("id") or g["id"] in seen or not _ka(g.get("name_ka")) or not g.get("name_en") or not g.get("items_ka"):
                problems.append(f"english/program.json: grammar group '{g.get('id')}' needs a unique id, names and items")
            seen.add(g.get("id"))
        for s in program.get("skills", []):
            if not _ka(s.get("name_ka")) or not s.get("items_ka") or not all(_ka(i) for i in s["items_ka"]):
                problems.append(f"english/program.json: skill '{s.get('id')}' needs a Georgian name and items")
    if fmt:
        tasks = fmt.get("tasks", [])
        if [t.get("n") for t in tasks] != list(range(1, len(tasks) + 1)):
            problems.append("english/exam_format.json: tasks must be numbered 1…n")
        if sum(t.get("points", 0) for t in tasks) != fmt.get("total_points"):
            problems.append("english/exam_format.json: task points must add up to total_points")
        if sum(t.get("items", 0) for t in tasks) != fmt.get("items"):
            problems.append("english/exam_format.json: task items must add up to items")
        essay = fmt.get("essay", {})
        crit_max = sum(c.get("max", 0) for c in essay.get("criteria", []))
        essay_task = next((t for t in tasks if t.get("id") == "essay"), None)
        if not essay_task or crit_max != essay_task.get("points"):
            problems.append("english/exam_format.json: essay criteria must add up to the essay's points")
        if not all(str(s.get("url", "")).startswith("https://") for s in fmt.get("sources", [])) or not fmt.get("sources"):
            problems.append("english/exam_format.json: sources with URLs are required")
    _load_grammar(lib, folder / "grammar.json", [g.get("id") for g in program.get("grammar", [])])
    lib.vocab = load_vocab(folder, problems)
    lib.reading = load_reading(folder, problems)
    lib.use = load_use(folder, problems, set(lib.grammar))
    lib.essay = load_essay(folder, problems)
    return lib


def _load_grammar(lib: EnglishLibrary, path: Path, program_ids: list[Any]) -> None:
    problems = lib.problems
    data = _read(path, problems)
    if not data:
        return
    lib.grammar_note_ka = data.get("note_ka", "")
    if not _ka(lib.grammar_note_ka):
        problems.append("english/grammar.json: note_ka (who wrote the material) is required")
    topics = data.get("topics", [])
    if [t.get("id") for t in topics] != program_ids:
        problems.append("english/grammar.json: topics must match the program's grammar groups, in order")
    names = {g["id"]: g.get("name_en", "") for g in lib.program.get("grammar", [])}
    for t in topics:
        tid = t.get("id")
        where = f"english/grammar.json: topic '{tid}'"
        if not _ka(t.get("title_ka")) or not t.get("rules_ka") or not all(_ka(r) for r in t["rules_ka"]):
            problems.append(f"{where} needs a Georgian title and rules")
        for e in t.get("examples", []):
            if not e.get("en") or (e.get("note_ka") and not _ka(e["note_ka"])):
                problems.append(f"{where}: an example needs English text (and a Georgian note if any)")
        for m in t.get("mistakes", []):
            if not m.get("wrong_en") or not m.get("right_en") or m["wrong_en"] == m["right_en"]:
                problems.append(f"{where}: a mistake needs different wrong and right forms")
        exs = t.get("exercises", [])
        if len(exs) < MIN_EXERCISES:
            problems.append(f"{where} needs at least {MIN_EXERCISES} exercises")
        seen_q: set[tuple[str, str]] = set()
        for n, e in enumerate(exs, 1):
            opts = [e.get("answer"), *e.get("wrong", [])]
            bad = (not e.get("q_en") or (e["q_en"], e.get("answer")) in seen_q or not 2 <= len(e.get("wrong", [])) <= 3
                   or not all(isinstance(o, str) and o.strip() for o in opts) or len(set(opts)) != len(opts)
                   or ("___" not in e["q_en"] and not e["q_en"].rstrip().endswith(("?", ":"))) or not _ka(e.get("explain_ka")))
            if bad:
                problems.append(f"{where}: exercise {n} is incomplete (question, 1 answer + 2–3 different wrong "
                                "options, Georgian explanation)")
                continue
            seen_q.add((e["q_en"], e["answer"]))
            ex = GrammarExercise(id=f"{tid}-{n:02d}", topic=tid, q_en=e["q_en"], answer=e["answer"],
                                 wrong=tuple(e["wrong"]), explain_ka=e["explain_ka"])
            lib.exercises[ex.id] = ex
        lib.grammar[tid] = {**t, "name_en": names.get(tid, "")}
