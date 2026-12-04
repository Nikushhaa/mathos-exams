"""English stage e7: the essay (exam task 7 — 16 points: Fluency 8 + Accuracy 8, 120–170 words).

``content/english/essay.json`` holds self-written opinion prompts in the exam's style, useful linking language
with Georgian notes and tips. The criteria, bands and rules come from ``exam_format.json`` (NAEC guide).

``analyze`` gives hints, not a grade: the word count the way the exam counts (articles and prepositions are
words; a contraction or a hyphenated word is one), sentences and paragraphs, what the exam's length rules mean
for this text (under 110 words → at most 4 per criterion; 60 or fewer → at most 2; words after the 170th are
not read), linking words used, whether an opinion is stated, words repeated too often, capitalised words that
might be a personal name (a name gives 0) and slips a pattern can recognise reliably (alot, becouse, lower-case
"i", "he don't", "informations" …). The argument and most grammar are left to the self-assessment or the
optional AI review.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

WORD = re.compile(r"[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*")
_SENT_END = re.compile(r"[.!?]+[\"'”’)]*(?=\s|$)")
_KA = re.compile(r"[ა-ჿ]")
MIN_WORDS, MAX_WORDS, LOW_WORDS, TINY_WORDS = 120, 170, 110, 60

LINKERS = ["first of all", "firstly", "secondly", "thirdly", "finally", "in addition", "moreover", "furthermore",
           "what is more", "besides", "however", "on the other hand", "although", "even though", "while", "whereas",
           "despite", "in spite of", "for example", "for instance", "such as", "because", "because of", "since",
           "therefore", "as a result", "that is why", "so that", "in conclusion", "to sum up", "all in all",
           "in my opinion", "i believe", "i think", "as far as i am concerned", "also", "but", "so", "unless"]
OPINION = re.compile(r"\b(in my (opinion|view)|i (strongly )?(believe|think|feel|agree|disagree)|as far as i am concerned|"
                     r"personally|i am (sure|convinced))\b", re.I)
STOP = set("""a an the and or but so if of to in on at by for with from as is are was were be been being am do does did
have has had not no it its this that these those there their they them he she his her we our you your i me my mine
can could will would should must may might very more most much many some any all also than then when what which who
whom whose why how because about into over after before just only other such even well like people think""".split())
PROPER_OK = set("""I English Georgia Georgian Georgians Tbilisi Batumi Kutaisi Europe European America American Britain British
England London Internet Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July
August September October November December Christmas Easter TV OK""".split())

# Slips that are wrong wherever they occur: (pattern, found, fix, Georgian explanation, grammar topic or None)
SLIPS = [
    (r"\balot\b", "alot", "a lot", "ორი სიტყვაა: a lot.", "spelling"),
    (r"\bbecouse\b|\bbecuase\b|\bbecase\b", None, "because", "მართლწერა: because.", "spelling"),
    (r"\buntill\b", "untill", "until", "until — ერთი l-ით.", "spelling"),
    (r"\bwich\b", "wich", "which", "მართლწერა: which.", "spelling"),
    (r"\bfreinds?\b", None, "friend(s)", "მართლწერა: friend (i e-ს წინ).", "spelling"),
    (r"\bbeleive[sd]?\b", None, "believe", "მართლწერა: believe.", "spelling"),
    (r"\brecieve[sd]?\b", None, "receive", "მართლწერა: receive (e i-ს წინ c-ს შემდეგ).", "spelling"),
    (r"\bdefinately\b", "definately", "definitely", "მართლწერა: definitely.", "spelling"),
    (r"\bgoverment\b", "goverment", "government", "მართლწერა: government.", "spelling"),
    (r"\benviroment\b", "enviroment", "environment", "მართლწერა: environment.", "spelling"),
    (r"\btommorow\b|\btomorow\b", None, "tomorrow", "მართლწერა: tomorrow.", "spelling"),
    (r"\bneccessary\b|\bnecesary\b", None, "necessary", "მართლწერა: necessary (ერთი c, ორი s).", "spelling"),
    (r"\bthats\b", "thats", "that's", "აპოსტროფი: that's = that is.", "spelling"),
    (r"\bdont\b", "dont", "don't", "აპოსტროფი: don't.", "spelling"),
    (r"\bdoesnt\b", "doesnt", "doesn't", "აპოსტროფი: doesn't.", "spelling"),
    (r"\bdidnt\b", "didnt", "didn't", "აპოსტროფი: didn't.", "spelling"),
    (r"\bisnt\b", "isnt", "isn't", "აპოსტროფი: isn't.", "spelling"),
    (r"\bim\b", "im", "I'm", "I'm = I am: დიდი I და აპოსტროფი.", "spelling"),
    (r"(?<![A-Za-z'’])i(?![A-Za-z'’])", "i", "I", "ნაცვალსახელი I ყოველთვის დიდი ასოთი იწერება.", "spelling"),
    (r"\b(he|she|it) don'?t\b", None, "doesn't", "მე-3 პირის მხოლობითში — doesn't.", "sentences"),
    (r"\b(he|she|it) have\b", None, "has", "მე-3 პირის მხოლობითში — has.", "verbs"),
    (r"\bpeoples\b", "peoples", "people", "people უკვე მრავლობითია („ხალხები“ — მხოლოდ „ერები“ მნიშვნელობით).", "nouns"),
    (r"\binformations\b", "informations", "information", "information უთვლადია.", "nouns"),
    (r"\badvices\b", "advices", "advice", "advice უთვლადია.", "nouns"),
    (r"\bhomeworks\b", "homeworks", "homework", "homework უთვლადია.", "nouns"),
    (r"\bchildrens\b", "childrens", "children", "children უკვე მრავლობითია.", "nouns"),
    (r"\bmore (better|worse|bigger|easier|cheaper|faster)\b", None, "better / worse …", "ორმაგი შედარებითი: more + -er ერთად არ იხმარება.", "adjectives"),
    (r"\bmost (best|worst)\b", None, "best / worst", "ორმაგი უფროობითი.", "adjectives"),
    (r"\bdiscuss about\b", "discuss about", "discuss", "discuss წინდებულს არ საჭიროებს: discuss a problem.", "prepositions"),
    (r"\bexplain me\b", "explain me", "explain to me", "explain something to somebody.", "prepositions"),
    (r"\bin the internet\b", "in the internet", "on the internet", "ინტერნეტთან — on.", "prepositions"),
    (r"\bdepends? of\b", None, "depend on", "depend on.", "prepositions"),
    (r"\bshould to\b|\bmust to\b|\bcan to\b", None, "should / must / can + ფუძე", "მოდალური ზმნის შემდეგ to არ იწერება.", "verbs"),
]
_AUX = {"does", "did", "do", "can", "could", "will", "would", "should", "must", "may", "might", "to", "let", "make", "why",
        "doesn't", "didn't", "won't", "can't"}


@dataclass
class EssayBank:
    note_ka: str = ""
    task_en: str = ""
    prompts: dict[str, dict[str, Any]] = field(default_factory=dict)
    useful: list[dict[str, Any]] = field(default_factory=list)
    tips_ka: list[str] = field(default_factory=list)


def load_essay(folder: Path, problems: list[str]) -> EssayBank:
    bank = EssayBank()
    where = "english/essay.json"
    try:
        data = json.loads((folder / "essay.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"{where}: file not found")
        return bank
    except (OSError, json.JSONDecodeError) as exc:
        problems.append(f"{where}: invalid JSON ({exc})")
        return bank
    bank.note_ka = data.get("note_ka", "")
    bank.task_en = data.get("task_en", "")
    if not _KA.search(bank.note_ka) or not bank.task_en:
        problems.append(f"{where}: note_ka (who wrote it) and task_en are required")
    for p in data.get("prompts", []):
        pid = p.get("id")
        if not pid or pid in bank.prompts or not p.get("prompt_en") or not _KA.search(p.get("topic_ka", "")):
            problems.append(f"{where}: prompt '{pid}' needs a unique id, the prompt and a Georgian topic")
            continue
        bank.prompts[pid] = p
    for g in data.get("useful", []):
        if not _KA.search(g.get("title_ka", "")) or not all(i.get("en") and _KA.search(i.get("ka", "")) for i in g.get("items", [])):
            problems.append(f"{where}: useful-language group '{g.get('title_ka')}' needs English items with Georgian notes")
            continue
        bank.useful.append(g)
    bank.tips_ka = [t for t in data.get("tips_ka", []) if _KA.search(t)]
    return bank


# ---------------------------------------------------------------- analysis

def words(text: str) -> list[re.Match]:
    return list(WORD.finditer(text or ""))


def count_words(text: str) -> int:
    return len(words(text))


def _sentences(text: str) -> list[str]:
    parts = _SENT_END.split(text or "")
    return [s.strip() for s in parts if len(WORD.findall(s)) >= 2]


def _context(text: str, start: int, end: int) -> str:
    a = max(0, text.rfind(" ", 0, max(0, start - 30)) + 1)
    b = text.find(" ", min(len(text), end + 30))
    return ("…" if a > 0 else "") + text[a:b if b != -1 else len(text)].strip() + ("…" if b != -1 else "")


def caps_for(n_words: int, n_sentences: int) -> tuple[int, str | None]:
    """The highest points per criterion the exam's length rules allow, and why."""
    if n_words == 0 or n_sentences <= 1:
        return 0, "ერთი წინადადება ან ცარიელი ფურცელი 0 ქულით ფასდება."
    if n_words <= TINY_WORDS:
        return 2, f"{TINY_WORDS} სიტყვამდე ტექსტი თითო კრიტერიუმში მაქსიმუმ 2 ქულას იღებს."
    if n_words < LOW_WORDS:
        return 4, f"{LOW_WORDS} სიტყვაზე ნაკლები თხზულება თითო კრიტერიუმში მაქსიმუმ 4 ქულას იღებს."
    return 8, None


def analyze(text: str) -> dict[str, Any]:
    text = text or ""
    ws = words(text)
    n = len(ws)
    sents = _sentences(text)
    paragraphs = [p for p in re.split(r"\n\s*\n|\n", text) if len(WORD.findall(p)) >= 3]
    cap, cap_why = caps_for(n, len(sents))
    lower = " " + re.sub(r"\s+", " ", text.lower()) + " "
    linkers = [w for w in LINKERS if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", lower)]
    opinion = bool(OPINION.search(text))
    counts = Counter(m.group(0).lower() for m in ws if len(m.group(0)) >= 4 and m.group(0).lower() not in STOP)
    repeated = [{"word": w, "times": c} for w, c in counts.most_common() if c >= 5][:6]

    # capitalised words in the middle of a sentence that might be a person's name
    names = []
    for s in sents:
        toks = WORD.findall(s)
        for t in toks[1:]:
            if t[0].isupper() and t not in PROPER_OK and not t.isupper() and t not in names:
                names.append(t)

    slips = []
    for pat, found, fix, why, topic in SLIPS:
        for m in re.finditer(pat, text, flags=0 if found == "i" else re.I):
            word = m.group(0)
            before = WORD.findall(text[max(0, m.start() - 20):m.start()])
            if pat.startswith(r"\b(he|she|it)") and before and before[-1].lower() in _AUX:
                continue                                   # "does it have", "why don't he …" are not this slip
            slips.append({"found": word, "fix": fix, "why_ka": why, "topic": topic, "context": _context(text, m.start(), m.end())})
            if len([x for x in slips if x["fix"] == fix]) >= 3:
                break
    # sentences that start with a small letter
    for s in sents:
        first = s.lstrip("\"'“‘(")[:1]
        if first.isalpha() and first.islower():
            slips.append({"found": s[:25] + ("…" if len(s) > 25 else ""), "fix": "დიდი ასო", "topic": "spelling",
                          "why_ka": "წინადადება დიდი ასოთი იწყება.", "context": s[:80]})

    notes = []
    if n == 0:
        notes.append(("bad", "ტექსტი ცარიელია."))
    elif n < MIN_WORDS:
        notes.append(("bad" if n < LOW_WORDS else "warn",
                      f"{n} სიტყვაა — საჭიროა 120–170. " + (cap_why or "120-მდე ცოტა გაკლია: დაამატე კიდევ ერთი არგუმენტი ან მაგალითი.")))
    elif n > MAX_WORDS:
        notes.append(("warn", f"{n} სიტყვაა — 170-ის შემდეგ ტექსტი არ ფასდება (იწყება სიტყვიდან „{ws[MAX_WORDS].group(0)}“). "
                              "შეამოკლე: ზედმეტი შესავალი ან გამეორებული აზრი ამოიღე."))
    else:
        notes.append(("good", f"{n} სიტყვა — მოცულობა სწორია (120–170)."))
    if cap_why and n >= LOW_WORDS:
        notes.append(("bad", cap_why))
    notes.append(("good", "საკუთარი აზრი გამოთქმულია.") if opinion else
                 ("warn", "საკუთარი აზრი აშკარად არ ჩანს — დაწერე, მაგ., „In my opinion, …“ ან „I believe that …“."))
    distinct = [x for x in linkers if x not in ("but", "so", "also", "i think")]
    notes.append(("good", f"დამაკავშირებელი სიტყვები: {', '.join(linkers)}.") if len(distinct) >= 3 else
                 ("warn", "დამაკავშირებელი სიტყვები ცოტაა" + (f" ({', '.join(linkers)})" if linkers else "") +
                  ". გამოიყენე, მაგ., First of all, However, For example, As a result, In conclusion."))
    if len(paragraphs) < 2 and n >= LOW_WORDS:
        notes.append(("warn", "ტექსტი ერთ აბზაცშია. აბზაცები არ ფასდება, მაგრამ აზრის მიყოლას აადვილებს."))
    if sents and n / len(sents) > 30:
        notes.append(("warn", "წინადადებები ძალიან გრძელია (საშუალოდ 30 სიტყვაზე მეტი) — დაყავი მოკლე წინადადებებად."))
    if repeated:
        notes.append(("warn", "ზოგი სიტყვა ხშირად მეორდება: " + ", ".join(f"{r['word']} ×{r['times']}" for r in repeated) +
                      ". სცადე სინონიმი ან ნაცვალსახელი."))
    if names:
        notes.append(("warn", "დიდი ასოთი დაწერილი სიტყვები: " + ", ".join(names[:8]) +
                      ". თუ რომელიმე ადამიანის სახელია — ამოიღე: სახელის დაწერა 0 ქულას იწვევს."))
    return {"words": n, "sentences": len(sents), "paragraphs": len(paragraphs), "cap": cap, "cap_ka": cap_why,
            "enough_words": n >= MIN_WORDS, "over_limit": n > MAX_WORDS,
            "linkers": linkers, "opinion": opinion, "repeated": repeated, "names": names[:8], "slips": slips[:30],
            "notes": [{"level": lv, "text_ka": t} for lv, t in notes]}


def score_self(criteria: list[dict[str, Any]], chosen: Any, cap: int) -> dict[str, Any]:
    rows, total = [], 0
    chosen = chosen if isinstance(chosen, dict) else {}
    for c in criteria:
        v = chosen.get(c["id"])
        v = v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= c["max"] else None
        pts = min(v, cap) if v is not None else 0
        total += pts
        rows.append({"id": c["id"], "name_ka": c["name_ka"], "max": c["max"], "chosen": v, "points": pts})
    return {"rows": rows, "total": total, "max": sum(c["max"] for c in criteria), "cap": cap,
            "complete": all(r["chosen"] is not None for r in rows)}
