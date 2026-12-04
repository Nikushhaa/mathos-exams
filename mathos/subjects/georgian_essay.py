"""Georgian stage 7: the essay (exam task 12 — 34 points).

``content/georgian/essay/criteria.json`` — the ten criteria of the official NAEC assessment scheme (names and
points from the 2025 scheme; level descriptions paraphrased); ``prompts.json`` — self-written statements in the
exam's format, each tied to a reading set (the student writes about that passage).

``analyze`` gives *hints*, not a grade: counts (words, sentences, paragraphs), the formal rules of the exam
(≥ 150 words, more than four-five sentences), whether the essay refers to the text and discusses relevance,
and a list of language slips that a pattern can recognise reliably (barbarisms, calques, double comparatives,
"რადგან რომ", "-ც" with a hyphen …) plus places worth checking (a missing comma before „რომ“ / „მაგრამ“).
Anything a pattern cannot judge — the argument, the style, most grammar — is left to the student's
self-assessment by the criteria or to the optional AI review.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_WORD = re.compile(r"[ა-ჰ\w]+(?:-[ა-ჰ\w]+)*")
_SENT_END = re.compile(r"[.!?…]+[»“”\"']*(?=\s|$)")


def _ka(text: Any) -> bool:
    return isinstance(text, str) and any("ა" <= ch <= "ჰ" for ch in text)


@dataclass
class EssayContent:
    criteria: dict[str, Any] = field(default_factory=dict)
    task_ka: str = ""
    prompts: dict[str, dict[str, Any]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def load_essay(folder: Path, reading_sets: dict[str, Any]) -> EssayContent:
    out = EssayContent()
    p = out.problems
    try:
        crit = json.loads((folder / "essay" / "criteria.json").read_text(encoding="utf-8"))
        prompts = json.loads((folder / "essay" / "prompts.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        p.append(f"georgian/essay: cannot read criteria/prompts ({exc})")
        return out
    total = 0
    for c in crit.get("criteria", []):
        levels = [lv.get("points") for lv in c.get("levels", [])]
        if not _ka(c.get("name_ka")) or sorted(levels, reverse=True) != list(range(c.get("max", -1), -1, -1)):
            p.append(f"georgian/essay/criteria.json: criterion {c.get('id')} needs a name and levels {c.get('max')}…0")
        total += c.get("max", 0)
    if total != crit.get("total") or total != 34:
        p.append(f"georgian/essay/criteria.json: criteria add up to {total}, the essay is worth 34 points")
    if not str((crit.get("source") or {}).get("url", "")).startswith("https://"):
        p.append("georgian/essay/criteria.json: the official source is required")
    out.criteria = crit
    out.task_ka = prompts.get("task_ka", "")
    for pr in prompts.get("prompts", []):
        if pr.get("reading_set") not in reading_sets:
            p.append(f"georgian/essay/prompts.json: '{pr.get('id')}' refers to an unknown reading set")
            continue
        if not _ka(pr.get("statement_ka")):
            p.append(f"georgian/essay/prompts.json: '{pr.get('id')}' needs a Georgian statement")
            continue
        out.prompts[pr["id"]] = pr
    if not _ka(out.task_ka) or not out.prompts:
        p.append("georgian/essay/prompts.json: the task text and at least one prompt are required")
    return out


# ------------------------------------------------------------------ language patterns
# (pattern, shown as, correction, explanation, rule topic) — only things that are wrong wherever they occur.
SLIPS: list[tuple[str, str, str, str]] = [
    (r"ვა[ფპ]შე", "„საერთოდ“", "რუსული სიტყვაა (ბარბარიზმი).", "lexicology-3"),
    (r"კაროჩე", "„მოკლედ“", "რუსული სიტყვაა (ბარბარიზმი).", "lexicology-3"),
    (r"პროსტა", "„უბრალოდ“", "რუსული სიტყვაა (ბარბარიზმი).", "lexicology-3"),
    (r"ტიპა", "„თითქოს“, „დაახლოებით“", "რუსული სიტყვაა (ბარბარიზმი).", "lexicology-3"),
    (r"ზაბორ\w*", "„ღობე“", "რუსული სიტყვაა (ბარბარიზმი).", "lexicology-3"),
    (r"ადგილი\s+(?:ჰქონდა|აქვს|ექნება)", "„მოხდა“, „ხდება“", "რუსული გამოთქმის (имело место) კალკია.", "stylistics-6"),
    (r"როლს\s+(?:თამაშობ|ითამაშ)\w*", "„როლს ასრულებს“", "რუსული გამოთქმის (играет роль) კალკია.", "stylistics-6"),
    (r"ვთვლი,?\s+რომ", "„მიმაჩნია, რომ“, „ვფიქრობ, რომ“", "„ვთვლი“ ამ მნიშვნელობით რუსულის კალკია.", "stylistics-6"),
    (r"უფრო\s+(?:უკეთეს\w*|უარეს\w*|უკეთ)", "„უფრო“-ს გარეშე", "შედარებითი ფორმა უკვე შედარებას გამოხატავს — „უფრო“ ზედმეტია.", "morphology-2"),
    (r"ყველაზე\s+(?:უ\w+ეს\w*|საუკეთესო\w*)", "„ყველაზე“-ს გარეშე (ან „ყველაზე“ + დადებითი ხარისხი)", "უფროობით ხარისხთან „ყველაზე“ ზედმეტია.", "morphology-2"),
    (r"(?:რადგან|ვინაიდან)\s+რომ", "„რადგან“ ან „იმიტომ, რომ“", "ორი კავშირის ზედმეტი შეერთებაა.", "morphology-10"),
    (r"\b(?:მე|შენ|ის|ჩვენ|თქვენ|ისინი|მან|მას)-ც\b", "-ც დეფისის გარეშე (მეც, ისიც …)", "ნაწილაკი -ც სიტყვას დეფისის გარეშე ერთვის.", "morphology-11"),
    (r"ჯამრთელ\w*", "„ჯანმრთელ…“", "იწერება „ჯანმრთელი“ (ჯან- + მრთელ-).", "lexicology-6"),
    (r"თავისუფალი\s+ვაკანსი\w*", "„ვაკანსია“", "ვაკანსია უკვე თავისუფალ ადგილს ნიშნავს (ტავტოლოგია).", "stylistics-6"),
    (r"ჩემი\s+ავტობიოგრაფი\w*", "„ჩემი ბიოგრაფია“ ან „ავტობიოგრაფია“", "„ავტო-“ უკვე „საკუთარს“ ნიშნავს (ტავტოლოგია).", "stylistics-6"),
]
_SLIPS = [(re.compile(rf"(?<![ა-ჰ\w-]){pat}(?![ა-ჰ\w])", re.IGNORECASE), fix, why, topic)
          for pat, fix, why, topic in SLIPS]

# places to check: no comma before a conjunction that normally needs one
_CHECK_COMMA = re.compile(r"([ა-ჰ\w]+)\s+(რომ|მაგრამ|არამედ|თუმცა|რადგან|ვინაიდან)(?![ა-ჰ\w])")
_NO_COMMA_OK = {"ის", "მე", "შენ", "ჩვენ", "თქვენ", "ისინი", "ეს", "იმის", "იმიტომ", "ისე", "ასე", "იმდენად",
                "იმისთვის", "იქამდე", "და", "რადგან", "ვინაიდან", "ან", "კი", "ხომ", "თითქმის", "ვიდრე", "სანამ", "თუ", "როგორც"}
_STOP = {"და", "რომ", "არ", "არის", "ეს", "ის", "კი", "თუ", "რა", "ან", "მაგრამ", "როგორც", "ასე", "მისი", "მას",
         "მან", "ამ", "იმ", "უნდა", "ყველა", "რაც", "ვინც", "როცა", "ჩვენ", "მე", "თავის", "თავისი", "იყო", "ერთი",
         "ხოლო", "უფრო", "ძალიან", "მხოლოდ", "კიდევ", "ასევე", "ამიტომ", "რადგან", "მათ", "ეს", "ამის", "იმის",
         "ჩემი", "ჩვენი", "ერთ", "აქვს", "ჰქონდა", "არა", "ვერ", "ნუ", "ამას", "იმას", "მის", "თუმცა", "ზე"}
_RELEVANCE = re.compile(r"დღეს|დღევანდ|ჩვენს\s+დრო|თანამედროვე|აქტუალ|დღესაც|ახლაც|ჩვენს\s+ცხოვრება|საზოგადოება")


def _snippet(text: str, start: int, end: int) -> str:
    a, b = max(0, start - 30), min(len(text), end + 30)
    return ("…" if a else "") + text[a:b].replace("\n", " ") + ("…" if b < len(text) else "")


def analyze(text: str, refs: list[str] | None = None, min_words: int = 150) -> dict[str, Any]:
    text = text or ""
    words = _WORD.findall(text)
    n_words = len(words)
    sentences = [s for s in _SENT_END.split(text) if len(_WORD.findall(s)) >= 2]
    paragraphs = [p for p in re.split(r"\n\s*\n|\n", text) if len(_WORD.findall(p)) >= 3]
    long_sent = [s.strip() for s in sentences if len(_WORD.findall(s)) > 45]

    slips = []
    for rx, fix, why, topic in _SLIPS:
        for m in rx.finditer(text):
            slips.append({"found_ka": m.group(0), "fix_ka": fix, "why_ka": why, "topic": topic,
                          "context_ka": _snippet(text, m.start(), m.end()), "at": m.start()})
    checks = []
    for m in _CHECK_COMMA.finditer(text):
        before = text[:m.start(2)].rstrip()
        if before.endswith((",", ";", ":", "—", "-", "(")) or m.group(1).lower() in _NO_COMMA_OK:
            continue
        checks.append({"found_ka": f"{m.group(1)} {m.group(2)}", "why_ka":
                       f"„{m.group(2)}“-ის წინ ჩვეულებრივ მძიმე ისმება, თუ ის წინადადების ნაწილებს აერთებს. შეამოწმე.",
                       "topic": "syntax-10" if m.group(2) in ("რომ", "რადგან", "ვინაიდან") else "syntax-8",
                       "context_ka": _snippet(text, m.start(), m.end()), "at": m.start()})

    counts = Counter(w.lower() for w in words if len(w) > 3 and w.lower() not in _STOP)
    repeats = [{"word_ka": w, "times": c} for w, c in counts.most_common(8)
               if c >= 5 and c / max(1, n_words) > 0.02]

    low = text.lower()
    def stem(r: str) -> str:
        r = r.lower()
        return r[:-1] if len(r) > 4 and r[-1] in "იაეოუ" else r
    ref_hits = sorted({r for r in (refs or []) if r and stem(r) in low})
    relevance = bool(_RELEVANCE.search(low))

    notes = []
    if n_words <= min_words:
        notes.append({"level": "bad", "text_ka": f"ნაშრომში {n_words} სიტყვაა. 150 სიტყვამდე ნაშრომი ენობრივად (VIII–X კრიტერიუმები) არ ფასდება."})
    if len(sentences) <= 5:
        notes.append({"level": "bad", "text_ka": "მსჯელობა 4–5 წინადადებით შემოიფარგლება — ასეთი ნაშრომი გამოცდაზე არ სწორდება."})
    if len(paragraphs) < 3:
        notes.append({"level": "warn", "text_ka": "ნაშრომი 3 აბზაცზე ნაკლებია. ჩვეულებრივ: შესავალი, ტექსტის ანალიზი, აქტუალობა, დასკვნა (II კრიტერიუმი)."})
    if refs is not None and not ref_hits:
        notes.append({"level": "warn", "text_ka": "ნაშრომში ვერ ვიპოვე ნაწარმოების, ავტორის ან პერსონაჟების სახელები. მსჯელობა ტექსტს უნდა ეყრდნობოდეს (III კრიტერიუმი)."})
    if not relevance:
        notes.append({"level": "warn", "text_ka": "ვერ ვიპოვე აქტუალობის განხილვის ნიშნები („დღეს“, „თანამედროვე“, „ჩვენს დროში“ …). დავალება საკითხის აქტუალობაზე მსჯელობასაც ითხოვს (IV კრიტერიუმი)."})
    if long_sent:
        notes.append({"level": "warn", "text_ka": f"{len(long_sent)} წინადადება 45 სიტყვაზე გრძელია — გრძელი წინადადება ძნელად იკითხება და შეცდომის ალბათობას ზრდის."})
    if repeats:
        notes.append({"level": "warn", "text_ka": "ზოგი სიტყვა ხშირად მეორდება: " + ", ".join(f"„{r['word_ka']}“ ({r['times']})" for r in repeats[:4]) + "."})
    if not notes:
        notes.append({"level": "good", "text_ka": "ფორმალური მოთხოვნები დაცულია. ახლა შეაფასე შინაარსი კრიტერიუმების მიხედვით."})

    return {"words": n_words, "sentences": len(sentences), "paragraphs": len(paragraphs),
            "long_sentences": len(long_sent), "min_words": min_words, "enough_words": n_words > min_words,
            "gradable": len(sentences) > 5, "refs_found": ref_hits, "relevance": relevance,
            "slips": sorted(slips, key=lambda x: x["at"]), "checks": sorted(checks, key=lambda x: x["at"])[:20],
            "repeats": repeats, "notes": notes}


def score_self(criteria: list[dict[str, Any]], chosen: dict[str, Any], enough_words: bool, gradable: bool) -> dict[str, Any]:
    """Self-assessment: the level chosen for each criterion, with the exam's formal rules applied."""
    rows, total = [], 0
    for c in criteria:
        pts = chosen.get(c["id"])
        valid = isinstance(pts, int) and not isinstance(pts, bool) and 0 <= pts <= c["max"]
        pts = pts if valid else None
        counted = pts
        if pts is not None and c.get("needs_150") and not enough_words:
            counted = 0
        if pts is not None and not gradable:
            counted = 0
        total += counted or 0
        rows.append({"id": c["id"], "chosen": pts, "counted": counted, "max": c["max"]})
    return {"rows": rows, "total": total, "max": sum(c["max"] for c in criteria),
            "complete": all(r["chosen"] is not None for r in rows)}
