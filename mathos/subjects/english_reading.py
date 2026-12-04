"""English stage e4: reading texts in the format of the exam's tasks 2 and 3.

``content/english/reading.json`` holds self-written texts:

* ``task: "matching"`` (task 2) — six paragraphs A–F and eight questions; the answer is a paragraph letter, a
  paragraph may answer more than one question and every paragraph answers at least one;
* ``task: "mc"`` (task 3) — a text and eight questions with four options (A–D), ``answer`` is the index.

Every question has ``evidence`` — words that must occur exactly in the text (for matching, in the answer
paragraph) — and a Georgian explanation; the evidence is highlighted after checking.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_KA = re.compile(r"[ა-ჿ]")
LETTERS = "ABCDEF"
QUESTIONS = 8
TASKS = {"matching": 2, "mc": 3}


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


@dataclass
class ReadingBank:
    note_ka: str = ""
    texts: dict[str, dict[str, Any]] = field(default_factory=dict)

    def public(self, text_id: str) -> dict[str, Any] | None:
        t = self.texts.get(text_id)
        if t is None:
            return None
        out = {"id": t["id"], "task": t["task"], "exam_task": TASKS[t["task"]], "title_en": t["title_en"],
               "topic_ka": t["topic_ka"]}
        if t["task"] == "matching":
            return {**out, "intro_en": t["intro_en"], "q_intro": t["q_intro"],
                    "paragraphs": [{"letter": p["letter"], "who": p["who"], "text": p["text"]} for p in t["paragraphs"]],
                    "questions": [{"n": i + 1, "q_en": q["q_en"]} for i, q in enumerate(t["questions"])]}
        return {**out, "paragraphs": [{"letter": "", "who": "", "text": p} for p in t["text_en"].split("\n\n")],
                "questions": [{"n": i + 1, "q_en": q["q_en"], "options": q["options"]} for i, q in enumerate(t["questions"])]}


def check_reading(text: dict[str, Any], answers: list[Any]) -> dict[str, Any]:
    """Grade answers (letters for matching, option indexes for MC; None = unanswered)."""
    out = []
    for i, q in enumerate(text["questions"]):
        chosen = answers[i] if i < len(answers) else None
        right = q["answer"]
        out.append({"n": i + 1, "chosen": chosen, "answer": right, "correct": chosen == right,
                    "answer_text": q["options"][right] if text["task"] == "mc" else right,
                    "evidence": q["evidence"], "explain_ka": q["explain_ka"]})
    return {"score": sum(1 for g in out if g["correct"]), "total": len(out), "questions": out}


def load_reading(folder: Path, problems: list[str]) -> ReadingBank:
    bank = ReadingBank()
    where = "english/reading.json"
    try:
        data = json.loads((folder / "reading.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"{where}: file not found")
        return bank
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{where}: invalid JSON ({exc})")
        return bank
    bank.note_ka = data.get("note_ka", "")
    if not _ka(bank.note_ka):
        problems.append(f"{where}: note_ka (who wrote the texts) is required")
    for t in data.get("texts", []):
        tid = t.get("id")
        where_t = f"{where}: text '{tid}'"
        if not tid or tid in bank.texts or t.get("task") not in TASKS or not t.get("title_en") or not _ka(t.get("topic_ka")):
            problems.append(f"{where_t} needs a unique id, a task (matching/mc), a title and a Georgian topic")
            continue
        qs = t.get("questions", [])
        if len(qs) != QUESTIONS:
            problems.append(f"{where_t} needs {QUESTIONS} questions")
            continue
        bad = []
        if t["task"] == "matching":
            paras = {p.get("letter"): p.get("text", "") for p in t.get("paragraphs", [])}
            if list(paras) != list(LETTERS) or not all(paras.values()):
                problems.append(f"{where_t} needs six paragraphs A–F")
                continue
            for n, q in enumerate(qs, 1):
                if q.get("answer") not in paras or q.get("evidence", "") not in paras[q["answer"]] or not q.get("evidence"):
                    bad.append(n)
            if {q.get("answer") for q in qs} != set(LETTERS):
                problems.append(f"{where_t}: every paragraph must answer at least one question")
        else:
            body = t.get("text_en", "")
            for n, q in enumerate(qs, 1):
                opts = q.get("options", [])
                if (len(opts) != 4 or len(set(opts)) != 4 or not isinstance(q.get("answer"), int)
                        or not 0 <= q["answer"] < 4 or not q.get("evidence") or q["evidence"] not in body):
                    bad.append(n)
        bad += [n for n, q in enumerate(qs, 1) if not q.get("q_en") or not _ka(q.get("explain_ka"))]
        if bad:
            problems.append(f"{where_t}: questions {sorted(set(bad))} are incomplete (answer, evidence found in the "
                            "text, Georgian explanation)")
            continue
        bank.texts[tid] = t
    return bank
