"""Georgian stage 2: author cards, work cards, literary-term definitions and texts.

Files (all in ``content/georgian/``):

* ``authors.json``        — {author_id: {years_ka, died, period?, public_domain?, facts_ka[], sources[]}}
* ``works/<id>.json``     — one card per program work (summary, characters, theme, idea, features …)
* ``terms.json``          — {term: {definition_ka, example_ka?, example_work?}}
* ``texts/<id>.md``       — public-domain texts (front matter: title, author, source, note)

Correctness rules enforced here (and by the tests):

* every program author / work / term has its card;
* a quotation in a card or a term example must occur **word for word** in the bundled
  text of that work (whitespace, quote marks and dashes are normalised) — otherwise
  it is rejected;
* bundled texts must cite a source URL and belong to authors who died more than
  70 years ago (Georgian copyright term) — or, for medieval authors whose year of
  death is unknown, carry ``public_domain: true`` on the author card;
* periods come from the official program list.

The student's own texts live in ``<user data>/texts/georgian/<work-id>.md``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

_GEORGIAN = re.compile(r"[ა-ჿ]")
MAX_USER_TEXT = 2_000_000          # characters
COPYRIGHT_YEARS = 70

WORK_FIELDS_REQUIRED = ("summary_ka", "theme_ka", "idea_ka", "features_ka", "exam_focus_ka", "sources")


def normalize_quote(text: str) -> str:
    """Compare quotations loosely: whitespace, quote marks, dashes and apostrophes don't matter.

    A slash stands for a line break in a quoted verse ("… სათიბი, / არა მწადიან …").
    """
    text = re.sub(r"[„“”\"«»'`’‘]", "", text).replace("/", " ")
    text = re.sub(r"[–—―-]", "-", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def parse_text_file(raw: str) -> tuple[dict[str, str], str]:
    """Split ``---`` front matter (key: value lines) from the body."""
    meta: dict[str, str] = {}
    body = raw
    if raw.startswith("---"):
        end = raw.find("\n---", 3)
        if end != -1:
            for line in raw[3:end].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = raw[end + 4:].lstrip("\n")
    return meta, body.replace("\r\n", "\n").strip()


@dataclass
class GeorgianCards:
    authors: dict[str, dict[str, Any]] = field(default_factory=dict)
    works: dict[str, dict[str, Any]] = field(default_factory=dict)
    terms: dict[str, dict[str, Any]] = field(default_factory=dict)
    texts: dict[str, dict[str, Any]] = field(default_factory=dict)      # work_id → {meta, body}
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def text_of(self, work_id: str) -> dict[str, Any] | None:
        return self.texts.get(work_id)


def _read_json(path: Path, problems: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"georgian/{path.name}: file not found")
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"georgian/{path.relative_to(path.parents[1]) if len(path.parents) > 1 else path.name}: "
                        f"invalid JSON ({exc})")
    return None


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(_GEORGIAN.search(text))


def _check_sources(where: str, sources: Any, problems: list[str]) -> None:
    if not isinstance(sources, list) or not sources:
        problems.append(f"{where}: at least one source is required")
        return
    for s in sources:
        if not isinstance(s, dict) or not str(s.get("url", "")).startswith("https://") or not s.get("title"):
            problems.append(f"{where}: every source needs a title and an https URL")


def load_cards(folder: Path, program: dict[str, Any], *, today: date | None = None) -> GeorgianCards:
    cards = GeorgianCards()
    p = cards.problems
    today = today or date.today()
    periods = set(program.get("periods_ka", []))
    program_authors = {a["id"]: a for a in program.get("authors", [])}
    program_works = {w["id"]: (w, a) for a in program.get("authors", []) for w in a.get("works", [])}
    program_terms = [t for g in program.get("literature_terms", []) for t in g.get("terms_ka", [])]

    # ------------------------------------------------------------ texts
    text_dir = folder / "texts"
    if text_dir.is_dir():
        for path in sorted(text_dir.glob("*.md")):
            wid = path.stem
            meta, body = parse_text_file(path.read_text(encoding="utf-8"))
            where = f"georgian/texts/{path.name}"
            if wid not in program_works:
                p.append(f"{where}: not a program work id")
                continue
            if not str(meta.get("source", "")).startswith("https://"):
                p.append(f"{where}: front matter needs 'source: https://…'")
            if not _ka(body) or len(body) < 40:
                p.append(f"{where}: the text is empty")
            cards.texts[wid] = {"meta": meta, "body": body, "norm": normalize_quote(body)}

    # ------------------------------------------------------------ authors
    data = _read_json(folder / "authors.json", p) or {}
    for aid, card in data.items():
        where = f"georgian/authors.json[{aid}]"
        if aid not in program_authors:
            p.append(f"{where}: not a program author")
            continue
        if not isinstance(card.get("years_ka"), str) or not card["years_ka"].strip():
            p.append(f"{where}: years_ka is required")
        if card.get("period") is not None and card["period"] not in periods:   # optional: only when undisputed
            p.append(f"{where}: period must be one of the program periods")
        if not card.get("facts_ka") or not all(_ka(f) for f in card["facts_ka"]):
            p.append(f"{where}: facts_ka must be a non-empty list of Georgian sentences")
        died = card.get("died")
        if died is not None and not (isinstance(died, int) and 300 <= died <= today.year):
            p.append(f"{where}: 'died' must be a year")
        if card.get("public_domain") is not None and card["public_domain"] is not True:
            p.append(f"{where}: 'public_domain' may only be true (medieval authors with an unknown year of death)")
        if card.get("public_domain") and died is not None:
            p.append(f"{where}: 'public_domain' is only for authors whose year of death is unknown")
        _check_sources(where, card.get("sources"), p)
        cards.authors[aid] = card
    for aid in program_authors:
        if aid not in cards.authors:
            p.append(f"georgian/authors.json: card for '{aid}' is missing")

    # public-domain rule for bundled texts
    for wid, text in cards.texts.items():
        _, author = program_works[wid]
        acard = cards.authors.get(author["id"], {})
        died = acard.get("died")
        if acard.get("public_domain") is True and died is None:
            continue
        if not isinstance(died, int) or today.year - died <= COPYRIGHT_YEARS:
            p.append(f"georgian/texts/{wid}.md: {author['name_ka']} is not in the public domain — the text cannot be bundled")

    # ------------------------------------------------------------ works
    work_dir = folder / "works"
    for wid, (pw, author) in program_works.items():
        path = work_dir / f"{wid}.json"
        where = f"georgian/works/{wid}.json"
        if not path.exists():
            p.append(f"{where}: card is missing")
            continue
        card = _read_json(path, p)
        if not isinstance(card, dict):
            continue
        for key in WORK_FIELDS_REQUIRED:
            if not card.get(key):
                p.append(f"{where}: '{key}' is required")
        for key in ("summary_ka", "features_ka", "exam_focus_ka"):
            if card.get(key) and not (isinstance(card[key], list) and all(_ka(x) for x in card[key])):
                p.append(f"{where}: '{key}' must be a list of Georgian paragraphs")
        for key in ("theme_ka", "idea_ka"):
            if card.get(key) and not _ka(card[key]):
                p.append(f"{where}: '{key}' must be Georgian text")
        ctx = card.get("context_ka")
        if ctx is not None and not (isinstance(ctx, list) and ctx and all(_ka(x) for x in ctx)):
            p.append(f"{where}: 'context_ka' must be a list of Georgian paragraphs")
        if card.get("note_ka") is not None and not _ka(card["note_ka"]):
            p.append(f"{where}: 'note_ka' must be Georgian text")
        for ch in card.get("characters", []):
            if not _ka(ch.get("name_ka")) or not _ka(ch.get("description_ka")):
                p.append(f"{where}: every character needs name_ka and description_ka")
        _check_sources(where, card.get("sources"), p)
        text = cards.texts.get(wid)
        for q in card.get("quotes", []):
            if not _ka(q.get("text_ka")):
                p.append(f"{where}: empty quotation")
                continue
            if text is None:
                p.append(f"{where}: quotation without a bundled text to verify it against")
            elif normalize_quote(q["text_ka"]) not in text["norm"]:
                p.append(f"{where}: quotation not found word for word in the text: «{q['text_ka'][:60]}»")
        cards.works[wid] = card
    if work_dir.is_dir():
        for path in work_dir.glob("*.json"):
            if path.stem not in program_works:
                p.append(f"georgian/works/{path.name}: not a program work id")

    # ------------------------------------------------------------ terms
    data = _read_json(folder / "terms.json", p) or {}
    for term, card in data.items():
        where = f"georgian/terms.json[{term}]"
        if term not in program_terms:
            p.append(f"{where}: not a program term")
            continue
        if not _ka(card.get("definition_ka")):
            p.append(f"{where}: definition_ka is required")
        ex_work = card.get("example_work")
        if ex_work is not None and ex_work not in program_works:
            p.append(f"{where}: example_work '{ex_work}' is not a program work")
        quote = card.get("example_quote_ka")
        if quote:
            text = cards.texts.get(ex_work or "")
            if text is None:
                p.append(f"{where}: example quotation needs a bundled text of its work")
            elif normalize_quote(quote) not in text["norm"]:
                p.append(f"{where}: example quotation not found word for word: «{quote[:60]}»")
        cards.terms[term] = card
    for term in program_terms:
        if term not in cards.terms:
            p.append(f"georgian/terms.json: definition for '{term}' is missing")
    return cards


# ---------------------------------------------------------------- the student's own texts
_SAFE_ID = re.compile(r"^[a-z0-9-]{1,80}$")


def user_text_path(texts_dir: Path, work_id: str) -> Path:
    if not _SAFE_ID.match(work_id):
        raise ValueError("bad work id")
    return texts_dir / "georgian" / f"{work_id}.md"


def read_user_text(texts_dir: Path, work_id: str) -> str | None:
    try:
        path = user_text_path(texts_dir, work_id)
        return path.read_text(encoding="utf-8") if path.is_file() else None
    except (OSError, ValueError, UnicodeDecodeError):
        return None
