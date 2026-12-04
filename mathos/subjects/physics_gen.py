"""Physics drill (stage f2), generated deterministically from the topic cards: terms, formulas, units, constants.

* ``terms`` — what a term means / which term fits a definition;
* ``formulas`` — what a formula gives / which formula gives a quantity (math is written ``$…$`` and drawn with KaTeX);
* ``units`` — the SI unit of a quantity / which quantity is measured in a unit (only for units that belong to one quantity);
* ``constants`` — the value of a constant.

Wrong options come from the same topic first, then from the others, and never repeat the right answer's text or
formula (the same period formula, for example, appears in two topics).
"""

from __future__ import annotations

import random
from typing import Any

from mathos.subjects.english_vocab import Exercise


def _m(tex: str) -> str:
    return f"${tex}$"


def _pick(pool_same: list[str], pool_other: list[str], bad: set[str], rng: random.Random, n: int = 3) -> list[str]:
    same = [x for x in dict.fromkeys(pool_same) if x not in bad]
    other = [x for x in dict.fromkeys(pool_other) if x not in bad and x not in same]
    rng.shuffle(same)
    rng.shuffle(other)
    out = (same + other)[:n]
    if len(out) < n:
        raise ValueError(f"not enough wrong options (bad={sorted(bad)[:2]})")
    return out


def _value(tex: str) -> str:
    """The number of a constant without its symbol: "e \\approx 1{,}6…" → "1{,}6…" (the symbol would give the answer away)."""
    for sep in (r"\approx", "="):
        if sep in tex:
            return tex.rsplit(sep, 1)[1].strip()
    return tex


def _lhs(tex: str) -> str:
    """The quantity a formula gives — its left side, when it is a single symbol ("T", "E_k", "\\vec a")."""
    if "=" not in tex:
        return ""
    left = tex.split("=", 1)[0].strip()
    return left if len(left) <= 14 and " " not in left.replace("\\vec ", "") and "\\dfrac" not in left else ""


def _dot(s: str) -> str:
    s = s.strip()
    return s if s.endswith((".", "!", "?")) else s + "."


def build_drill(cards: list[dict[str, Any]]) -> dict[str, Exercise]:
    out: dict[str, Exercise] = {}

    def add(eid: str, topic: str, kind: str, q: str, answer: str, wrong: list[str], explain: str) -> None:
        out[eid] = Exercise(id=eid, topic=topic, q_en="", q_ka=q, answer=answer, wrong=tuple(wrong), explain_ka=_dot(explain), kind=kind)

    every = lambda key: [(c["id"], x) for c in cards for x in c.get(key, [])]  # noqa: E731
    terms, formulas, quants, consts = every("terms"), every("formulas"), every("quantities"), every("constants")
    unit_owners: dict[str, set[str]] = {}
    for _, q in quants:
        unit_owners.setdefault(q["unit_ka"], set()).add(q["name_ka"])

    for c in cards:
        cid = c["id"]

        def split(items: list[tuple[str, dict[str, Any]]], key: str) -> tuple[list[str], list[str]]:
            return [x[key] for k, x in items if k == cid], [x[key] for k, x in items if k != cid]

        for i, t in enumerate(c["terms"]):
            rng = random.Random(f"ph-term:{cid}:{i}")
            same, other = split(terms, "def_ka")
            twins = {x["def_ka"] for _, x in terms if x["term_ka"] == t["term_ka"]}
            add(f"{cid}:t2d:{i}", cid, "terms", f"რას ნიშნავს ტერმინი „{t['term_ka']}“?", t["def_ka"],
                _pick(same, other, twins | {t["def_ka"]}, rng), f"„{t['term_ka']}“ — {t['def_ka']}")
            same, other = split(terms, "term_ka")
            add(f"{cid}:d2t:{i}", cid, "terms", f"რომელ ტერმინს შეესაბამება განმარტება: «{t['def_ka']}»?", t["term_ka"],
                _pick(same, other, {t["term_ka"]}, rng), f"„{t['term_ka']}“ — {t['def_ka']}")
        for i, f in enumerate(c["formulas"]):
            rng = random.Random(f"ph-formula:{cid}:{i}")
            # the same formula elsewhere, or another formula for the same quantity (same left side, e.g. two "T = …"),
            # would make a second right answer
            lhs = _lhs(f["tex"])
            same_tex = {x["what_ka"] for _, x in formulas if x["tex"] == f["tex"] or (lhs and _lhs(x["tex"]) == lhs)}
            s1, o1 = split(formulas, "what_ka")
            add(f"{cid}:f2w:{i}", cid, "formulas", f"რას გამოსახავს ფორმულა {_m(f['tex'])}?", f["what_ka"],
                _pick(s1, o1, same_tex | {f["what_ka"]}, rng), f"{_m(f['tex'])} — {f['what_ka']}")
            texes = [(k, _m(x["tex"])) for k, x in formulas if x["what_ka"] != f["what_ka"] and not (lhs and _lhs(x["tex"]) == lhs)]
            add(f"{cid}:w2f:{i}", cid, "formulas", f"რომელი ფორმულით გამოისახება: {f['what_ka']}?", _m(f["tex"]),
                _pick([t for k, t in texes if k == cid], [t for k, t in texes if k != cid], {_m(f["tex"])}, rng),
                f"{f['what_ka']}: {_m(f['tex'])}")
        for i, q in enumerate(c["quantities"]):
            rng = random.Random(f"ph-unit:{cid}:{i}")
            s1, o1 = split(quants, "unit_ka")
            add(f"{cid}:q2u:{i}", cid, "units", f"რა არის SI სისტემაში სიდიდის „{q['name_ka']}“ ({_m(q['sym'])}) ერთეული?", q["unit_ka"],
                _pick(s1, o1, {q["unit_ka"]}, rng), f"{q['name_ka']} ({_m(q['sym'])}) იზომება ერთეულით: {q['unit_ka']}")
            if len(unit_owners[q["unit_ka"]]) == 1 and "უგანზომილებო" not in q["unit_ka"]:
                bad = {q["name_ka"]} | {x["name_ka"] for _, x in quants if x["unit_ka"] == q["unit_ka"]}
                s2, o2 = split(quants, "name_ka")
                add(f"{cid}:u2q:{i}", cid, "units", f"რომელი სიდიდე იზომება ერთეულით „{q['unit_ka']}“?", q["name_ka"],
                    _pick(s2, o2, bad, rng), f"{q['unit_ka']} — {q['name_ka']}-ის ერთეული")
        for i, k in enumerate(c.get("constants", [])):
            rng = random.Random(f"ph-const:{cid}:{i}")
            vals = [(kk, _m(_value(x["value"]))) for kk, x in consts]
            ans = _m(_value(k["value"]))
            add(f"{cid}:const:{i}", cid, "constants", f"რას უდრის: {k['what_ka']}?", ans,
                _pick([v for kk, v in vals if kk == cid], [v for kk, v in vals if kk != cid], {ans}, rng),
                f"{k['what_ka']}: {_m(k['value'])}")
    return out
