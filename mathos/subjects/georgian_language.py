"""Georgian stage 4: the language part of the program — rules and exercises.

``content/georgian/language/<section>.json`` holds one topic per item of the official program list
(lexicology 8, stylistics 6, morphology 12, syntax 11, punctuation 2 = 39). A topic has:

* ``rules_ka`` — the rule, short paragraphs;
* ``examples`` — ``{text_ka, note_ka?}``;
* ``mistakes`` (optional) — typical errors ``{wrong_ka, right_ka}``;
* ``exercises`` — ``{q_ka, answer_ka, wrong_ka[1–3], explain_ka}``; they become practice questions
  (family ``lang``, id ``lang:<topic>.<n>``) so the same practice engine, history and "my mistakes" work.

The validator requires a topic for every program item and well-formed exercises.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.subjects.georgian_quiz import Question

SECTION_ORDER = ("lexicology", "stylistics", "morphology", "syntax", "punctuation")


@dataclass
class LanguageContent:
    topics: dict[str, dict[str, Any]] = field(default_factory=dict)     # "morphology-6" → topic
    questions: list[Question] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def _ka(text: Any) -> bool:
    return isinstance(text, str) and any("ა" <= ch <= "ჰ" for ch in text)


def load_language(folder: Path, program: dict[str, Any]) -> LanguageContent:
    out = LanguageContent()
    p = out.problems
    sections = {s["id"]: s for s in program.get("language", [])}
    for sid, sec in sections.items():
        path = folder / "language" / f"{sid}.json"
        where = f"georgian/language/{sid}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            p.append(f"{where}: file not found")
            continue
        except (OSError, json.JSONDecodeError) as exc:
            p.append(f"{where}: invalid JSON ({exc})")
            continue
        items = sec.get("items_ka", [])
        seen: set[int] = set()
        for topic in data.get("topics", []):
            n = topic.get("item")
            tid = f"{sid}-{n}"
            tw = f"{where}[{tid}]"
            if not isinstance(n, int) or not 1 <= n <= len(items) or n in seen or topic.get("id") != tid:
                p.append(f"{tw}: 'item' must be a program item number 1…{len(items)} (once) and id '{sid}-<item>'")
                continue
            seen.add(n)
            if not _ka(topic.get("title_ka")) or not topic.get("rules_ka") or not all(_ka(r) for r in topic["rules_ka"]):
                p.append(f"{tw}: a Georgian title and rules are required")
            if not all(_ka(e.get("text_ka")) for e in topic.get("examples", [])):
                p.append(f"{tw}: every example needs text_ka")
            exercises = topic.get("exercises", [])
            if len(exercises) < 3:
                p.append(f"{tw}: at least three exercises are required")
            for i, ex in enumerate(exercises, 1):
                wrong = ex.get("wrong_ka")
                options = [ex.get("answer_ka"), *(wrong or [])]
                if not isinstance(wrong, list) or not 1 <= len(wrong) <= 3 \
                        or not all(isinstance(o, str) and o.strip() for o in options) or len(set(options)) != len(options):
                    p.append(f"{tw}: exercise {i} needs one answer and 1–3 different wrong answers")
                    continue
                if not _ka(ex.get("q_ka")) or not _ka(ex.get("explain_ka")):
                    p.append(f"{tw}: exercise {i} needs a Georgian question and explanation")
                    continue
                out.questions.append(Question(id=f"lang:{tid}.{i}", family="lang", topic="language", q_ka=ex["q_ka"],
                                              answer_ka=ex["answer_ka"], wrong_ka=list(wrong), explain_ka=ex["explain_ka"],
                                              lang_topic=tid, section=sid))
            out.topics[tid] = {**topic, "section": sid, "section_name_ka": sec.get("name_ka"),
                               "program_item_ka": items[n - 1], "exercise_count": len(exercises)}
        for n in range(1, len(items) + 1):
            if n not in seen:
                p.append(f"{where}: topic for program item {n} („{items[n - 1][:40]}“) is missing")
    return out
