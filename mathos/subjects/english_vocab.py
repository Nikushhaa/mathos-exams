"""English stage e3: vocabulary by theme, word families (word formation) and task-4 texts.

* ``content/english/vocabulary.json`` — themes with words (English, part of speech, Georgian meaning, an
  example sentence), word families and word-formation exercises (a sentence, the key word in capitals, the
  right form; the wrong options are other forms of the same family).
* ``content/english/vocab_texts.json`` — texts in the format of the exam's task 4: 12 gaps, 14 words given,
  each used once, two extra.

Both are written for the app and say so in ``note_ka``. Translation exercises (English → Georgian and
Georgian → English) are generated from the word lists with a fixed seed; distractors come from the same theme,
the same part of speech first, and never share a word stem with the right meaning (so two options cannot both
be right).
"""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_KA = re.compile(r"[ა-ჿ]")
POS = {"n": "არსებითი", "v": "ზმნა", "adj": "ზედსართავი", "adv": "ზმნიზედა"}
GAPS, WORDS = 12, 14


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_KA.search(text))


@dataclass(frozen=True)
class Exercise:
    """A multiple-choice item (grammar, translation or word formation)."""
    id: str
    topic: str
    q_en: str
    answer: str
    wrong: tuple[str, ...]
    explain_ka: str
    kind: str = "grammar"          # grammar | en_ka | ka_en | wf
    q_ka: str = ""
    context_en: str = ""
    figure: str = ""               # geography charts: an SVG drawn for the question

    def options(self, rng: Any) -> list[str]:
        opts = [self.answer, *self.wrong]
        rng.shuffle(opts)
        return opts

    def public(self) -> dict[str, Any]:
        return {"id": self.id, "topic": self.topic, "q_en": self.q_en, "q_ka": self.q_ka,
                "context_en": self.context_en, "kind": self.kind} | ({"figure": self.figure} if self.figure else {})


@dataclass
class VocabBank:
    note_ka: str = ""
    themes: dict[str, dict[str, Any]] = field(default_factory=dict)
    families: list[dict[str, Any]] = field(default_factory=list)
    exercises: dict[str, Exercise] = field(default_factory=dict)
    topics: dict[str, dict[str, Any]] = field(default_factory=dict)      # practice topic id → title/route
    texts: dict[str, dict[str, Any]] = field(default_factory=dict)
    texts_note_ka: str = ""

    def words(self) -> int:
        return sum(len(t["words"]) for t in self.themes.values())

    def text_public(self, text_id: str) -> dict[str, Any] | None:
        t = self.texts.get(text_id)
        if t is None:
            return None
        return {"id": t["id"], "title_en": t["title_en"], "topic_ka": t["topic_ka"], "parts": split_text(t["text_en"]),
                "words": [{"letter": chr(65 + i), "word": w} for i, w in enumerate(t["words"])],
                "gaps": len(t["gaps"])}


def split_text(text: str) -> list[Any]:
    """'a {1} b' → ['a ', 1, ' b'] (ints are gap numbers)."""
    out: list[Any] = []
    pos = 0
    for m in re.finditer(r"\{(\d+)\}", text):
        out.append(text[pos:m.start()])
        out.append(int(m.group(1)))
        pos = m.end()
    out.append(text[pos:])
    return [p for p in out if p != ""]


def check_text(text: dict[str, Any], answers: dict[int, str]) -> dict[str, Any]:
    """Grade a task-4 text. ``answers`` maps gap number → chosen word (or missing)."""
    gaps = []
    for g in text["gaps"]:
        chosen = answers.get(g["n"])
        gaps.append({"n": g["n"], "chosen": chosen, "answer": g["answer"], "correct": chosen == g["answer"],
                     "explain_ka": g["explain_ka"]})
    return {"score": sum(1 for g in gaps if g["correct"]), "total": len(gaps), "gaps": gaps, "extra": text["extra"]}


# ---------------------------------------------------------------- generation

def _stems(gloss: str) -> set[str]:
    return {w[:4] for w in re.findall(r"[ა-ჿ]+", gloss) if len(w) >= 4}


def _slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-")


def _translation_items(theme: dict[str, Any]) -> list[Exercise]:
    out = []
    words = theme["words"]
    for w in words:
        stems = _stems(w["ka"])
        pool = [o for o in words if o is not w and o["en"] != w["en"] and o["ka"] != w["ka"] and not (_stems(o["ka"]) & stems)]
        for mode in ("en_ka", "ka_en"):
            rng = random.Random(f"{theme['id']}:{w['en']}:{mode}")
            same = [o for o in pool if o["pos"] == w["pos"]]
            other = [o for o in pool if o["pos"] != w["pos"]]
            rng.shuffle(same)
            rng.shuffle(other)
            picks = (same + other)[:3]
            tid = f"v-{theme['id']}"
            if mode == "en_ka":
                out.append(Exercise(id=f"{tid}-{_slug(w['en'])}-ek", topic=tid, kind=mode, q_en=w["en"],
                                    q_ka=f"რას ნიშნავს? ({POS[w['pos']]})", context_en=w["ex_en"], answer=w["ka"],
                                    wrong=tuple(o["ka"] for o in picks),
                                    explain_ka=f"{w['en']} — {w['ka']}. მაგალითი: {w['ex_en']}"))
            else:
                out.append(Exercise(id=f"{tid}-{_slug(w['en'])}-ke", topic=tid, kind=mode, q_en="",
                                    q_ka=f"როგორ არის ინგლისურად „{w['ka']}“? ({POS[w['pos']]})", answer=w["en"],
                                    wrong=tuple(o["en"] for o in picks),
                                    explain_ka=f"„{w['ka']}“ — {w['en']}. მაგალითი: {w['ex_en']}"))
    return out


# ---------------------------------------------------------------- loading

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


def load_vocab(folder: Path, problems: list[str]) -> VocabBank:
    bank = VocabBank()
    data = _read(folder / "vocabulary.json", problems)
    if data:
        _load_words(bank, data, problems)
    texts = _read(folder / "vocab_texts.json", problems)
    if texts:
        _load_texts(bank, texts, problems)
    return bank


def _load_words(bank: VocabBank, data: dict[str, Any], problems: list[str]) -> None:
    where = "english/vocabulary.json"
    bank.note_ka = data.get("note_ka", "")
    if not _ka(bank.note_ka):
        problems.append(f"{where}: note_ka (who wrote the material) is required")
    for t in data.get("themes", []):
        tid = t.get("id")
        if not tid or tid in bank.themes or not _ka(t.get("title_ka")) or not t.get("title_en"):
            problems.append(f"{where}: theme '{tid}' needs a unique id and titles")
            continue
        words = t.get("words", [])
        seen: set[str] = set()
        ok = []
        for w in words:
            en = w.get("en", "")
            stem = en.split()[0][:4].lower() if en else ""
            bad = (not en or en in seen or w.get("pos") not in POS or not _ka(w.get("ka"))
                   or not w.get("ex_en") or stem not in w["ex_en"].lower())
            if bad:
                problems.append(f"{where}: theme '{tid}': word '{en}' needs a unique word, part of speech, Georgian "
                                "meaning and an example that uses it")
                continue
            seen.add(en)
            ok.append(w)
        if len(ok) < 8:
            problems.append(f"{where}: theme '{tid}' needs at least 8 words")
        theme = {**t, "words": ok}
        bank.themes[tid] = theme
        bank.topics[f"v-{tid}"] = {"title_ka": t["title_ka"], "name_en": t["title_en"], "route": f"/en/vocabulary/{tid}"}
        for ex in _translation_items(theme):
            if len(ex.wrong) < 3:
                problems.append(f"{where}: theme '{tid}': not enough different words for '{ex.id}'")
            bank.exercises[ex.id] = ex
    fams = {}
    for f in data.get("families", []):
        forms = f.get("forms", [])
        if not f.get("key") or len(forms) < 2 or not all(x.get("en") and x.get("pos") in POS and _ka(x.get("ka")) for x in forms):
            problems.append(f"{where}: word family '{f.get('key')}' needs at least two forms with part of speech and meaning")
            continue
        fams[f["key"]] = f
        bank.families.append(f)
    bank.topics["v-families"] = {"title_ka": "სიტყვათწარმოება: სიტყვის ფორმები", "name_en": "Word formation",
                                 "route": "/en/vocabulary/families"}
    for n, e in enumerate(data.get("word_formation", []), 1):
        fam = fams.get(str(e.get("key", "")).lower())
        opts = [e.get("answer"), *e.get("wrong", [])]
        bad = (fam is None or str(e.get("q_en", "")).count("___") != 1 or not 2 <= len(e.get("wrong", [])) <= 3
               or len(set(opts)) != len(opts) or not all(isinstance(o, str) and o for o in opts) or not _ka(e.get("explain_ka")))
        if bad:
            problems.append(f"{where}: word-formation exercise {n} is incomplete (a family key, one gap, answer, "
                            "2–3 wrong forms, Georgian explanation)")
            continue
        bank.exercises[f"v-wf-{n:02d}"] = Exercise(
            id=f"v-wf-{n:02d}", topic="v-families", kind="wf", q_en=f"{e['q_en']} ({e['key']})", answer=e["answer"],
            wrong=tuple(e["wrong"]), explain_ka=e["explain_ka"], q_ka="ჩასვი ფრჩხილებში მოცემული სიტყვის სწორი ფორმა.")


def _load_texts(bank: VocabBank, data: dict[str, Any], problems: list[str]) -> None:
    where = "english/vocab_texts.json"
    bank.texts_note_ka = data.get("note_ka", "")
    if not _ka(bank.texts_note_ka):
        problems.append(f"{where}: note_ka (who wrote the texts) is required")
    for t in data.get("texts", []):
        tid = t.get("id")
        marks = [int(m) for m in re.findall(r"\{(\d+)\}", t.get("text_en", ""))]
        answers = [g.get("answer") for g in t.get("gaps", [])]
        words = t.get("words", [])
        bad = (not tid or tid in bank.texts or marks != list(range(1, GAPS + 1)) or len(answers) != GAPS
               or len(words) != WORDS or len(set(words)) != WORDS or len(set(answers)) != GAPS
               or not set(answers) <= set(words) or sorted(set(words) - set(answers)) != sorted(t.get("extra", []))
               or [g.get("n") for g in t["gaps"]] != list(range(1, GAPS + 1))
               or not all(_ka(g.get("explain_ka")) for g in t["gaps"]) or not t.get("title_en"))
        if bad:
            problems.append(f"{where}: text '{tid}' must have gaps {{1}}…{{12}}, 14 different words (each answer once, "
                            "two extra) and a Georgian explanation for each gap")
            continue
        bank.texts[tid] = t
