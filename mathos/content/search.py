"""Global search across topics and formulas.

Georgian is heavily inflected (სამკუთხედი → სამკუთხედის → სამკუთხედში), so
plain substring matching misses obvious hits. We use a small, predictable
approach instead of a heavy stemmer:

* normalise (lower-case, unify symbols: ² → ^2, π → pi, strip punctuation)
* tokens match if equal, or if one is a prefix of the other and the shared
  part is long enough (≥ 4 letters, or the shorter word minus a 1–2 letter
  case ending)
* numbers must match exactly ("sin 30" must not find "sin 3")

Scoring favours name > alias > summary and whole-phrase hits.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from mathos.content.models import ContentLibrary

_PUNCT = re.compile(r"[^\w\s^+\-*/=]", re.UNICODE)
_SYMBOLS = str.maketrans({"²": "^2", "³": "^3", "π": "pi", "−": "-", "√": " sqrt "})
_SPLIT = re.compile(r"[\s,;:()\[\]{}=+*/\\-]+")


def normalize(text: str) -> str:
    text = text.lower().translate(_SYMBOLS)
    text = text.replace("ტგ", "tg")
    text = _PUNCT.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    return [t for t in _SPLIT.split(normalize(text)) if t]


def tokens_match(query: str, word: str) -> bool:
    if query == word:
        return True
    if query.isdigit() or word.isdigit():
        return False
    short, long_ = sorted((query, word), key=len)
    if not long_.startswith(short[: max(1, len(short) - 2)]):
        return False
    shared = len(short) - (0 if long_.startswith(short) else 2)
    return shared >= 4 or (long_.startswith(short) and len(short) >= 3 and query == short)


@dataclass
class _Doc:
    kind: str           # 'formula' | 'topic'
    id: str
    title: str
    subtitle: str
    fields: list[tuple[float, str, list[str]]]  # (weight, normalized text, tokens)
    payload: dict[str, Any]


class SearchIndex:
    def __init__(self, library: ContentLibrary) -> None:
        self._docs: list[_Doc] = []
        for f in library.formulas.values():
            raw = f.raw
            cat = library.categories.get(f.category_id)
            texts = [
                (5.0, f.name_ka),
                *((4.0, a) for a in f.aliases),
                (2.0, f.latex.replace("\\", " ")),
                (1.0, raw.get("when_to_use_ka", "")),
            ]
            self._docs.append(self._make("formula", f.id, f.name_ka, cat.name_ka if cat else "",
                                         texts, f.summary()))
        for t in library.topics.values():
            cat = library.categories[t.category_id]
            texts = [(5.0, t.name_ka), *((4.0, a) for a in t.aliases), (1.5, t.summary_ka)]
            self._docs.append(self._make("topic", t.id, t.name_ka, cat.name_ka, texts, t.to_dict()))

    @staticmethod
    def _make(kind, doc_id, title, subtitle, texts, payload) -> _Doc:
        fields = [(w, normalize(s), tokenize(s)) for w, s in texts if s]
        return _Doc(kind, doc_id, title, subtitle, fields, payload)

    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        q_norm = normalize(query)
        q_tokens = tokenize(query)
        if not q_tokens:
            return []
        results = []
        for doc in self._docs:
            score = 0.0
            for weight, text, tokens in doc.fields:
                if q_norm and q_norm == text:
                    score += weight * 4
                elif len(q_norm) >= 3 and q_norm in text:
                    score += weight * 2
                matched = sum(1 for q in q_tokens if any(tokens_match(q, w) for w in tokens))
                if matched:
                    coverage = matched / len(q_tokens)
                    score += weight * coverage * (1.5 if coverage == 1 else 0.6)
            if score > 0:
                if doc.kind == "formula":
                    score *= 1.1
                results.append((score, doc))
        results.sort(key=lambda pair: (-pair[0], pair[1].title))
        return [
            {"kind": d.kind, "id": d.id, "title": d.title, "subtitle": d.subtitle,
             "score": round(s, 2), "item": d.payload}
            for s, d in results[:limit]
        ]
