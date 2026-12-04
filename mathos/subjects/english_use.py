"""English stage e5: tasks 5 (grammar cloze) and 6 (dialogue completion).

``content/english/use_of_english.json``:

* ``cloze`` — texts with gaps ``{1}`` … ``{12}``; each gap has four options (A–D), the index of the right one,
  the grammar topic it practises (an id of ``grammar.json``, so the result can link to the rule) and a Georgian
  explanation;
* ``dialogues`` — lines (``who`` + ``text`` or ``gap``), eight sentences A–H, the right letter for each of the
  six gaps (each letter used at most once) and the two extra letters.

The material is written for the app and says so in ``note_ka``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mathos.subjects.english_vocab import split_text

_KA = re.compile(r"[ა-ჿ]")
CLOZE_GAPS, DIALOGUE_GAPS, SENTENCES = 12, 6, 8
KINDS = {"cloze": ("grammar-cloze", 5), "dialogue": ("dialogue", 6)}


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


@dataclass
class UseBank:
    note_ka: str = ""
    cloze: dict[str, dict[str, Any]] = field(default_factory=dict)
    dialogues: dict[str, dict[str, Any]] = field(default_factory=dict)

    def find(self, item_id: str) -> tuple[str, dict[str, Any]] | None:
        if item_id in self.cloze:
            return "cloze", self.cloze[item_id]
        if item_id in self.dialogues:
            return "dialogue", self.dialogues[item_id]
        return None

    def public(self, item_id: str) -> dict[str, Any] | None:
        found = self.find(item_id)
        if found is None:
            return None
        kind, t = found
        out = {"id": t["id"], "kind": kind, "exam_task": KINDS[kind][1], "title_en": t["title_en"], "topic_ka": t["topic_ka"]}
        if kind == "cloze":
            return {**out, "parts": split_text(t["text_en"]),
                    "gaps": [{"n": g["n"], "options": g["options"]} for g in t["gaps"]]}
        return {**out, "situation_ka": t["situation_ka"], "lines": t["lines"],
                "sentences": sorted(t["sentences"], key=lambda s: s["letter"]), "gaps": len(t["gaps"])}


def check_use(kind: str, item: dict[str, Any], answers: dict[int, Any]) -> dict[str, Any]:
    out = []
    for g in item["gaps"]:
        chosen = answers.get(g["n"])
        row = {"n": g["n"], "chosen": chosen, "answer": g["answer"], "correct": chosen == g["answer"],
               "explain_ka": g["explain_ka"]}
        if kind == "cloze":
            row |= {"answer_text": g["options"][g["answer"]], "topic": g["topic"]}
        else:
            row["answer_text"] = next(s["text"] for s in item["sentences"] if s["letter"] == g["answer"])
        out.append(row)
    res = {"score": sum(1 for g in out if g["correct"]), "total": len(out), "gaps": out}
    if kind == "dialogue":
        res["extra"] = item["extra"]
    return res


def load_use(folder: Path, problems: list[str], grammar_ids: set[str]) -> UseBank:
    bank = UseBank()
    where = "english/use_of_english.json"
    try:
        data = json.loads((folder / "use_of_english.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"{where}: file not found")
        return bank
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{where}: invalid JSON ({exc})")
        return bank
    bank.note_ka = data.get("note_ka", "")
    if not _ka(bank.note_ka):
        problems.append(f"{where}: note_ka (who wrote the material) is required")
    seen: set[str] = set()
    for t in data.get("cloze", []):
        tid = t.get("id")
        marks = [int(m) for m in re.findall(r"\{(\d+)\}", t.get("text_en", ""))]
        gaps = t.get("gaps", [])
        ok = (tid and tid not in seen and t.get("title_en") and _ka(t.get("topic_ka"))
              and marks == list(range(1, CLOZE_GAPS + 1)) and [g.get("n") for g in gaps] == marks)
        bad = [g.get("n") for g in gaps
               if len(g.get("options", [])) != 4 or len(set(g["options"])) != 4 or not isinstance(g.get("answer"), int)
               or not 0 <= g["answer"] < 4 or g.get("topic") not in grammar_ids or not _ka(g.get("explain_ka"))]
        if not ok or bad:
            problems.append(f"{where}: cloze '{tid}' needs gaps {{1}}…{{12}}, each with 4 different options, the right "
                            f"index, a grammar topic and a Georgian explanation (bad gaps: {bad})")
            continue
        seen.add(tid)
        bank.cloze[tid] = t
    for d in data.get("dialogues", []):
        tid = d.get("id")
        letters = [s.get("letter") for s in d.get("sentences", [])]
        gap_lines = [x.get("gap") for x in d.get("lines", []) if "gap" in x]
        answers = [g.get("answer") for g in d.get("gaps", [])]
        ok = (tid and tid not in seen and d.get("title_en") and _ka(d.get("topic_ka")) and _ka(d.get("situation_ka"))
              and sorted(letters) == list("ABCDEFGH") and all(s.get("text") for s in d["sentences"])
              and gap_lines == list(range(1, DIALOGUE_GAPS + 1)) and len(answers) == DIALOGUE_GAPS
              and len(set(answers)) == DIALOGUE_GAPS and set(answers) <= set(letters)
              and sorted(set(letters) - set(answers)) == sorted(d.get("extra", []))
              and all(_ka(g.get("explain_ka")) for g in d["gaps"])
              and all(x.get("who") and (x.get("text") or "gap" in x) for x in d["lines"]))
        if not ok:
            problems.append(f"{where}: dialogue '{tid}' needs six gaps, sentences A–H (each answer once, two extra) and "
                            "a Georgian explanation for each gap")
            continue
        seen.add(tid)
        bank.dialogues[tid] = d
    return bank
