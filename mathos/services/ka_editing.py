"""Georgian stage 5: text-editing practice (exam task 1).

The student gets a text with seeded errors and rewrites it (in the editor the text is pre-filled; in
"exam mode" the field starts empty, as on the exam, where the whole text has to be copied out). A check
compares the rewrite with the corrected text (``georgian_editing.check``) and is stored in ``ka_edits``.

XP: 3 per point of *improvement* on that text — a point being a fixed error minus an unneeded change —
so re-submitting the same text gives nothing new, but every honest improvement counts. Every check counts
as study for the streak.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from mathos.core.clock import Clock
from mathos.core.errors import MathOSError, NotFoundError
from mathos.data.db import Database
from mathos.services.profile import ProfileService
from mathos.subjects.georgian import GeorgianLibrary
from mathos.subjects.georgian_editing import KINDS_KA, MAX_CHARS, EditingText, check

log = logging.getLogger(__name__)

XP_PER_POINT = 3
MODES = ("edit", "exam")


class KaEditingError(MathOSError):
    code = "editing"


def _net(fixed: int, extra: int) -> int:
    return max(0, fixed - extra)


class KaEditingService:
    def __init__(self, library: GeorgianLibrary, db: Database, profile: ProfileService, clock: Clock) -> None:
        self.lib = library
        self.db = db
        self.profile = profile
        self.clock = clock

    def _text(self, text_id: Any) -> EditingText:
        t = self.lib.editing.texts.get(str(text_id))
        if t is None:
            raise NotFoundError(str(text_id), message_ka="ტექსტი ვერ მოიძებნა.")
        return t

    def _best(self) -> dict[str, dict[str, Any]]:
        rows = self.db.query("SELECT text_id, COUNT(*) n, MAX(fixed - extra) best, MAX(submitted_at) last "
                             "FROM ka_edits GROUP BY text_id")
        return {r["text_id"]: {"attempts": int(r["n"]), "best": max(0, int(r["best"])), "last": r["last"]}
                for r in rows}

    # ------------------------------------------------------------ queries
    def list(self) -> dict[str, Any]:
        best = self._best()
        texts = []
        for t in sorted(self.lib.editing.texts.values(), key=lambda x: (x.level, x.title_ka)):
            b = best.get(t.id)
            texts.append({"id": t.id, "title_ka": t.title_ka, "level": t.level, "errors": len(t.errors),
                          "words": len(t.wrong_ka.split()), "attempts": b["attempts"] if b else 0,
                          "best": b["best"] if b else None, "last": b["last"] if b else None})
        done = sum(1 for x in texts if x["best"] is not None and x["best"] == x["errors"])
        return {"texts": texts, "kinds": KINDS_KA, "done": done,
                "exam": next((p for p in self.lib.exam_format.get("parts", []) if p["id"] == "editing"), None)}

    def text(self, text_id: Any) -> dict[str, Any]:
        t = self._text(text_id)
        b = self._best().get(t.id)
        ids = [x["id"] for x in self.list()["texts"]]
        i = ids.index(t.id)
        last = self.db.query_one("SELECT answer_text FROM ka_edits WHERE text_id = ? ORDER BY id DESC LIMIT 1",
                                 (t.id,)) if self.profile.exists() else None
        return {"id": t.id, "title_ka": t.title_ka, "level": t.level, "text_ka": t.wrong_ka,
                "error_count": len(t.errors), "kind_counts": t.kind_counts(), "kinds": KINDS_KA,
                "attempts": b["attempts"] if b else 0, "best": b["best"] if b else None,
                "last_answer": last["answer_text"] if last else None,
                "prev": ids[i - 1] if i > 0 else None, "next": ids[i + 1] if i + 1 < len(ids) else None}

    # ------------------------------------------------------------ checking
    def submit(self, text_id: Any, answer: Any, mode: Any = "edit", time_ms: Any = 0) -> dict[str, Any]:
        self.profile.require()
        t = self._text(text_id)
        if not isinstance(answer, str) or not answer.strip():
            raise KaEditingError("empty", message_ka="ჯერ გადაწერე ტექსტი — ველი ცარიელია.")
        if len(answer) > MAX_CHARS:
            raise KaEditingError("too long", message_ka="ტექსტი ძალიან გრძელია.")
        mode = mode if mode in MODES else "edit"
        try:
            time_ms = max(0, min(int(time_ms), 24 * 3600 * 1000))
        except (TypeError, ValueError):
            time_ms = 0
        res = check(t, answer)
        prev = self._best().get(t.id)
        net = _net(res["fixed"], res["extra_count"])
        gain = net - (prev["best"] if prev else 0)
        xp = XP_PER_POINT * gain if res["complete"] and gain > 0 else 0
        self.profile.register_study_day()
        missed = [e["index"] for e in res["errors"] if not e["fixed"]]
        with self.db.transaction() as tx:
            tx.execute("INSERT INTO ka_edits (text_id, submitted_at, study_day, mode, fixed, total, extra, answer_text, "
                       "missed_json, time_ms, xp_awarded) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                       (t.id, self.clock.now_iso(), self.profile.today().isoformat(), mode, res["fixed"], res["total"],
                        res["extra_count"], answer, json.dumps(missed), time_ms, xp))
        level = self.profile.add_xp(xp) if xp else None
        self.profile.log("ka_editing", t.id, {"fixed": res["fixed"], "total": res["total"],
                                              "extra": res["extra_count"], "xp": xp})
        for e in res["errors"]:
            topic = self.lib.lang.topics.get(e["topic"] or "")
            e["topic_title_ka"] = topic["title_ka"] if topic else None
            e["route"] = f"/ka/language/{e['topic']}" if topic else None
        return {**res, "id": t.id, "title_ka": t.title_ka, "pieces": t.pieces, "xp": xp, "level": level,
                "best_before": prev["best"] if prev else None, "net": net, "message_ka": self._message(res)}

    @staticmethod
    def _message(res: dict[str, Any]) -> str:
        if not res["complete"]:
            return ("ტექსტი სრულად არ არის გადაწერილი. გამოცდაზე ნაშრომი, რომელშიც მხოლოდ ცალკეული ფორმები ან "
                    "რამდენიმე წინადადებაა, არ ფასდება — გადაწერე მთელი ტექსტი.")
        if res["fixed"] == res["total"] and not res["extra_count"]:
            return "შესანიშნავია! ყველა შეცდომა გაასწორე და ახალი არ დაგიშვია."
        parts = [f"გაასწორე {res['fixed']} შეცდომა {res['total']}-დან."]
        if res["extra_count"]:
            parts.append(f"{res['extra_count']} ადგილას ტექსტი შეცვალე იქ, სადაც შეცდომა არ იყო — "
                         "გამოცდაზე ახალი შეცდომაც აკლებს ქულას.")
        return " ".join(parts)

    def history(self, text_id: Any) -> list[dict[str, Any]]:
        t = self._text(text_id)
        rows = self.db.query("SELECT submitted_at, mode, fixed, total, extra, xp_awarded FROM ka_edits "
                             "WHERE text_id = ? ORDER BY id DESC LIMIT 20", (t.id,))
        return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        best = self._best()
        texts = self.lib.editing.texts
        return {"texts": len(texts), "tried": len(best),
                "done": sum(1 for tid, b in best.items() if tid in texts and b["best"] == len(texts[tid].errors))}
