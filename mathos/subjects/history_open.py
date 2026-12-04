"""History stages h6–h7: the open exam tasks — 37 (analysis and evaluation of an event, 5 points) and 38 (a written
historical source with ten questions, 14 points).

``events.json`` and ``sources.json`` hold, besides the task, a model answer and *key elements* per question: short
word stems (e.g. "ოსმალ" for any form of "ოსმალეთი"). ``estimate_*`` gives an automatic first estimate by finding those
elements in the student's answer — only a hint: the student confirms or corrects it against the model answer and
NAEC's rules (self-assessment), or asks the AI examiner. Matching ignores the old letters' spelling (ჴ = ხ, ჳ = ვ…).
"""

from __future__ import annotations

import re
from typing import Any

_OLD = str.maketrans({"ჴ": "ხ", "ჳ": "ვ", "ჲ": "ი", "ჵ": "ო", "ჶ": "ფ", "ჷ": "ე", "ჸ": "ი"})
_WORD = re.compile(r"[\wა-ჿ]+")
ARG_MARKERS = ("რადგან", "რამეთუ", "იმიტომ", "ვინაიდან", "რომ ", "რის გამოც", "ამიტომ", "რადგანაც", "—", "შედეგად", "რის შედეგადაც")

EVENT_RULES_KA = [
    "37.1. ჩაითვლება მხოლოდ კონკრეტული მიზეზი ან შედეგი; ზოგადი პასუხი არ ფასდება. პასუხი ფაქტობრივ შეცდომას არ უნდა შეიცავდეს.",
    "37.2 და 37.3. ფასდება მხოლოდ დასახელება + ლოგიკური არგუმენტი, ფაქტობრივი შეცდომის გარეშე. მხოლოდ დასახელება (არგუმენტის გარეშე) — 0 ქულა.",
    "37.4. 0 ქულა, თუ: მოტანილია მხოლოდ ანალოგია არგუმენტების გარეშე; ან მხოლოდ არგუმენტები, ანალოგიის დასახელების გარეშე; ან ანალოგია და "
    "არგუმენტები ერთმანეთს არ შეესაბამება. თითო შესაბამისი არგუმენტი — 1 ქულა.",
]


def norm(text: Any) -> str:
    return str(text or "").lower().translate(_OLD)


def words(text: Any) -> int:
    return len(_WORD.findall(str(text or "")))


def has_key(text: str, keys: list[str]) -> bool:
    t = norm(text)
    return any(norm(k) in t for k in keys if k)


def _argued(text: str) -> bool:
    t = norm(text)
    return words(text) >= 10 or (words(text) >= 6 and any(m in t for m in ARG_MARKERS))


# ---------------------------------------------------------------- task 37
def estimate_event(event: dict[str, Any], answers: list[str]) -> list[dict[str, Any]]:
    a = [(answers[i] if i < len(answers) else "") or "" for i in range(4)]
    out: list[dict[str, Any]] = []
    cause = next((c for c in event["causes"] if has_key(a[0], c["keys"])), None)
    out.append({"points": 1 if cause and words(a[0]) >= 3 else 0,
                "found_ka": [cause["text_ka"]] if cause else [],
                "note_ka": ("" if cause else "ნიმუშის მიზეზებიდან ვერცერთი ვიპოვე. თუ სხვა კონკრეტული, სწორი მიზეზი დაწერე — ქულა თვითონ დაუწერე.")
                if words(a[0]) else "პასუხი ცარიელია."})
    for k, side in ((1, "positive"), (2, "negative")):
        who = next((w for w in event[side] if has_key(a[k], w["keys"])), None)
        argued = _argued(a[k])
        note = ("პასუხი ცარიელია." if not words(a[k]) else
                "დასახელება კარგია, მაგრამ არგუმენტი სუსტი ან არ ჩანს — უთხარი, რატომ." if who and not argued else
                "" if who else "ნიმუშში ასეთი მხარე ვერ ვიპოვე — შეამოწმე, კონკრეტულია და დასაბუთებულია თუ არა.")
        out.append({"points": 1 if who and argued else 0, "found_ka": [who["who_ka"]] if who else [], "note_ka": note})
    analogy = next((x for x in event["analogies"] if has_key(a[3], x["keys"])), None)
    n = words(a[3])
    pts = 0 if not analogy else 2 if n >= 18 else 1 if n >= 10 else 0
    out.append({"points": pts, "found_ka": [analogy["name_ka"]] if analogy else [],
                "note_ka": ("პასუხი ცარიელია." if not n else
                            "ანალოგია დასახელებულია; შეამოწმე, ორივე არგუმენტი შეესაბამება თუ არა მოვლენას." if analogy and pts == 2 else
                            "ანალოგია დასახელებულია, მაგრამ ორი არგუმენტი არ ჩანს." if analogy else
                            "ნიმუშის ანალოგიებიდან ვერცერთი ვიპოვე — თუ სხვა შესაბამისი მოვლენა დაასახელე, თვითონ შეაფასე.")})
    return out


# ---------------------------------------------------------------- task 38
def estimate_source(source: dict[str, Any], answers: list[str]) -> list[dict[str, Any]]:
    out = []
    for i, q in enumerate(source["questions"]):
        a = (answers[i] if i < len(answers) else "") or ""
        hits = [k for k in q["keys"] if has_key(a, k)]
        pts = min(q["points"], len(hits)) if words(a) else 0
        note = ("პასუხი ცარიელია." if not words(a) else
                "ეს შენი მოსაზრების კითხვაა: ავტომატური შეფასება მხოლოდ მინიშნებაა — ნიმუშს შეადარე." if q.get("own") else
                "" if pts == q["points"] else "ნიმუშის ზოგი ელემენტი ვერ ვიპოვე — შეამოწმე, სხვა სიტყვებით ხომ არ დაწერე.")
        out.append({"points": pts, "found": len(hits), "note_ka": note})
    return out


# ---------------------------------------------------------------- loading
def _ka(text: Any) -> bool:
    return isinstance(text, str) and bool(re.search(r"[ა-ჿ]", text))


def check_events(data: dict[str, Any], sections: set[str]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    out, problems = {}, []
    for e in data.get("events", []):
        eid = e.get("id")
        where = f"history/events.json: event '{eid}'"
        if not eid or eid in out or e.get("section") not in sections:
            problems.append(f"{where}: needs a unique id and a known section")
            continue
        qs = e.get("questions", [])
        ok = (_ka(e.get("event_ka")) and [q.get("n") for q in qs] == ["37.1", "37.2", "37.3", "37.4"]
              and [q.get("points") for q in qs] == [1, 1, 1, 2] and all(_ka(q.get("q_ka")) for q in qs))
        for side in ("causes", "positive", "negative", "analogies"):
            items = e.get(side) or []
            ok = ok and bool(items) and all(x.get("keys") and all(isinstance(k, str) and k for k in x["keys"]) for x in items)
        ok = ok and all(len(x.get("args_ka", [])) == 2 for x in e.get("analogies", []))
        if not ok:
            problems.append(f"{where}: needs the event, four questions (1+1+1+2 points) and causes/positive/negative/analogies with keys")
            continue
        out[eid] = e
    return out, problems


def check_sources(data: dict[str, Any], sections: set[str]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    out, problems = {}, []
    for s in data.get("sources", []):
        sid = s.get("id")
        where = f"history/sources.json: source '{sid}'"
        if not sid or sid in out or s.get("section") not in sections:
            problems.append(f"{where}: needs a unique id and a known section")
            continue
        qs = s.get("questions", [])
        ok = (len(qs) == 10 and sum(q.get("points", 0) for q in qs) == 14 and all(q.get("points") in (1, 2) for q in qs)
              and all(_ka(q.get("q_ka")) and _ka(q.get("model_ka")) and q.get("keys") for q in qs)
              and len(s.get("paragraphs", [])) >= 2 and str(s.get("url", "")).startswith("https://") and _ka(s.get("author_ka")))
        if not ok:
            problems.append(f"{where}: needs a text, an author, a source URL and ten questions worth 14 points with model answers and keys")
            continue
        out[sid] = s
    return out, problems


def event_public(e: dict[str, Any]) -> dict[str, Any]:
    return {"id": e["id"], "section": e["section"], "event_ka": e["event_ka"], "questions": e["questions"], "rules_ka": EVENT_RULES_KA}


def event_model(e: dict[str, Any]) -> list[dict[str, Any]]:
    """What to show after the answer: the model elements per question."""
    return [
        {"items_ka": [c["text_ka"] for c in e["causes"]], "hint_ka": e.get("general_ka", "")},
        {"items_ka": [f"{p['who_ka']} — {p['why_ka']}" for p in e["positive"]]},
        {"items_ka": [f"{p['who_ka']} — {p['why_ka']}" for p in e["negative"]]},
        {"items_ka": [f"{a['name_ka']}: 1) {a['args_ka'][0]} 2) {a['args_ka'][1]}" for a in e["analogies"]]},
    ]


def source_public(s: dict[str, Any]) -> dict[str, Any]:
    keep = ("id", "section", "title_ka", "author_ka", "work_ka", "edition_ka", "url", "intro_ka", "paragraphs", "glossary")
    return {**{k: s[k] for k in keep if k in s},
            "questions": [{"n": q["n"], "q_ka": q["q_ka"], "points": q["points"], "own": q.get("own", False)} for q in s["questions"]]}


def source_model(s: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"items_ka": [q["model_ka"]]} for q in s["questions"]]
