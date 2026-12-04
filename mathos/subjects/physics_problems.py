"""Physics stage f7: problems of positions 38–41 (``content/physics/problems.json``, built by ``tools/ph_problems_build.py``).

A problem has a condition (``text_ka`` with ``$…$`` math), an optional figure and questions; each question's model
solution is a list of steps worth 1 point each (as in NAEC's scoring schemes). The automatic first estimate only looks
for the final answer (``check.values`` — a number, also in the form ``2·10⁻⁴``; or ``check.keys`` — a symbolic answer such
as ``3T0``) and then gives the question's last step; whether the way to the answer is shown, the student decides in
the self-assessment (or the AI examiner does) — that is the score that counts.
"""

from __future__ import annotations

import re
from typing import Any

POSITIONS = {"38": 3, "39": 5, "40": 5, "41": 5}
RULES_KA = [
    "ამოხსნაში აუცილებლად უნდა ჩანდეს პასუხის მიღების გზა — კანონი ან ფორმულა და გამოთვლა. მხოლოდ რიცხვი არ შეფასდება.",
    "შეფასების სქემაში ამოხსნის ყოველი ნაბიჯი 1 ქულაა; ნაბიჯი ითვლება, თუ ის შენს ამოხსნაში ჩანს (სხვა სწორი გზითაც).",
    "თუ წინა პუნქტში სიდიდე შეცდომით იპოვე, მაგრამ შემდეგ პუნქტში სწორი გზით გამოიყენე, ამ პუნქტის ქულა ჩაითვლება (თუ ამოცანის შენიშვნა სხვას არ ამბობს).",
    "პასუხში მიუთითე ერთეული; სიდიდეები SI სისტემაში გადაიყვანე.",
]
_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
_SCI = re.compile(r"(\d+(?:[.,]\d+)?)\s*[·*×xX⋅]\s*10\s*\^?\s*\(?\s*([−-]?\d+)\s*\)?")
_NUM = re.compile(r"[−-]?\d{1,3}(?:[  ]\d{3})+(?:[.,]\d+)?|[−-]?\d+(?:[.,]\d+)?")


def _f(s: str) -> float | None:
    try:
        return float(s.replace(" ", "").replace(" ", "").replace(",", ".").replace("−", "-"))
    except ValueError:
        return None


def numbers(text: Any) -> list[float]:
    """Every number in a free answer: '2·10⁻⁴', '2*10^-4', '1,2', '285 600', '−32'."""
    s = re.sub(r"10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: "10^" + m.group(1).translate(_SUP), str(text or ""))
    out: list[float] = []
    for m in _SCI.finditer(s):
        a, e = _f(m.group(1)), _f(m.group(2))
        if a is not None and e is not None:
            out.append(a * 10 ** e)
    for m in _NUM.findall(_SCI.sub(" ", s)):
        x = _f(m)
        if x is not None:
            out.append(x)
    return out


def _norm(text: str) -> str:
    t = str(text or "").translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")).lower()
    return re.sub(r"[\s·*⋅_{}()\\$]", "", t).replace("dfrac", "").replace("frac", "")


def estimate_question(q: dict[str, Any], answer: str) -> dict[str, Any]:
    a = answer or ""
    if not a.strip():
        return {"points": 0, "found_ka": [], "note_ka": "პასუხი ცარიელია."}
    chk = q.get("check") or {}
    found = False
    if chk.get("values"):
        got = numbers(a)
        found = any(abs(x - v) <= max(abs(v) * 0.01, 1e-12) for x in got for v in chk["values"])
    if not found and chk.get("keys"):
        na = _norm(a)
        found = any(_norm(k) in na for k in chk["keys"])
    if not chk:
        return {"points": 0, "found_ka": [], "note_ka": "ავტომატური შემოწმება აქ არ არის — შეადარე ნიმუშს."}
    steps = len(q["model_ka"])
    if found:
        return {"points": 1 if steps > 1 else q["points"], "found_ka": ["სწორი პასუხი"],
                "note_ka": "საბოლოო პასუხი სწორია — " + ("ქულა მხოლოდ ბოლო ნაბიჯზე დაგეწერა; შეამოწმე, ჩანს თუ არა წინა ნაბიჯებიც." if steps > 1 else
                                                     "შეამოწმე, ჩანს თუ არა ამოხსნის გზა (მის გარეშე ქულა არ ჩაითვლება).")}
    return {"points": 0, "found_ka": [], "note_ka": "სწორი საბოლოო პასუხი ვერ ვიპოვე — ნიმუშს ნაბიჯ-ნაბიჯ შეადარე: სწორი ნაბიჯებიც ქულაა."}


def estimate(problem: dict[str, Any], answers: list[str]) -> list[dict[str, Any]]:
    return [estimate_question(q, answers[i] if i < len(answers) else "") for i, q in enumerate(problem["questions"])]


def model(problem: dict[str, Any]) -> list[dict[str, Any]]:
    notes = " ".join(problem.get("notes_ka") or [])
    return [{"items_ka": q["model_ka"], "hint_ka": notes if i == len(problem["questions"]) - 1 and notes else ""}
            for i, q in enumerate(problem["questions"])]


def position_name(points: int) -> str:
    return "38" if points == 3 else "39–41"


def public(problem: dict[str, Any], topic_name: str = "") -> dict[str, Any]:
    return {"id": problem["id"], "points": problem["points"], "position": position_name(problem["points"]), "topic": problem["topic"],
            "topic_name_ka": topic_name, "title_ka": problem["title_ka"], "text_ka": problem["text_ka"], "figure": problem.get("figure"),
            "rules_ka": RULES_KA, "questions": [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"]} for q in problem["questions"]]}


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(re.search(r"[ა-ჿ]", text))


def _math_ok(text: str) -> bool:
    return text.count("$") % 2 == 0


def check(data: dict[str, Any], topics: set[str]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    out: dict[str, dict[str, Any]] = {}
    problems: list[str] = []
    for p in data.get("problems", []):
        pid = p.get("id")
        where = f"physics/problems.json: problem '{pid}'"
        if not pid or pid in out or p.get("points") not in (3, 5) or p.get("topic") not in topics:
            problems.append(f"{where}: needs a unique id, 3 or 5 points and a known topic")
            continue
        qs = p.get("questions") or []
        ok = _ka(p.get("title_ka")) and _ka(p.get("text_ka")) and _math_ok(p["text_ka"]) and bool(qs) \
            and sum(q.get("points", 0) for q in qs) == p["points"]
        for q in qs:
            m = q.get("model_ka") or []
            c = q.get("check")
            ok = ok and _ka(q.get("q_ka")) and _math_ok(q["q_ka"]) and isinstance(q.get("points"), int) and q["points"] == len(m) >= 1 \
                and all(_ka(s) and _math_ok(s) for s in m)
            if ok and c is not None:
                ok = bool(c.get("values") or c.get("keys")) and all(isinstance(v, (int, float)) for v in c.get("values", [])) \
                    and all(isinstance(k, str) and k for k in c.get("keys", []))
        fig = p.get("figure")
        if fig is not None and (not isinstance(fig, str) or not fig.lstrip().startswith("<svg") or "<script" in fig.lower()):
            ok = False
        if not ok:
            problems.append(f"{where}: needs Georgian texts, questions whose steps (1 point each) add up to {p.get('points')} points, and a plain <svg> figure")
            continue
        out[pid] = p
    for pts in (3, 5):
        if not any(p["points"] == pts for p in out.values()):
            problems.append(f"physics/problems.json: no {pts}-point problem")
    return out, problems
