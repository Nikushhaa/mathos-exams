"""Geography stage g7: the open tasks 28–37 (``content/geography/open.json``, built by ``tools/geo_open_build.py``).

Each task is one position of the test with its points (28 → 3 … 37 → 6). A question has a model answer and, for the
automatic first estimate, one of four check kinds (see the builder): ``text`` (key element groups; ``per`` elements
= 1 point), ``num`` (a number within ``tol``), ``set`` (exactly these numbers), ``pick`` (one letter). The estimate is
only a hint — the student's self-assessment (or the AI examiner's points) is the score that counts.
"""

from __future__ import annotations

import re
from typing import Any

from mathos.subjects.history_open import has_key, words

POINTS = {"28": 3, "29": 1, "30": 1, "31": 2, "32": 2, "33": 2, "34": 3, "35": 4, "36": 8, "37": 6}
TYPE_NAMES = {
    "28": "ტოპოგრაფიული რუკა", "29": "გამოთვლა გრაფიკებით", "30": "გრაფიკის წაკითხვა", "31": "საფრთხის რუკა",
    "32": "სტიქიური მოვლენა (ილუსტრაცია)", "33": "წარსულის გარემო და კოორდინატები", "34": "დემოგრაფიული პირამიდები",
    "35": "პოლიტიკური რუკა", "36": "ენერგეტიკა: ოთხი დიაგრამა", "37": "საქართველოს რეგიონი",
}
KINDS = ("text", "num", "set", "pick")
RULES_KA = [
    "არასწორი, არასრული, ფაქტობრივი შეცდომის შემცველი ან კითხვის პირობის შეუსაბამო პასუხი 0 ქულით ფასდება.",
    "გამოთვლის ამოცანებში აუცილებლად უნდა ჩანდეს გამოთვლის პროცესი — მხოლოდ რიცხვი არ ჩაითვლება.",
    "ორქულიან კითხვაში ცალ-ცალკე ფასდება ორი ელემენტი (მაგ. ტენდენცია და მისი ახსნა).",
    "თუ სწორ პასუხთან ერთად არასწორსაც დაწერ, ქულა არ ჩაითვლება.",
]
_NUM = re.compile(r"[−-]?\d{1,3}(?:[  ]\d{3})+(?:[.,]\d+)?|[−-]?\d+(?:[.,]\d+)?")
_LETTER = re.compile(r"(?<![A-Za-z])([A-E])(?![A-Za-z])")


def numbers(text: Any) -> list[float]:
    out = []
    for m in _NUM.findall(str(text or "")):
        s = m.replace(" ", "").replace(" ", "").replace(",", ".").replace("−", "-")
        try:
            out.append(float(s))
        except ValueError:
            pass
    return out


def estimate_question(q: dict[str, Any], answer: str) -> dict[str, Any]:
    a = answer or ""
    if not words(a) and not numbers(a) and not _LETTER.search(a):
        return {"points": 0, "found_ka": [], "note_ka": "პასუხი ცარიელია."}
    kind = q["kind"]
    if kind == "num":
        ok = any(abs(x - q["value"]) <= q["tol"] for x in numbers(a))
        return {"points": q["points"] if ok else 0, "found_ka": [],
                "note_ka": ("რიცხვი სწორია — შეამოწმე, ჩანს თუ არა გამოთვლის პროცესი (მის გარეშე ქულა არ ჩაითვლება)." if ok else
                            "სწორი რიცხვი ვერ ვიპოვე — ნიმუშის გამოთვლას შეადარე.")}
    if kind == "set":
        got = {int(x) for x in re.findall(r"\d+", a)}
        ok = got == set(q["answer"])
        return {"points": q["points"] if ok else 0, "found_ka": [],
                "note_ka": "" if ok else "ციფრების ჩამონათვალი ნიმუშს არ ემთხვევა (ზედმეტი ან გამოტოვებული ციფრი 0 ქულაა)."}
    if kind == "pick":
        got = set(_LETTER.findall(a))
        ok = got == {q["letter"]}
        return {"points": q["points"] if ok else 0, "found_ka": [],
                "note_ka": "" if ok else "სწორი ასო ვერ ვიპოვე (ან რამდენიმე ასოა დასახელებული) — დაასაბუთე და შეადარე ნიმუშს."}
    hits = [g for g in q["keys"] if has_key(a, g)]
    pts = min(q["points"], len(hits) // q.get("per", 1))
    need = q["points"] * q.get("per", 1)
    return {"points": pts, "found_ka": [g[0] for g in hits][:6],
            "note_ka": "" if pts == q["points"] else
            ("ნიმუშის ელემენტები ვერ ვიპოვე — თუ სხვა სიტყვებით სწორად დაწერე, ქულა თვითონ დაუწერე." if not hits else
             f"ნაპოვნია {len(hits)} ელემენტი {need}-დან — შეამოწმე, სრულია თუ არა პასუხი.")}


def estimate(task: dict[str, Any], answers: list[str]) -> list[dict[str, Any]]:
    return [estimate_question(q, answers[i] if i < len(answers) else "") for i, q in enumerate(task["questions"])]


def model(task: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"items_ka": [q["model_ka"]]} for q in task["questions"]]


def public(task: dict[str, Any], figures: dict[str, str]) -> dict[str, Any]:
    return {"id": task["id"], "type": task["type"], "type_name_ka": TYPE_NAMES[task["type"]], "topic": task["topic"],
            "title_ka": task["title_ka"], "intro_ka": task["intro_ka"], "table": task.get("table"),
            "figures": [figures[f] for f in task["figures"]], "points": POINTS[task["type"]], "rules_ka": RULES_KA,
            "questions": [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "kind": q["kind"]} for q in task["questions"]]}


def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(re.search(r"[ა-ჿ]", text))


def check(data: dict[str, Any], topics: set[str], read_svg: Any) -> tuple[dict[str, dict[str, Any]], dict[str, str], list[str]]:
    """Validates open.json; ``read_svg(path)`` returns the SVG text or None. Returns tasks, figures, problems."""
    tasks: dict[str, dict[str, Any]] = {}
    figures: dict[str, str] = {}
    problems: list[str] = []
    for t in data.get("tasks", []):
        tid = t.get("id")
        where = f"geography/open.json: task '{tid}'"
        if not tid or tid in tasks or t.get("type") not in POINTS or t.get("topic") not in topics:
            problems.append(f"{where}: needs a unique id, a type 28–37 and a known topic")
            continue
        qs = t.get("questions", [])
        ok = _ka(t.get("title_ka")) and _ka(t.get("intro_ka")) and qs and sum(q.get("points", 0) for q in qs) == POINTS[t["type"]]
        for q in qs:
            k = q.get("kind")
            ok = ok and _ka(q.get("q_ka")) and _ka(q.get("model_ka")) and k in KINDS and isinstance(q.get("points"), int) and q["points"] >= 1
            if ok and k == "text":
                ok = bool(q.get("keys")) and all(g and all(isinstance(x, str) and x for x in g) for g in q["keys"]) \
                    and len(q["keys"]) >= q["points"] * q.get("per", 1)
            elif ok and k == "num":
                ok = isinstance(q.get("value"), (int, float)) and isinstance(q.get("tol"), (int, float)) and q["tol"] >= 0
            elif ok and k == "set":
                ok = bool(q.get("answer")) and all(isinstance(x, int) for x in q["answer"])
            elif ok and k == "pick":
                ok = q.get("letter") in (q.get("letters") or [])
        if not ok:
            problems.append(f"{where}: needs Georgian texts and questions with model answers and checks, worth {POINTS.get(t['type'])} points")
            continue
        bad_fig = False
        for f in t.get("figures", []):
            if f not in figures:
                svg = read_svg(f)
                if svg is None or not svg.lstrip().startswith("<svg") or "<script" in svg.lower():
                    bad_fig = True
                    break
                figures[f] = svg
        if bad_fig:
            problems.append(f"{where}: a figure is missing or is not a plain <svg>")
            continue
        tasks[tid] = t
    for typ in POINTS:
        if not any(t["type"] == typ for t in tasks.values()):
            problems.append(f"geography/open.json: no task of type {typ}")
    return tasks, figures, problems
