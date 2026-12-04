"""Optional AI review of an essay (Georgian or English) through the Anthropic API, with the student's own API key.

Nothing leaves the computer unless the student has saved a key *and* presses "AI review" for an essay. The
key lives in ``<user data>/ai.json`` (never in settings or backups) and is never sent back to the UI in full.

The model is asked to grade by the ten official criteria and to answer in JSON; the reply is validated
(known criteria only, points clamped to 0…max, the formal rules of the exam applied again here) so that a
malformed or over-generous answer cannot produce an impossible score. The result is clearly labelled as an
estimate — it is not the exam's grading.
"""

from __future__ import annotations

import json
import logging
import os
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

from mathos.core.errors import MathOSError

log = logging.getLogger(__name__)

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
DEFAULT_MODEL = "claude-sonnet-5-5"
MODELS = ("claude-sonnet-5-5", "claude-opus-5-5", "claude-haiku-5-5")
TIMEOUT_S = 120

Transport = Callable[[str, dict[str, str], bytes, int], tuple[int, bytes]]


class AiError(MathOSError):
    code = "ai"


def _urllib_transport(url: str, headers: dict[str, str], body: bytes, timeout: int) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read() or b""


class AiKeyStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> dict[str, str]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("key"), str):
                model = data.get("model") if data.get("model") in MODELS else DEFAULT_MODEL
                return {"key": data["key"], "model": model}
        except (OSError, ValueError):
            pass
        return {}

    def status(self) -> dict[str, Any]:
        d = self.load()
        key = d.get("key", "")
        return {"configured": bool(key), "model": d.get("model", DEFAULT_MODEL), "models": list(MODELS),
                "masked": (key[:7] + "…" + key[-4:]) if len(key) > 14 else ("…" if key else "")}

    def save(self, key: Any, model: Any = None) -> dict[str, Any]:
        key = key.strip() if isinstance(key, str) else ""
        if not re.fullmatch(r"sk-ant-[A-Za-z0-9_\-]{20,200}", key):
            raise AiError("bad key", message_ka="გასაღები არასწორი ფორმატისაა (იწყება „sk-ant-“-ით).")
        model = model if model in MODELS else DEFAULT_MODEL
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"key": key, "model": model}), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, self.path)
        return self.status()

    def clear(self) -> dict[str, Any]:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass
        return self.status()


SYSTEM = """You are an experienced examiner of the Georgian Unified National Exams (Georgian language and literature).
You grade task 12, the essay, strictly by the official criteria given below, as a fair human examiner would.
Rules of the exam: an essay of 150 words or fewer gets 0 for criteria VIII, IX and X; an essay whose reasoning
is only four or five sentences is not graded at all (all criteria 0).
Write every comment in Georgian, short and concrete, quoting the student's words where useful.
For criteria IX (morphology, orthography, syntax) and X (punctuation) count the errors and list them.
Answer with ONE JSON object and nothing else, in this shape:
{"criteria":[{"id":"I","points":2,"comment_ka":"..."}, ... all ten ...],
 "errors":[{"quote":"exact words from the essay","fix":"corrected form","kind":"IX or X or VIII","explain_ka":"..."}],
 "strengths_ka":["..."], "improve_ka":["..."], "summary_ka":"..."}"""


def build_request(essay: str, statement: str, task: str, passage: str, criteria: list[dict[str, Any]],
                  words: int) -> str:
    crit_txt = "\n".join(
        f"{c['id']}. {c['name_ka']} (0–{c['max']}): " + " | ".join(f"{lv['points']} — {lv['text_ka']}" for lv in c["levels"])
        for c in criteria)
    return (f"CRITERIA (official NAEC scheme):\n{crit_txt}\n\n"
            f"TASK: {statement} {task}\n\nTEXT THE ESSAY IS ABOUT:\n{passage}\n\n"
            f"STUDENT'S ESSAY ({words} words):\n<<<\n{essay}\n>>>")


def parse_reply(text: str, criteria: list[dict[str, Any]], enough_words: bool, gradable: bool) -> dict[str, Any]:
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        raise AiError("no json", message_ka="AI-ს პასუხი ვერ წავიკითხე. სცადე თავიდან.")
    try:
        data = json.loads(m.group(0))
    except ValueError as exc:
        raise AiError("bad json", message_ka="AI-ს პასუხი ვერ წავიკითხე. სცადე თავიდან.") from exc
    given = {str(c.get("id")): c for c in data.get("criteria", []) if isinstance(c, dict)}
    rows, total = [], 0
    for c in criteria:
        g = given.get(c["id"], {})
        try:
            pts = int(g.get("points"))
        except (TypeError, ValueError):
            pts = 0
        pts = max(0, min(c["max"], pts))
        if (c.get("needs_150") and not enough_words) or not gradable:
            pts = 0
        total += pts
        rows.append({"id": c["id"], "name_ka": c["name_ka"], "max": c["max"], "points": pts,
                     "comment_ka": str(g.get("comment_ka", ""))[:800]})
    errors = [{"quote": str(e.get("quote", ""))[:200], "fix": str(e.get("fix", ""))[:200],
               "kind": str(e.get("kind", ""))[:10], "explain_ka": str(e.get("explain_ka", ""))[:400]}
              for e in data.get("errors", [])[:40] if isinstance(e, dict)]
    def strs(key: str) -> list[str]:
        return [str(x)[:400] for x in data.get(key, [])[:8] if isinstance(x, (str, int, float))]
    return {"criteria": rows, "total": total, "max": sum(c["max"] for c in criteria), "errors": errors,
            "strengths_ka": strs("strengths_ka"), "improve_ka": strs("improve_ka"),
            "summary_ka": str(data.get("summary_ka", ""))[:1500]}


SYSTEM_EN = """You are an experienced examiner of the Georgian Unified National Exams in English (level B1).
You grade task 7, the opinion essay (120-170 words), by the two official criteria given below, as a fair human
examiner would: Fluency (task completion, clarity, arguments, examples, coherence) and Accuracy (grammar,
vocabulary, spelling, punctuation), each 0-8, using the bands.
Rules of the exam: fewer than 110 words gives at most 4 per criterion, 60 words or fewer at most 2; words after the
170th are not read; writing one's own or someone else's name gives 0; a memorised general text is not rewarded.
Write every comment in Georgian, short and concrete; quote the student's words in English where useful.
Count the grammar errors and list them (with the correction).
Answer with ONE JSON object and nothing else, in this shape:
{"criteria":[{"id":"fluency","points":6,"comment_ka":"..."},{"id":"accuracy","points":5,"comment_ka":"..."}],
 "errors":[{"quote":"exact words from the essay","fix":"corrected form","kind":"grammar|vocabulary|spelling|punctuation","explain_ka":"..."}],
 "strengths_ka":["..."], "improve_ka":["..."], "summary_ka":"..."}"""


def build_request_en(essay: str, prompt: str, criteria: list[dict[str, Any]], words: int) -> str:
    crit_txt = "\n".join(f"{c['id']} (0-{c['max']}): " + " | ".join(f"{b['range']} — {b['text_ka']}" for b in c["bands"])
                         for c in criteria)
    return (f"CRITERIA (NAEC, bands in Georgian):\n{crit_txt}\n\nTASK: {prompt}\n\n"
            f"STUDENT'S ESSAY ({words} words):\n<<<\n{essay}\n>>>")


def parse_reply_en(text: str, criteria: list[dict[str, Any]], cap: int) -> dict[str, Any]:
    """Like ``parse_reply`` for the English essay: points clamped to 0…max and to the length cap."""
    shaped = [{"id": c["id"], "name_ka": c["name_ka"], "max": c["max"]} for c in criteria]
    res = parse_reply(text, shaped, True, True)
    total = 0
    for row in res["criteria"]:
        row["points"] = min(row["points"], cap)
        total += row["points"]
    res["total"] = total
    return res


SYSTEM_HI = """You are an experienced examiner of the Georgian Unified National Exams in history (NAEC). You grade open
answers written in Georgian by a school student. For every question you get the question, its maximum points, the
official scoring rules where they exist, and a model answer with acceptable elements — the model is one correct
option, not the only one: any specific, factually correct answer that the rules accept earns the points.
Be strict on facts: a factual error, a general answer where a specific one is asked, or a missing argument where an
argument is required earns 0 for that part. Never give more than the maximum.
Reply with ONE JSON object only, no other text:
{"items": [{"n": "<question number>", "points": <integer>, "comment_ka": "<one or two sentences in Georgian: what was right, what is missing or wrong>"}],
 "summary_ka": "<two or three sentences in Georgian: the main advice>"}"""


SYSTEM_GEO = SYSTEM_HI.replace("in history (NAEC)", "in geography (NAEC)") + """
For calculation questions the result counts only if the calculation process is shown; a correct process with a slip in
the final number earns 0. Values read from a figure (map, chart, table) are described in the task text."""

SYSTEM_PH = SYSTEM_HI.replace("in history (NAEC)", "in physics (NAEC)") + """
These are physics problems (positions 38–41). The way to the answer must be shown: a bare number earns nothing. The model
solution is split into steps worth 1 point each — give a point for every step the student's solution contains (a law or
formula applied correctly, a correct intermediate result), by any correct method. If an earlier part was found wrongly but
is then used correctly, the later step counts. Formulas may be written in plain text (e.g. v^2/(2a), 2·10^-4). Math in the
model is LaTeX between $ signs."""


def build_request_hi(task_ka: str, context: str, items: list[dict[str, Any]], answers: list[str]) -> str:
    lines = [f"TASK: {task_ka}", "", context.strip(), ""]
    for q, a in zip(items, answers):
        lines += [f"QUESTION {q['n']} (max {q['points']} points): {q['q_ka']}",
                  f"RULES: {q.get('rules_ka', '')}" if q.get("rules_ka") else "",
                  f"MODEL ANSWER / ACCEPTABLE ELEMENTS: {q['model_ka']}",
                  f"STUDENT ANSWER: {a.strip() or '(empty)'}", ""]
    return "\n".join(line for line in lines if line is not None)


def parse_reply_hi(text: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise AiError("bad reply", message_ka="AI-ს პასუხი ვერ წავიკითხე — სცადე თავიდან.")
    try:
        data = json.loads(m.group(0))
    except ValueError as exc:
        raise AiError("bad reply", message_ka="AI-ს პასუხი ვერ წავიკითხე — სცადე თავიდან.") from exc
    got = {str(x.get("n")): x for x in data.get("items", []) if isinstance(x, dict)}
    out = []
    for q in items:
        x = got.get(q["n"], {})
        try:
            pts = int(x.get("points", 0))
        except (TypeError, ValueError):
            pts = 0
        out.append({"n": q["n"], "points": max(0, min(q["points"], pts)), "comment_ka": str(x.get("comment_ka", ""))[:600]})
    return {"items": out, "points": sum(i["points"] for i in out), "summary_ka": str(data.get("summary_ka", ""))[:1200]}


class AiReviewer:
    def __init__(self, store: AiKeyStore, transport: Transport | None = None) -> None:
        self.store = store
        self.transport = transport or _urllib_transport

    def review(self, *, essay: str, statement: str, task: str, passage: str, criteria: list[dict[str, Any]],
               words: int, enough_words: bool, gradable: bool) -> dict[str, Any]:
        text, model = self._ask(SYSTEM, build_request(essay, statement, task, passage, criteria, words))
        result = parse_reply(text, criteria, enough_words, gradable)
        result["model"] = model
        return result

    def review_en(self, *, essay: str, prompt: str, criteria: list[dict[str, Any]], words: int, cap: int) -> dict[str, Any]:
        text, model = self._ask(SYSTEM_EN, build_request_en(essay, prompt, criteria, words))
        result = parse_reply_en(text, criteria, cap)
        result["model"] = model
        return result

    def review_hi(self, *, task_ka: str, context: str, items: list[dict[str, Any]], answers: list[str]) -> dict[str, Any]:
        text, model = self._ask(SYSTEM_HI, build_request_hi(task_ka, context, items, answers))
        return {**parse_reply_hi(text, items), "model": model}

    def review_geo(self, *, task_ka: str, context: str, items: list[dict[str, Any]], answers: list[str]) -> dict[str, Any]:
        text, model = self._ask(SYSTEM_GEO, build_request_hi(task_ka, context, items, answers))
        return {**parse_reply_hi(text, items), "model": model}

    def review_ph(self, *, task_ka: str, context: str, items: list[dict[str, Any]], answers: list[str]) -> dict[str, Any]:
        text, model = self._ask(SYSTEM_PH, build_request_hi(task_ka, context, items, answers))
        return {**parse_reply_hi(text, items), "model": model}

    def _ask(self, system: str, content: str) -> tuple[str, str]:
        cfg = self.store.load()
        if not cfg.get("key"):
            raise AiError("no key", message_ka="AI-შეფასებისთვის ჯერ შეიყვანე შენი Anthropic API გასაღები პარამეტრებში.")
        body = json.dumps({"model": cfg["model"], "max_tokens": 4000, "system": system,
                           "messages": [{"role": "user", "content": content}]}).encode("utf-8")
        headers = {"x-api-key": cfg["key"], "anthropic-version": API_VERSION, "content-type": "application/json"}
        try:
            status, raw = self.transport(API_URL, headers, body, TIMEOUT_S)
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            log.warning("AI review: network error %s", exc)
            raise AiError("network", message_ka="ინტერნეტთან კავშირი ვერ დამყარდა. შეამოწმე კავშირი და სცადე თავიდან.") from exc
        if status in (401, 403):
            raise AiError("auth", message_ka="API გასაღები არ მიიღეს (არასწორია ან გაუქმებულია).")
        if status == 429:
            raise AiError("rate", message_ka="მოთხოვნების ლიმიტი ამოიწურა — ცოტა ხანში სცადე.")
        if status >= 400:
            log.warning("AI review: HTTP %s %s", status, raw[:300])
            raise AiError(f"http {status}", message_ka=f"AI-სერვისმა შეცდომა დააბრუნა ({status}).")
        try:
            reply = json.loads(raw.decode("utf-8"))
            text = "".join(b.get("text", "") for b in reply.get("content", []) if b.get("type") == "text")
        except (ValueError, AttributeError) as exc:
            raise AiError("bad reply", message_ka="AI-ს პასუხი ვერ წავიკითხე.") from exc
        return text, cfg["model"]
