"""Georgian stage 5: text editing (exam task 1 — 16 points).

``content/georgian/editing/<id>.json`` holds a self-written text with seeded errors. In ``text_ka`` every
error is marked ``{wrong|right}`` (more acceptable corrections may follow: ``{wrong|right|other right}``;
an empty side means a missing or superfluous token, e.g. ``{|,}`` = a missing comma). ``errors`` lists,
in the same order, the kind (morphological-orthographic, syntactic, punctuation, stylistic), the language
topic whose rule applies, and an explanation.

Checking a student's rewrite: both texts are split into tokens (words, punctuation; quote marks, dashes
and ellipses normalised so that a keyboard ``"`` counts as „ “) and aligned with ``difflib``. An error is
*fixed* when the student's tokens at its place equal one of the accepted corrections; a change the student
made where there was no error is reported as an *unneeded change* — on the exam every new mistake costs
points, just like a missed one.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

KINDS_KA = {
    "morph": "მორფოლოგიურ-ორთოგრაფიული",
    "syntax": "სინტაქსური",
    "punct": "პუნქტუაციური",
    "style": "სტილისტური",
}
MAX_CHARS = 20_000

_MARK = re.compile(r"\{([^{}|]*)\|([^{}]*)\}")
_TOKEN = re.compile(r"\w+(?:-\w+)*|\.\.\.|…|[—–-]|[„“”\"«»]|[^\s\w]")
_ID = re.compile(r"^[a-z0-9-]{1,60}$")
_NO_SPACE_BEFORE = {",", ".", ";", ":", "!", "?", "…", ")"}


def _norm(tok: str) -> str:
    if tok in ("...", "…"):
        return "…"
    if tok in ("—", "–", "-"):
        return "—"
    if tok in ("„", "“", "”", '"', "«", "»"):
        return '"'
    return tok.lower()


def tokenize(text: str) -> list[str]:
    return [_norm(t) for t in _TOKEN.findall(text or "")]


def raw_tokens(text: str) -> list[str]:
    """Same split as ``tokenize`` but without normalising (for showing text back to the student)."""
    return _TOKEN.findall(text or "")


def detokenize(tokens: list[str]) -> str:
    """Readable form of a token run (for messages): no space before punctuation."""
    out = ""
    prev = ""
    for t in tokens:
        if out and t not in _NO_SPACE_BEFORE and t != "“" and prev != "„":
            out += " "
        out += t
        prev = t
    return out


def _ka(text: Any) -> bool:
    return isinstance(text, str) and any("ა" <= ch <= "ჰ" for ch in text)


def _tidy(text: str) -> str:
    """Spacing left behind by an empty side of the markup ("გვითხრა რომ", "ჭიდაობა და")."""
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([,.;:!?…])", r"\1", text)
    return text.strip()


@dataclass
class SeededError:
    index: int
    kind: str
    topic: str | None
    explain_ka: str
    wrong_ka: str
    right_ka: str
    alts_ka: list[str]
    span: tuple[int, int]                 # token range in the corrected text
    wrong_tokens: list[str]
    variants: list[list[str]]             # accepted corrections, tokenised
    wrong_ctx_ka: str = ""                # with a word or two around it (for punctuation errors)
    right_ctx_ka: str = ""


@dataclass
class EditingText:
    id: str
    title_ka: str
    level: int
    wrong_ka: str                          # what the student gets
    right_ka: str                          # the corrected text
    right_tokens: list[str]
    right_raw: list[str]                   # same tokens, not normalised (for messages)
    pieces: list[dict[str, Any]]           # corrected text as [{t}, {t, e}] for highlighting
    errors: list[SeededError]

    def kind_counts(self) -> dict[str, int]:
        counts = {k: 0 for k in KINDS_KA}
        for e in self.errors:
            counts[e.kind] += 1
        return counts


@dataclass
class EditingContent:
    texts: dict[str, EditingText] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ loading
def _parse(raw: str) -> tuple[list[str | tuple[str, list[str]]], int]:
    parts: list[str | tuple[str, list[str]]] = []
    pos = 0
    for m in _MARK.finditer(raw):
        parts.append(raw[pos:m.start()])
        parts.append((m.group(1), m.group(2).split("|")))
        pos = m.end()
    parts.append(raw[pos:])
    return parts, sum(1 for p in parts if isinstance(p, tuple))


def build_text(data: dict[str, Any], lang_topics: dict[str, Any] | None, where: str,
               problems: list[str]) -> EditingText | None:
    raw = data.get("text_ka", "")
    errs = data.get("errors", [])
    parts, n = _parse(raw)
    plain = "".join(p for p in parts if isinstance(p, str))
    if any(c in plain for c in "{}|"):
        problems.append(f"{where}: stray '{{', '}}' or '|' outside the error markup")
        return None
    if n != len(errs) or n < 5:
        problems.append(f"{where}: {n} marked errors but {len(errs)} explanations (at least 5 needed)")
        return None

    wrong_raw = "".join(p if isinstance(p, str) else p[0] for p in parts)
    right_raw = "".join(p if isinstance(p, str) else p[1][0] for p in parts)
    right_tokens: list[str] = []
    wrong_tokens_all: list[str] = []
    right_raw_toks: list[str] = []
    wrong_raw_toks: list[str] = []
    errors: list[SeededError] = []
    pieces: list[dict[str, Any]] = []
    before = len(problems)
    i = 0
    for p in parts:
        if isinstance(p, str):
            right_tokens += tokenize(p)
            wrong_tokens_all += tokenize(p)
            right_raw_toks += raw_tokens(p)
            wrong_raw_toks += raw_tokens(p)
            if p:
                pieces.append({"t": p})
            continue
        wrong, options = p
        e = errs[i]
        tag = f"{where}: error {i + 1} („{wrong}“ → „{options[0]}“)"
        variants = [tokenize(o) for o in options]
        wt = tokenize(wrong)
        if e.get("kind") not in KINDS_KA:
            problems.append(f"{tag}: unknown kind '{e.get('kind')}'")
        if e.get("topic") is not None and lang_topics is not None and e["topic"] not in lang_topics:
            problems.append(f"{tag}: unknown language topic '{e['topic']}'")
        if not _ka(e.get("explain_ka")):
            problems.append(f"{tag}: a Georgian explanation is required")
        if wt in variants or len({tuple(v) for v in variants}) != len(variants):
            problems.append(f"{tag}: the wrong form equals a correction, or corrections repeat")
        a = len(right_tokens)
        wa = len(wrong_tokens_all)
        right_tokens += variants[0]
        wrong_tokens_all += wt
        right_raw_toks += raw_tokens(options[0])
        wrong_raw_toks += raw_tokens(wrong)
        errors.append(SeededError(index=i, kind=e.get("kind", ""), topic=e.get("topic"),
                                  explain_ka=e.get("explain_ka", ""), wrong_ka=wrong.strip(),
                                  right_ka=options[0].strip(), alts_ka=[o.strip() for o in options[1:]],
                                  span=(a, len(right_tokens)), wrong_tokens=wt, variants=variants))
        errors[-1].wrong_ctx_ka = str(wa)          # resolved below, once the whole text is tokenised
        pieces.append({"t": options[0], "e": i})
        i += 1
    # every error must sit on token boundaries (otherwise the markup splits a word)
    if tokenize(right_raw) != right_tokens or tokenize(wrong_raw) != wrong_tokens_all:
        problems.append(f"{where}: the error markup must enclose whole words / punctuation marks")
    if len(problems) != before:
        return None
    for e in errors:
        wa = int(e.wrong_ctx_ka)
        wb = wa + len(e.wrong_tokens)
        a, b = e.span
        e.wrong_ctx_ka = detokenize(_context(wrong_raw_toks, wa, wb))
        e.right_ctx_ka = detokenize(_context(right_raw_toks, a, b))
    return EditingText(id=data["id"], title_ka=data["title_ka"], level=int(data.get("level", 1)),
                       wrong_ka=_tidy(wrong_raw), right_ka=_tidy(right_raw), right_tokens=right_tokens,
                       right_raw=right_raw_toks,
                       pieces=pieces, errors=errors)


def _context(tokens: list[str], a: int, b: int) -> list[str]:
    """The span with the nearest word on each side (quotes/punctuation do not count as words)."""
    stop = {".", "!", "?", "…", "..."}
    lo = a
    while lo > 0 and tokens[lo - 1] not in stop and not tokens[lo - 1][0].isalnum():
        lo -= 1
    if lo > 0 and tokens[lo - 1] not in stop:
        lo -= 1
    hi = b
    while hi < len(tokens) and not tokens[hi][0].isalnum():
        hi += 1
        if tokens[hi - 1] in stop:
            return tokens[lo:hi]
    hi = min(len(tokens), hi + 1)
    return tokens[lo:hi]


def load_editing(folder: Path, lang_topics: dict[str, Any] | None = None) -> EditingContent:
    out = EditingContent()
    d = folder / "editing"
    if not d.is_dir():
        out.problems.append("georgian/editing: folder not found")
        return out
    for path in sorted(d.glob("*.json")):
        where = f"georgian/editing/{path.name}"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            out.problems.append(f"{where}: invalid JSON ({exc})")
            continue
        if data.get("id") != path.stem or not _ID.match(path.stem):
            out.problems.append(f"{where}: 'id' must equal the file name (a-z, 0-9, -)")
            continue
        if not _ka(data.get("title_ka")) or data.get("level") not in (1, 2, 3):
            out.problems.append(f"{where}: a Georgian title and level 1–3 are required")
            continue
        text = build_text(data, lang_topics, where, out.problems)
        if text is not None:
            out.texts[text.id] = text
    if not out.texts and not out.problems:
        out.problems.append("georgian/editing: no texts")
    return out


# ------------------------------------------------------------------ checking
def _blocks(ops: list[tuple[str, int, int, int, int]]) -> dict[int, int]:
    """Correct-token index → student-token index for tokens matched one to one."""
    m: dict[int, int] = {}
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal":
            for k in range(i2 - i1):
                m[i1 + k] = j1 + k
    return m


def _strict_slice(ops, a: int, b: int, student: list[str]) -> list[str]:
    out: list[str] = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == "insert":
            if a <= i1 <= b:                        # words added at the edges belong to this place too
                out += student[j1:j2]
            continue
        lo, hi = max(a, i1), min(b, i2)
        if lo >= hi:
            continue
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            out += student[j1 + (lo - i1): j1 + (hi - i1)]
        elif tag == "replace":
            out += student[j1:j2]
        # "delete": nothing of the student's
    return out


def _anchor_slice(matched: dict[int, int], a: int, b: int, n_correct: int, student: list[str]) -> list[str]:
    left = next((matched[k] for k in range(a - 1, -1, -1) if k in matched), -1)
    right = next((matched[k] for k in range(b, n_correct) if k in matched), len(student))
    return student[left + 1:right] if right > left else []


def _contains(hay: list[str], needle: list[str]) -> bool:
    n = len(needle)
    return any(hay[k:k + n] == needle for k in range(len(hay) - n + 1))


def check(text: EditingText, student_text: str) -> dict[str, Any]:
    src = student_text[:MAX_CHARS]
    student, student_raw = tokenize(src), raw_tokens(src)
    correct = text.right_tokens
    sm = difflib.SequenceMatcher(None, correct, student, autojunk=False)
    ops = sm.get_opcodes()
    matched = _blocks(ops)

    results = []
    for e in text.errors:
        a, b = e.span
        anchor = _anchor_slice(matched, a, b, len(correct), student)
        anchor_raw = _anchor_slice(matched, a, b, len(correct), student_raw)
        if a == b:                                   # a superfluous token must be gone
            fixed = not _contains(anchor, e.wrong_tokens)
            yours, yours_raw = anchor, anchor_raw
        else:
            strict = _strict_slice(ops, a, b, student)
            fixed = strict in e.variants or anchor in e.variants
            if strict in e.variants or not anchor:
                yours, yours_raw = strict, _strict_slice(ops, a, b, student_raw)
            else:
                yours, yours_raw = anchor, anchor_raw
        results.append({"index": e.index, "kind": e.kind, "kind_ka": KINDS_KA[e.kind], "topic": e.topic,
                        "wrong_ka": e.wrong_ka or "—", "right_ka": e.right_ka or "—", "alts_ka": e.alts_ka,
                        "wrong_ctx_ka": e.wrong_ctx_ka, "right_ctx_ka": e.right_ctx_ka,
                        "tried": not fixed and yours != e.wrong_tokens and bool(yours),
                        "yours_ka": (detokenize(yours_raw[:14]) + (" …" if len(yours_raw) > 14 else "")) if yours_raw else "—",
                        "fixed": fixed, "explain_ka": e.explain_ka})

    # changes where no error was seeded
    def claimed(i1: int, i2: int, tag: str) -> bool:
        for e in text.errors:
            a, b = e.span
            if tag == "insert" and a <= i1 <= b:
                return True
            if tag != "insert" and (i1 < b and i2 > a or (a == b and i1 <= a <= i2)):
                return True
        return False

    raw = text.right_raw
    extras = []
    for tag, i1, i2, j1, j2 in ops:
        if tag == "equal" or claimed(i1, i2, tag):
            continue
        changed = correct[i1:i2] + student[j1:j2]
        extras.append({"was_ka": detokenize(raw[i1:i2]) or "—", "now_ka": detokenize(student_raw[j1:j2]) or "—",
                       "context_ka": detokenize(raw[max(0, i1 - 4):min(len(raw), i2 + 4)]),
                       "punct": all(not t[0].isalnum() for t in changed)})

    coverage = sum(i2 - i1 for tag, i1, i2, _, _ in ops if tag == "equal") / max(1, len(correct))
    fixed = sum(1 for r in results if r["fixed"])
    exam = exam_points(results, extras, coverage >= 0.6)
    return {"exam": exam, "errors": results, "extras": extras, "fixed": fixed, "total": len(results),
            "extra_count": len(extras), "coverage": round(coverage, 3),
            "complete": coverage >= 0.6, "kinds": {k: {"fixed": sum(1 for r in results if r["kind"] == k and r["fixed"]),
                                                     "total": sum(1 for r in results if r["kind"] == k)}
                                                 for k in KINDS_KA}}


# The exam's scheme for task 1 (NAEC 2025): three groups, each starts at its maximum and loses a point per
# error left in the rewritten text. A seeded error not fixed is an error; so is a new one (an unneeded change).
EXAM_GROUPS = (
    ("grammar", "მორფოლოგიურ-ორთოგრაფიული, სინტაქსური და მექანიკური შეცდომები", 8, ("morph", "syntax")),
    ("style", "სტილისტური ხარვეზები და უზუსტობები", 2, ("style",)),
    ("punct", "პუნქტუაციური შეცდომები", 6, ("punct",)),
)


def exam_points(results: list[dict[str, Any]], extras: list[dict[str, Any]], complete: bool = True) -> dict[str, Any]:
    groups, total = [], 0
    for gid, name, mx, kinds in EXAM_GROUPS:
        missed = sum(1 for r in results if r["kind"] in kinds and not r["fixed"])
        new = sum(1 for x in extras if (x.get("punct") and gid == "punct") or (not x.get("punct") and gid == "grammar"))
        pts = max(0, mx - missed - new) if complete else 0
        total += pts
        groups.append({"id": gid, "name_ka": name, "max": mx, "missed": missed, "new": new, "points": pts})
    return {"groups": groups, "points": total, "max": 16, "complete": complete,
            "note_ka": "ახალი (ზედმეტი) ცვლილება აქ შეცდომად ითვლება; სინამდვილეში გამსწორებელი სწორ ცვლილებას არ დააკლებს."}
