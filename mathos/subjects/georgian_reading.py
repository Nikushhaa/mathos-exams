"""Georgian stage 6: reading comprehension (exam tasks 2–11 — ten questions on one text).

``content/georgian/reading/<id>.json``: a passage cut from a bundled public-domain text (``work_id``) and
self-written multiple-choice questions (one answer, three wrong ones, an explanation and — optionally —
``evidence_ka``, the words of the passage that prove the answer). The validator requires the passage to
occur word for word in the bundled text and every piece of evidence to occur in the passage, so that no
question can rest on a misquotation.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.subjects.georgian_cards import normalize_quote

_ID = re.compile(r"^[a-z0-9-]{1,80}$")


def _ka(text: Any) -> bool:
    return isinstance(text, str) and any("ა" <= ch <= "ჰ" for ch in text)


@dataclass
class ReadingQuestion:
    n: int
    q_ka: str
    answer_ka: str
    wrong_ka: list[str]
    explain_ka: str
    evidence_ka: str | None = None


@dataclass
class ReadingSet:
    id: str
    work_id: str
    title_ka: str
    intro_ka: str
    level: int
    passage_ka: str
    questions: list[ReadingQuestion]
    source_ka: str = ""


@dataclass
class ReadingContent:
    sets: dict[str, ReadingSet] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def load_reading(folder: Path, works: dict[str, Any], texts: dict[str, Any]) -> ReadingContent:
    out = ReadingContent()
    p = out.problems
    d = folder / "reading"
    if not d.is_dir():
        p.append("georgian/reading: folder not found")
        return out
    for path in sorted(d.glob("*.json")):
        where = f"georgian/reading/{path.name}"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            p.append(f"{where}: invalid JSON ({exc})")
            continue
        if data.get("id") != path.stem or not _ID.match(path.stem):
            p.append(f"{where}: 'id' must equal the file name")
            continue
        wid = data.get("work_id")
        if wid not in works:
            p.append(f"{where}: unknown work '{wid}'")
            continue
        if wid not in texts:
            p.append(f"{where}: work '{wid}' has no bundled text — a passage must come from one")
            continue
        passage = data.get("passage_ka", "")
        if not _ka(passage) or len(passage.split()) < 80:
            p.append(f"{where}: the passage is missing or shorter than 80 words")
            continue
        norm_passage = normalize_quote(passage)
        if norm_passage not in texts[wid]["norm"]:
            p.append(f"{where}: the passage does not occur word for word in texts/{wid}.md")
            continue
        if not _ka(data.get("title_ka")) or not _ka(data.get("intro_ka")) or data.get("level") not in (1, 2, 3):
            p.append(f"{where}: a Georgian title, intro and level 1–3 are required")
            continue
        questions: list[ReadingQuestion] = []
        bad = False
        for n, q in enumerate(data.get("questions", []), 1):
            options = [q.get("answer_ka"), *(q.get("wrong_ka") or [])]
            if len(options) != 4 or not all(isinstance(o, str) and o.strip() for o in options) \
                    or len(set(options)) != 4:
                p.append(f"{where}: question {n} needs one answer and three different wrong answers")
                bad = True
                continue
            if not _ka(q.get("q_ka")) or not _ka(q.get("explain_ka")):
                p.append(f"{where}: question {n} needs a Georgian question and explanation")
                bad = True
                continue
            ev = q.get("evidence_ka")
            if ev is not None and normalize_quote(ev) not in norm_passage:
                p.append(f"{where}: question {n} evidence not found in the passage: „{ev[:50]}“")
                bad = True
                continue
            questions.append(ReadingQuestion(n=n, q_ka=q["q_ka"], answer_ka=q["answer_ka"], wrong_ka=list(q["wrong_ka"]),
                                             explain_ka=q["explain_ka"], evidence_ka=ev))
        if not bad and len(questions) < 5:
            p.append(f"{where}: at least five questions are required")
            bad = True
        if bad:
            continue
        out.sets[path.stem] = ReadingSet(id=path.stem, work_id=wid, title_ka=data["title_ka"], intro_ka=data["intro_ka"],
                                         level=data["level"], passage_ka=passage.strip(), questions=questions,
                                         source_ka=data.get("source_ka", ""))
    if not out.sets and not p:
        p.append("georgian/reading: no sets")
    return out
