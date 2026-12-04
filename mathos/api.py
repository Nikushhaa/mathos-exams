"""The API facade — the ONLY surface the UI can call.

In the desktop window, pywebview exposes the public methods of :class:`Api`
as ``window.pywebview.api.<name>(...)``. In ``--dev`` mode the same object is
served over a local HTTP bridge. Every method returns a JSON-serialisable
envelope::

    {"ok": true,  "data": ...}
    {"ok": false, "error": {"code": "...", "message_ka": "..."}}

so the UI handles errors uniformly and an exception never crashes the window.
Attributes that pywebview must NOT expose are kept private (leading underscore).
"""

from __future__ import annotations

import functools
import inspect
import logging
from pathlib import Path
from typing import Any, Callable, Protocol

from mathos.app import Application
from mathos.core.config import Settings
from mathos.core.errors import BadRequestError, MathOSError, NotFoundError
from mathos.generators import by_topic
from mathos.mathcore.answers import AnswerSpec, check_answer
from mathos.mathcore.calculator import calculate as run_calculator
from mathos.services.backup import BackupService

log = logging.getLogger(__name__)

RESET_CONFIRMATION = "წაშლა"
VIEW_KINDS = {"topic": "view_topic", "formula": "view_formula"}


class SaveDialog(Protocol):
    def ask_save_path(self, default_name: str) -> Path | None: ...


BAD_REQUEST = {"ok": False, "error": {"code": "bad_request",
                                      "message_ka": "მოთხოვნა არასწორად არის შედგენილი."}}


def _endpoint(func: Callable[..., Any]) -> Callable[..., dict[str, Any]]:
    signature = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(self: "Api", *args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            signature.bind(self, *args, **kwargs)
        except TypeError:
            log.info("API %s: wrong arguments", func.__name__)
            return BAD_REQUEST
        try:
            return {"ok": True, "data": func(self, *args, **kwargs)}
        except MathOSError as exc:
            log.info("API %s: %s", func.__name__, exc)
            return {"ok": False, "error": {"code": exc.code, "message_ka": exc.message_ka}}
        except Exception:  # noqa: BLE001 — last line of defence for the UI
            log.exception("API %s failed", func.__name__)
            return {"ok": False, "error": {"code": "internal",
                                           "message_ka": "მოულოდნელი შეცდომა. დეტალები ჩაიწერა ჟურნალში."}}

    wrapper.__mathos_endpoint__ = True  # type: ignore[attr-defined]
    return wrapper


def _key(value: Any) -> str:
    """An id coming from the UI: only strings/numbers are meaningful."""
    return value if isinstance(value, str) else (str(value) if isinstance(value, int) and not isinstance(value, bool) else "")


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise BadRequestError("expected object", message_ka="მოთხოვნა არასწორად არის შედგენილი.")
    return value


def _documents_dir() -> Path:
    for candidate in (Path.home() / "Documents", Path.home() / "Документы", Path.home()):
        if candidate.is_dir():
            return candidate
    return Path.home()


class Api:
    def __init__(self, app: Application, save_dialog: SaveDialog | None = None) -> None:
        self._app = app
        self._save_dialog = save_dialog

    def _set_save_dialog(self, dialog: SaveDialog | None) -> None:
        self._save_dialog = dialog

    # ------------------------------------------------------------------ meta
    @_endpoint
    def app_info(self) -> dict[str, Any]:
        a = self._app
        return {
            "version": a.version,
            "phase": a.phase,
            "data_dir": str(a.paths.user_data),
            "content": a.content.stats(),
            "content_ok": a.validation.ok,
            "content_errors": a.validation.errors[:20],
            "has_profile": a.profile.exists(),
            "native_dialogs": self._save_dialog is not None,
            "notices_ka": list(a.notices_ka),
            "subject": a.settings.subject,
            "ask_subject_on_start": a.settings.ask_subject_on_start,
        }

    @_endpoint
    def log_client_error(self, message: str, source: str = "") -> bool:
        log.error("UI error (%s): %s", source, str(message)[:2000])
        return True

    # -------------------------------------------------------------- settings
    @_endpoint
    def get_settings(self) -> dict[str, Any]:
        return self._app.settings.to_dict()

    @_endpoint
    def save_settings(self, values: dict[str, Any]) -> dict[str, Any]:
        merged = {**self._app.settings.to_dict(), **_dict(values)}
        settings = Settings.from_dict(merged)
        self._app.settings_store.save(settings)
        self._app.settings = settings
        return settings.to_dict()

    # --------------------------------------------------------------- profile
    @_endpoint
    def get_profile(self) -> dict[str, Any] | None:
        p = self._app.profile
        return p.summary() if p.exists() else None

    @_endpoint
    def create_profile(self, name: str, daily_goal: int = 10) -> dict[str, Any]:
        return self._app.profile.create(name, daily_goal)

    @_endpoint
    def update_profile(self, values: dict[str, Any]) -> dict[str, Any]:
        values = _dict(values)
        return self._app.profile.update(name=values.get("name"), daily_goal=values.get("daily_goal"))

    @_endpoint
    def heartbeat(self, seconds: int) -> dict[str, Any] | None:
        p = self._app.profile
        if not p.exists():
            return None
        result = p.heartbeat(seconds)
        result["new_achievements"] = self._app.achievements.evaluate()
        result["streak"] = p.effective_streak()
        return result

    @_endpoint
    def log_view(self, kind: str, ref_id: str) -> bool:
        """Remember what was studied (feeds 'continue learning' and recommendations)."""
        p = self._app.profile
        kind, ref_id = _key(kind), _key(ref_id)
        activity_kind = VIEW_KINDS.get(kind)
        if not activity_kind or not p.exists():
            return False
        known = self._app.content.topics if kind == "topic" else self._app.content.formulas
        if ref_id not in known:
            return False
        last = self._app.repos.activity.recent(limit=1, kinds=(activity_kind,))
        if last and last[0]["ref_id"] == ref_id and last[0]["study_day"] == p.today().isoformat():
            return True  # same page again today — no duplicate entry
        p.log(activity_kind, ref_id)
        if kind == "formula":
            self._app.reviews.add(ref_id)          # studied today → first recall tomorrow
        return True

    @_endpoint
    def get_dashboard(self) -> dict[str, Any]:
        self._app.profile.require()
        new = self._app.achievements.evaluate()
        data = self._app.dashboard.build()
        data["new_achievements"] = new
        return data

    @_endpoint
    def get_achievements(self) -> list[dict[str, Any]]:
        return self._app.achievements.overview()

    # ----------------------------------------------------------------- backup
    @_endpoint
    def export_progress(self) -> dict[str, Any] | None:
        """Save a JSON backup. Native window: asks where; otherwise saves to Documents."""
        self._app.profile.require()
        name = BackupService.default_export_name(self._app.clock.now())
        if self._save_dialog is not None:
            target = self._save_dialog.ask_save_path(name)
            if target is None:
                return None  # cancelled
        else:
            target = _documents_dir() / name
        path = self._app.backups.export_to(Path(target))
        self._app.profile.log("export")
        return {"path": str(path)}

    @_endpoint
    def import_progress(self, text: str) -> dict[str, Any]:
        result = self._app.backups.import_text(str(text or ""))
        self._app.settings = self._app.settings_store.load()
        if self._app.profile.exists():
            self._app.profile.log("import")
        return result

    @_endpoint
    def reset_progress(self, confirmation: str) -> dict[str, Any]:
        if str(confirmation).strip() != RESET_CONFIRMATION:
            raise MathOSError("not confirmed", message_ka=f"დასადასტურებლად ჩაწერე სიტყვა «{RESET_CONFIRMATION}».")
        return self._app.backups.reset()

    @_endpoint
    def list_backups(self) -> list[dict[str, Any]]:
        return [{"name": p.name, "size": p.stat().st_size} for p in self._app.backups.snapshots()[:30]]

    # --------------------------------------------------------------- content
    @_endpoint
    def get_curriculum(self) -> list[dict[str, Any]]:
        tree = self._app.content.curriculum_tree()
        if self._app.profile.exists():
            table = {r["topic_id"]: r for r in self._app.stats.topic_table()}
            for cat in tree:
                for t in cat["topics"]:
                    row = table.get(t["id"])
                    t["mastery"] = row["mastery"] if row else 0.0
                    t["attempts"] = row["attempts"] if row else 0
        return tree

    @_endpoint
    def get_topic(self, topic_id: str) -> dict[str, Any]:
        lib = self._app.content
        topic_id = _key(topic_id)
        topic = lib.topics.get(topic_id)
        if topic is None:
            raise NotFoundError(topic_id, message_ka="თემა ვერ მოიძებნა.")
        category = lib.categories[topic.category_id]
        unlocks = [t.to_dict() for t in lib.topics.values() if topic_id in t.prerequisites]
        return {
            **topic.to_dict(),
            "category": {"id": category.id, "name_ka": category.name_ka},
            "prerequisite_topics": [lib.topics[p].to_dict() for p in topic.prerequisites],
            "unlocks": unlocks,
            "formula_cards": [f.summary() for f in lib.formulas_of_topic(topic_id)],
            "has_practice": topic_id in by_topic(),
            "generator_count": len(by_topic().get(topic_id, [])),
        }

    @_endpoint
    def list_formulas(self, category_id: str | None = None) -> list[dict[str, Any]]:
        formulas = self._app.content.formulas.values()
        if category_id:
            formulas = [f for f in formulas if f.category_id == category_id]
        return sorted((f.summary() for f in formulas), key=lambda s: (s["category_id"], s["name_ka"]))

    @_endpoint
    def get_formula(self, formula_id: str) -> dict[str, Any]:
        lib = self._app.content
        formula_id = _key(formula_id)
        formula = lib.formulas.get(formula_id)
        if formula is None:
            raise NotFoundError(formula_id, message_ka="ფორმულა ვერ მოიძებნა.")
        return {
            **formula.raw,
            "related_cards": [lib.formulas[r].summary() for r in formula.related if r in lib.formulas],
            "topic_cards": [lib.topics[t].to_dict() for t in formula.topics if t in lib.topics],
            "in_review": self._app.profile.exists() and self._app.reviews.in_deck(formula_id),
        }

    @_endpoint
    def search(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Searches the subject that is open (mathematics: topics + formulas; Georgian: works, authors, terms)."""
        text, n = str(query or "")[:200], max(1, min(_int(limit, 20), 50))
        if self._app.settings.subject == "georgian":
            return self._app.georgian.search(text, limit=n)
        if self._app.settings.subject == "english":
            return self._app.english.search(text, limit=n)
        if self._app.settings.subject == "history":
            return self._app.history.search(text, limit=n)
        if self._app.settings.subject == "geography":
            return self._app.geography.search(text, limit=n)
        if self._app.settings.subject == "physics":
            return self._app.physics.search(text, limit=n)
        return self._app.search.search(text, limit=n)

    # -------------------------------------------------------------- subjects
    @_endpoint
    def list_subjects(self) -> dict[str, Any]:
        s = self._app.settings
        return {"subjects": [x.to_dict() for x in self._app.subjects.subjects],
                "current": s.subject, "ask_on_start": s.ask_subject_on_start}

    @_endpoint
    def select_subject(self, subject_id: str) -> dict[str, Any]:
        subject = self._app.subjects.get(_key(subject_id))
        if subject is None:
            raise NotFoundError(str(subject_id), message_ka="ასეთი საგანი არ არსებობს.")
        if not subject.available:
            raise BadRequestError("subject not available",
                                  message_ka=f"„{subject.name_ka}“ ჯერ მზად არ არის — დაემატება მოგვიანებით.")
        settings = Settings.from_dict({**self._app.settings.to_dict(), "subject": subject.id})
        self._app.settings_store.save(settings)
        self._app.settings = settings
        return subject.to_dict()

    # ------------------------------------------------- History (Phase 27+)
    @_endpoint
    def hi_overview(self) -> dict[str, Any]:
        a = self._app
        c, t = a.hi_chrono.stats(), a.hi_tests.stats()
        keep = ("exercises", "seen", "known", "mistakes", "today")
        return {**a.history.overview(), "practice": {"chrono": {k: c[k] for k in keep}, "tests": {k: t[k] for k in keep},
                                                     "maps": a.hi_maps.stats(), "events": a.hi_events.stats(),
                                                     "sources": a.hi_sources.stats()},
                "exam_sim": {k: v for k, v in a.hi_exam.overview().items() if k in ("open", "available", "minutes", "max_points")} |
                        {"last": next((h for h in a.hi_exam.overview()["history"] if h["finished"]), None)}}

    # ------------------------------------------------- Geography (Phase 31+)
    @_endpoint
    def geo_overview(self) -> dict[str, Any]:
        a = self._app
        keep = ("exercises", "seen", "known", "mistakes", "today")
        practice = {k: {x: v for x, v in svc.stats().items() if x in keep} for k, svc in self._geo_banks().items()}
        ex = a.geo_exam.overview()
        return {**a.geography.overview(), "practice": {**practice, "maps": a.geo_maps.stats(), "open": a.geo_open.stats()},
                "exam_sim": {k: v for k, v in ex.items() if k in ("open", "available", "minutes", "max_points")} |
                {"last": next((h for h in ex["history"] if h["finished"]), None)}}

    @_endpoint
    def geo_open_list(self) -> dict[str, Any]:
        return self._app.geo_open.list()

    @_endpoint
    def geo_open_get(self, task_id: str) -> dict[str, Any]:
        return self._app.geo_open.get(_key(task_id))

    @_endpoint
    def geo_open_submit(self, task_id: str, answers: list[Any] | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.geo_open.submit(_key(task_id), answers, time_ms)

    @_endpoint
    def geo_open_attempt(self, attempt_id: int) -> dict[str, Any]:
        return self._app.geo_open.attempt(attempt_id)

    @_endpoint
    def geo_open_assess(self, attempt_id: int, points: list[Any] | None = None) -> dict[str, Any]:
        return self._app.geo_open.assess(attempt_id, points)

    @_endpoint
    def geo_open_ai(self, attempt_id: int) -> dict[str, Any]:
        return self._app.geo_open.ai_review(attempt_id)

    @_endpoint
    def geo_open_history(self, task_id: str) -> list[dict[str, Any]]:
        return self._app.geo_open.history(_key(task_id))

    @_endpoint
    def geo_regions(self) -> dict[str, Any]:
        return self._app.geo_open.regions()

    @_endpoint
    def geo_exam_overview(self) -> dict[str, Any]:
        return self._app.geo_exam.overview()

    @_endpoint
    def geo_exam_start(self) -> dict[str, Any]:
        return self._app.geo_exam.start()

    @_endpoint
    def geo_exam_get(self, exam_id: int) -> dict[str, Any]:
        return self._app.geo_exam.get(exam_id)

    @_endpoint
    def geo_exam_save(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.geo_exam.save(exam_id, _dict(state))

    @_endpoint
    def geo_exam_finish(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.geo_exam.finish(exam_id, state if isinstance(state, dict) else None)

    @_endpoint
    def geo_exam_abandon(self, exam_id: int) -> dict[str, Any]:
        return self._app.geo_exam.abandon(exam_id)

    @_endpoint
    def geo_progress(self) -> dict[str, Any]:
        a = self._app
        return a.geo_exam.progress(a.geo_terms.stats(), a.geo_tests.stats(), a.geo_calc.stats(), a.geo_charts.stats(), a.geo_maps.list())

    def _geo_banks(self) -> dict[str, Any]:
        a = self._app
        return {"terms": a.geo_terms, "tests": a.geo_tests, "calc": a.geo_calc, "charts": a.geo_charts}

    def _geo_bank(self, bank: str) -> Any:
        svc = self._geo_banks().get(_key(bank))
        if svc is None:
            raise NotFoundError(str(bank), message_ka="ასეთი ვარჯიში არ არსებობს.")
        return svc

    @_endpoint
    def geo_cards(self) -> dict[str, Any]:
        a = self._app
        d, t = a.geo_terms.stats()["topics"], a.geo_tests.stats()["topics"]
        return {"cards": [{**x, "progress": {"terms": d[x["id"]], "tests": t[x["id"]]}} for x in a.geography.card_list()],
                "note_ka": a.geography.cards_note_ka}

    @_endpoint
    def geo_card(self, topic_id: str) -> dict[str, Any]:
        a = self._app
        card = a.geography.card(_key(topic_id))
        if card is None:
            raise NotFoundError(str(topic_id), message_ka="საკითხი ვერ მოიძებნა.")
        return {**card, "progress": {"terms": a.geo_terms.topic(card["id"]), "tests": a.geo_tests.topic(card["id"])}}

    @_endpoint
    def geo_practice_overview(self, bank: str) -> dict[str, Any]:
        """Setup data for one practice bank: terms (g2), tests (g4), calc (g5) or charts (g6)."""
        return self._geo_bank(bank).overview()

    @_endpoint
    def geo_practice_start(self, bank: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._geo_bank(bank).start(_dict(config))

    @_endpoint
    def geo_map_list(self) -> dict[str, Any]:
        return self._app.geo_maps.list()

    @_endpoint
    def geo_map(self, map_id: str) -> dict[str, Any]:
        return self._app.geo_maps.get(_key(map_id))

    @_endpoint
    def geo_map_submit(self, map_id: str, answers: list[Any] | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.geo_maps.submit(_key(map_id), answers, time_ms)

    @_endpoint
    def geo_program(self) -> dict[str, Any]:
        return self._app.geography.program

    @_endpoint
    def geo_exam_format(self) -> dict[str, Any]:
        return self._app.geography.exam_format

    # ------------------------------------------------- Physics (Phase 34+)
    @_endpoint
    def ph_overview(self) -> dict[str, Any]:
        a = self._app
        keep = ("exercises", "seen", "known", "mistakes", "today")
        practice = {k: {x: v for x, v in svc.stats().items() if x in keep} for k, svc in self._ph_banks().items()}
        ex = a.ph_exam.overview()
        return {**a.physics.overview(), "practice": {**practice, "matching": a.ph_matching.stats(), "problems": a.ph_problems.stats()},
                "exam_sim": {"available": ex["available"], "history": ex["history"][:5], "open": ex["open"], "pass": ex["pass"],
                             "max_points": ex["max_points"]}}

    def _ph_banks(self) -> dict[str, Any]:
        a = self._app
        return {"drill": a.ph_drill, "tests": a.ph_tests, "calc": a.ph_calc, "graphs": a.ph_graphs}

    def _ph_bank(self, bank: str) -> Any:
        svc = self._ph_banks().get(_key(bank))
        if svc is None:
            raise NotFoundError(str(bank), message_ka="ასეთი ვარჯიში არ არსებობს.")
        return svc

    @_endpoint
    def ph_practice_overview(self, bank: str) -> dict[str, Any]:
        """Setup data for one physics bank: drill (f2), tests (f4), calc (f5) or graphs (f6)."""
        return self._ph_bank(bank).overview()

    @_endpoint
    def ph_practice_start(self, bank: str, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._ph_bank(bank).start(_dict(config))

    @_endpoint
    def ph_matching_list(self) -> dict[str, Any]:
        return self._app.ph_matching.list()

    @_endpoint
    def ph_matching_get(self, task_id: str) -> dict[str, Any]:
        return self._app.ph_matching.get(_key(task_id))

    @_endpoint
    def ph_matching_submit(self, task_id: str, chosen: list[Any] | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.ph_matching.submit(_key(task_id), chosen, time_ms)

    @_endpoint
    def ph_cards(self) -> dict[str, Any]:
        a = self._app
        d, t = a.ph_drill.stats()["topics"], a.ph_tests.stats()["topics"]
        g = a.ph_graphs.stats()["topics"]
        return {"cards": [{**x, "progress": d[x["id"]], "tests_progress": t[x["id"]], "graphs_progress": g[x["id"]]} for x in a.physics.card_list()],
                "note_ka": a.physics.cards_note_ka}

    @_endpoint
    def ph_card(self, topic_id: str) -> dict[str, Any]:
        card = self._app.physics.card(_key(topic_id))
        if card is None:
            raise NotFoundError(str(topic_id), message_ka="საკითხი ვერ მოიძებნა.")
        a = self._app
        return {**card, "progress": a.ph_drill.topic(card["id"]), "tests_progress": a.ph_tests.topic(card["id"]),
                "calc_progress": a.ph_calc.topic(card["id"]), "graphs_progress": a.ph_graphs.topic(card["id"])}

    @_endpoint
    def ph_drill_overview(self) -> dict[str, Any]:
        return self._app.ph_drill.overview()

    @_endpoint
    def ph_drill_start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.ph_drill.start(_dict(config))

    # Physics f7: problems 38–41
    @_endpoint
    def ph_problem_list(self) -> dict[str, Any]:
        return self._app.ph_problems.list()

    @_endpoint
    def ph_problem_get(self, task_id: str) -> dict[str, Any]:
        return self._app.ph_problems.get(_key(task_id))

    @_endpoint
    def ph_problem_submit(self, task_id: str, answers: list[Any] | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.ph_problems.submit(_key(task_id), answers, time_ms)

    @_endpoint
    def ph_problem_attempt(self, attempt_id: int) -> dict[str, Any]:
        return self._app.ph_problems.attempt(attempt_id)

    @_endpoint
    def ph_problem_assess(self, attempt_id: int, points: list[Any] | None = None) -> dict[str, Any]:
        return self._app.ph_problems.assess(attempt_id, points)

    @_endpoint
    def ph_problem_ai(self, attempt_id: int) -> dict[str, Any]:
        return self._app.ph_problems.ai_review(attempt_id)

    @_endpoint
    def ph_problem_history(self, task_id: str) -> list[dict[str, Any]]:
        return self._app.ph_problems.history(_key(task_id))

    # Physics f8: the exam simulation and progress
    @_endpoint
    def ph_exam_overview(self) -> dict[str, Any]:
        return self._app.ph_exam.overview()

    @_endpoint
    def ph_exam_start(self) -> dict[str, Any]:
        return self._app.ph_exam.start()

    @_endpoint
    def ph_exam_get(self, exam_id: int) -> dict[str, Any]:
        return self._app.ph_exam.get(exam_id)

    @_endpoint
    def ph_exam_save(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.ph_exam.save(exam_id, _dict(state))

    @_endpoint
    def ph_exam_finish(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.ph_exam.finish(exam_id, state if isinstance(state, dict) else None)

    @_endpoint
    def ph_exam_abandon(self, exam_id: int) -> dict[str, Any]:
        return self._app.ph_exam.abandon(exam_id)

    @_endpoint
    def ph_progress(self) -> dict[str, Any]:
        a = self._app
        return a.ph_exam.progress({k: svc.stats() for k, svc in self._ph_banks().items()})

    @_endpoint
    def ph_program(self) -> dict[str, Any]:
        return self._app.physics.program

    @_endpoint
    def ph_exam_format(self) -> dict[str, Any]:
        return self._app.physics.exam_format

    def _hi_open(self, kind: str) -> Any:
        return self._app.hi_events if kind == "event" else self._app.hi_sources

    @_endpoint
    def hi_open_list(self, kind: str) -> dict[str, Any]:
        return self._hi_open(_key(kind)).list()

    @_endpoint
    def hi_open_get(self, kind: str, item_id: str) -> dict[str, Any]:
        return self._hi_open(_key(kind)).get(_key(item_id))

    @_endpoint
    def hi_open_submit(self, kind: str, item_id: str, answers: list[Any] | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._hi_open(_key(kind)).submit(_key(item_id), answers, time_ms)

    @_endpoint
    def hi_open_attempt(self, kind: str, attempt_id: int) -> dict[str, Any]:
        return self._hi_open(_key(kind)).attempt(attempt_id)

    @_endpoint
    def hi_open_assess(self, kind: str, attempt_id: int, points: list[Any] | None = None) -> dict[str, Any]:
        return self._hi_open(_key(kind)).assess(attempt_id, points)

    @_endpoint
    def hi_open_ai(self, kind: str, attempt_id: int) -> dict[str, Any]:
        return self._hi_open(_key(kind)).ai_review(attempt_id)

    @_endpoint
    def hi_open_history(self, kind: str, item_id: str) -> list[dict[str, Any]]:
        return self._hi_open(_key(kind)).history(_key(item_id))

    @_endpoint
    def hi_exam_overview(self) -> dict[str, Any]:
        return self._app.hi_exam.overview()

    @_endpoint
    def hi_exam_start(self) -> dict[str, Any]:
        return self._app.hi_exam.start()

    @_endpoint
    def hi_exam_get(self, exam_id: int) -> dict[str, Any]:
        return self._app.hi_exam.get(exam_id)

    @_endpoint
    def hi_exam_save(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.hi_exam.save(exam_id, _dict(state))

    @_endpoint
    def hi_exam_finish(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.hi_exam.finish(exam_id, state if isinstance(state, dict) else None)

    @_endpoint
    def hi_exam_abandon(self, exam_id: int) -> dict[str, Any]:
        return self._app.hi_exam.abandon(exam_id)

    @_endpoint
    def hi_progress(self) -> dict[str, Any]:
        a = self._app
        return a.hi_exam.progress(a.hi_chrono.stats(), a.hi_tests.stats())

    @_endpoint
    def hi_map_list(self) -> dict[str, Any]:
        return self._app.hi_maps.list()

    @_endpoint
    def hi_map(self, map_id: str) -> dict[str, Any]:
        return self._app.hi_maps.get(_key(map_id))

    @_endpoint
    def hi_map_submit(self, map_id: str, answers: list[Any] | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.hi_maps.submit(_key(map_id), answers, time_ms)

    @_endpoint
    def hi_cards(self) -> dict[str, Any]:
        a = self._app
        c, t = a.hi_chrono.stats()["topics"], a.hi_tests.stats()["topics"]
        return {"cards": [{**x, "progress": {"chrono": c[x["id"]], "tests": t[x["id"]]}} for x in a.history.card_list()],
                "note_ka": a.history.cards_note_ka}

    @_endpoint
    def hi_card(self, section_id: str) -> dict[str, Any]:
        a = self._app
        card = a.history.card(_key(section_id))
        if card is None:
            raise NotFoundError(str(section_id), message_ka="საკითხი ვერ მოიძებნა.")
        return {**card, "progress": {"chrono": a.hi_chrono.topic(card["id"]), "tests": a.hi_tests.topic(card["id"])}}

    @_endpoint
    def hi_chrono_overview(self) -> dict[str, Any]:
        return self._app.hi_chrono.overview()

    @_endpoint
    def hi_chrono_start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.hi_chrono.start(_dict(config))

    @_endpoint
    def hi_tests_overview(self) -> dict[str, Any]:
        return self._app.hi_tests.overview()

    @_endpoint
    def hi_tests_start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.hi_tests.start(_dict(config))

    @_endpoint
    def hi_program(self) -> dict[str, Any]:
        return self._app.history.program

    @_endpoint
    def hi_exam_format(self) -> dict[str, Any]:
        return self._app.history.exam_format

    # ------------------------------------------------- English (Phase 21+)
    @_endpoint
    def en_overview(self) -> dict[str, Any]:
        st = self._app.en_grammar.stats()
        vs = self._app.en_vocab.stats()
        return {**self._app.english.overview(),
                "grammar": {k: st[k] for k in ("exercises", "seen", "known", "mistakes", "today")},
                "vocab": {**{k: vs[k] for k in ("exercises", "seen", "known", "mistakes", "today")},
                          "texts": self._app.en_tasks.stats()},
                "reading": self._app.en_reading.stats(), "use": self._app.en_use.stats(),
                "essay": self._app.en_essay.stats(), "exam_sim": {"available": self._app.en_exam.available()}}

    @_endpoint
    def en_program(self) -> dict[str, Any]:
        return self._app.english.program

    @_endpoint
    def en_exam_format(self) -> dict[str, Any]:
        return self._app.english.exam_format

    # ------------------------------------------------- English grammar (Phase 22)
    @_endpoint
    def en_grammar_overview(self) -> dict[str, Any]:
        return self._app.en_grammar.overview()

    @_endpoint
    def en_grammar_topic(self, topic_id: str) -> dict[str, Any]:
        return self._app.en_grammar.topic(_key(topic_id))

    @_endpoint
    def en_practice_start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.en_grammar.start(_dict(config))

    def _en_practice(self, session_id: Any) -> Any:
        """The service (English grammar/vocabulary, history or geography practice) that holds this practice session."""
        a = self._app
        for svc in (a.en_grammar, a.en_vocab, a.hi_chrono, a.hi_tests, a.geo_terms, a.geo_tests, a.geo_calc, a.geo_charts,
                    a.ph_drill, a.ph_tests, a.ph_calc, a.ph_graphs):
            try:
                if int(session_id) in svc._live:
                    return svc
            except (TypeError, ValueError):
                break
        return self._app.en_grammar            # raises "not found" in a helpful way

    @_endpoint
    def en_practice_state(self, session_id: int) -> dict[str, Any]:
        return self._en_practice(session_id).state(session_id)

    @_endpoint
    def en_practice_answer(self, session_id: int, choice: int) -> dict[str, Any]:
        return self._en_practice(session_id).answer(session_id, choice)

    @_endpoint
    def en_practice_next(self, session_id: int) -> dict[str, Any]:
        return self._en_practice(session_id).next(session_id)

    @_endpoint
    def en_practice_stop(self, session_id: int) -> dict[str, Any]:
        return self._en_practice(session_id).stop(session_id)

    # ------------------------------------------------- English vocabulary (Phase 23)
    @_endpoint
    def en_vocab_overview(self) -> dict[str, Any]:
        o = self._app.en_vocab.overview()
        v = self._app.english.vocab
        return {**o, "themes": [{"id": t["id"], "title_ka": t["title_ka"], "title_en": t["title_en"],
                                 "words": len(t["words"])} for t in v.themes.values()],
                "families": len(v.families), "texts": self._app.en_tasks.list()}

    @_endpoint
    def en_vocab_theme(self, theme_id: str) -> dict[str, Any]:
        v = self._app.english.vocab
        tid = _key(theme_id)
        if tid == "families":
            return {"id": "families", "families": v.families,
                    "progress": self._app.en_vocab.stats()["topics"]["v-families"], "note_ka": v.note_ka}
        t = v.themes.get(tid)
        if t is None:
            raise NotFoundError(str(theme_id), message_ka="ლექსიკის თემა ვერ მოიძებნა.")
        ids = list(v.themes)
        i = ids.index(tid)
        return {**t, "progress": self._app.en_vocab.stats()["topics"][f"v-{tid}"], "note_ka": v.note_ka,
                "prev": ids[i - 1] if i else None, "next": ids[i + 1] if i + 1 < len(ids) else None}

    @_endpoint
    def en_vocab_start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.en_vocab.start(_dict(config))

    @_endpoint
    def en_task4_list(self) -> dict[str, Any]:
        return self._app.en_tasks.list()

    @_endpoint
    def en_task4_text(self, text_id: str) -> dict[str, Any]:
        return self._app.en_tasks.get(_key(text_id))

    @_endpoint
    def en_task4_submit(self, text_id: str, answers: dict[str, Any], time_ms: int = 0) -> dict[str, Any]:
        return self._app.en_tasks.submit(_key(text_id), answers, time_ms)

    # ------------------------------------------------- English reading (Phase 24)
    @_endpoint
    def en_reading_list(self) -> dict[str, Any]:
        return self._app.en_reading.list()

    @_endpoint
    def en_reading_text(self, text_id: str) -> dict[str, Any]:
        return self._app.en_reading.get(_key(text_id))

    @_endpoint
    def en_reading_submit(self, text_id: str, answers: list[Any], time_ms: int = 0) -> dict[str, Any]:
        return self._app.en_reading.submit(_key(text_id), answers, time_ms)

    # ------------------------------------------------- English tasks 5–6 (Phase 25)
    @_endpoint
    def en_use_list(self) -> dict[str, Any]:
        return self._app.en_use.list()

    @_endpoint
    def en_use_item(self, item_id: str) -> dict[str, Any]:
        return self._app.en_use.get(_key(item_id))

    @_endpoint
    def en_use_submit(self, item_id: str, answers: dict[str, Any], time_ms: int = 0) -> dict[str, Any]:
        return self._app.en_use.submit(_key(item_id), answers, time_ms)

    # ------------------------------------------------- English essay (Phase 26)
    @_endpoint
    def en_essay_overview(self) -> dict[str, Any]:
        return self._app.en_essay.overview()

    @_endpoint
    def en_essay_start(self, prompt_id: str) -> dict[str, Any]:
        return self._app.en_essay.start(_key(prompt_id))

    @_endpoint
    def en_essay_get(self, essay_id: int) -> dict[str, Any]:
        return self._app.en_essay.get(essay_id)

    @_endpoint
    def en_essay_save(self, essay_id: int, text: str, time_ms: int = 0) -> dict[str, Any]:
        return self._app.en_essay.save(essay_id, text, time_ms)

    @_endpoint
    def en_essay_submit(self, essay_id: int, text: str | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.en_essay.submit(essay_id, text, time_ms)

    @_endpoint
    def en_essay_self_assess(self, essay_id: int, chosen: dict[str, Any]) -> dict[str, Any]:
        return self._app.en_essay.self_assess(essay_id, chosen)

    @_endpoint
    def en_essay_ai_review(self, essay_id: int) -> dict[str, Any]:
        return self._app.en_essay.ai_review(essay_id)

    @_endpoint
    def en_essay_delete(self, essay_id: int) -> dict[str, Any]:
        return self._app.en_essay.delete(essay_id)

    # ------------------------------------------------- English exam + progress (Phase 26)
    @_endpoint
    def en_exam_overview(self) -> dict[str, Any]:
        return self._app.en_exam.overview()

    @_endpoint
    def en_exam_start(self) -> dict[str, Any]:
        return self._app.en_exam.start()

    @_endpoint
    def en_exam_get(self, exam_id: int) -> dict[str, Any]:
        return self._app.en_exam.get(exam_id)

    @_endpoint
    def en_exam_save(self, exam_id: int, state: dict[str, Any]) -> dict[str, Any]:
        return self._app.en_exam.save(exam_id, state)

    @_endpoint
    def en_exam_finish(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.en_exam.finish(exam_id, state)

    @_endpoint
    def en_exam_abandon(self, exam_id: int) -> dict[str, Any]:
        return self._app.en_exam.abandon(exam_id)

    @_endpoint
    def en_progress(self) -> dict[str, Any]:
        a = self._app
        g, v = a.en_grammar.stats(), a.en_vocab.stats()
        task_lists = {"vocabulary": a.en_tasks.list()["texts"], "reading": a.en_reading.list()["texts"],
                      "use": a.en_use.list()["items"]}
        tasks = []
        for group, items in task_lists.items():
            for t in items:
                total = t.get("gaps") or t.get("questions")
                tasks.append({"group": group, "id": t["id"], "title_en": t["title_en"], "kind": t.get("kind") or t.get("task") or "vocab",
                              "best": t["best"], "total": total, "attempts": t["attempts"]})
        return {
            "grammar": [{"id": tid, "title_ka": t["title_ka"], **g["topics"][tid]} for tid, t in a.en_grammar.topics.items()],
            "vocab": [{"id": tid, "title_ka": t["title_ka"], **v["topics"][tid]} for tid, t in a.en_vocab.topics.items()],
            "grammar_totals": {k: g[k] for k in ("exercises", "seen", "known", "mistakes")},
            "vocab_totals": {k: v[k] for k in ("exercises", "seen", "known", "mistakes")},
            "tasks": tasks, "essays": a.en_essay.stats(),
            "exams": [h for h in a.en_exam.overview()["history"] if h["finished"]],
            "max_points": a.en_exam.overview()["max_points"],
        }

    # ------------------------------------------------- Georgian (Phase 13+)
    @_endpoint
    def ka_overview(self) -> dict[str, Any]:
        return self._app.georgian.overview()

    @_endpoint
    def ka_language(self) -> list[dict[str, Any]]:
        return self._app.georgian.language()

    @_endpoint
    def ka_language_topic(self, topic_id: str) -> dict[str, Any]:
        topic = self._app.georgian.language_topic(_key(topic_id))
        if topic is None:
            raise NotFoundError(str(topic_id), message_ka="ენის საკითხი ვერ მოიძებნა.")
        return topic

    @_endpoint
    def ka_literature(self) -> dict[str, Any]:
        return self._app.georgian.literature()

    @_endpoint
    def ka_work(self, work_id: str) -> dict[str, Any]:
        work = self._app.georgian.work(_key(work_id))
        if work is None:
            raise NotFoundError(str(work_id), message_ka="ნაწარმოები ვერ მოიძებნა.")
        return work

    @_endpoint
    def ka_author(self, author_id: str) -> dict[str, Any]:
        author = self._app.georgian.author(_key(author_id))
        if author is None:
            raise NotFoundError(str(author_id), message_ka="ავტორი ვერ მოიძებნა.")
        return author

    # ------------------------------------------------- Georgian practice (Phase 15)
    @_endpoint
    def ka_practice_options(self) -> dict[str, Any]:
        return self._app.ka_practice.options()

    @_endpoint
    def ka_stats(self) -> dict[str, Any]:
        return {**self._app.ka_practice.stats(), "editing": self._app.ka_editing.stats(),
                "reading": self._app.ka_reading.stats(), "essay": self._app.ka_essay.stats()}

    @_endpoint
    def ka_practice_start(self, config: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.ka_practice.start(_dict(config))

    @_endpoint
    def ka_practice_state(self, session_id: int) -> dict[str, Any]:
        return self._app.ka_practice.state(session_id)

    @_endpoint
    def ka_practice_answer(self, session_id: int, choice: int) -> dict[str, Any]:
        return self._app.ka_practice.answer(session_id, choice)

    @_endpoint
    def ka_practice_next(self, session_id: int) -> dict[str, Any]:
        return self._app.ka_practice.next(session_id)

    @_endpoint
    def ka_practice_stop(self, session_id: int) -> dict[str, Any]:
        return self._app.ka_practice.stop(session_id)

    # ------------------------------------------------- Georgian text editing (Phase 17)
    @_endpoint
    def ka_editing_list(self) -> dict[str, Any]:
        return self._app.ka_editing.list()

    @_endpoint
    def ka_editing_text(self, text_id: str) -> dict[str, Any]:
        return self._app.ka_editing.text(_key(text_id))

    @_endpoint
    def ka_editing_check(self, text_id: str, answer: str, mode: str = "edit", time_ms: int = 0) -> dict[str, Any]:
        return self._app.ka_editing.submit(_key(text_id), answer, mode, _int(time_ms, 0))

    @_endpoint
    def ka_editing_history(self, text_id: str) -> list[dict[str, Any]]:
        return self._app.ka_editing.history(_key(text_id))

    # ------------------------------------------------- Georgian reading comprehension (Phase 18)
    @_endpoint
    def ka_reading_list(self) -> dict[str, Any]:
        return self._app.ka_reading.list()

    @_endpoint
    def ka_reading_set(self, set_id: str) -> dict[str, Any]:
        return self._app.ka_reading.get(_key(set_id))

    @_endpoint
    def ka_reading_submit(self, set_id: str, answers: list[str | None], time_ms: int = 0) -> dict[str, Any]:
        return self._app.ka_reading.submit(_key(set_id), answers, _int(time_ms, 0))

    # ------------------------------------------------- Georgian essay (Phase 19)
    @_endpoint
    def ka_essay_overview(self) -> dict[str, Any]:
        return self._app.ka_essay.overview()

    @_endpoint
    def ka_essay_start(self, prompt_id: str) -> dict[str, Any]:
        return self._app.ka_essay.start(_key(prompt_id))

    @_endpoint
    def ka_essay_get(self, essay_id: int) -> dict[str, Any]:
        return self._app.ka_essay.get(essay_id)

    @_endpoint
    def ka_essay_save(self, essay_id: int, text: str, time_ms: int = 0) -> dict[str, Any]:
        return self._app.ka_essay.save(essay_id, text, _int(time_ms, 0))

    @_endpoint
    def ka_essay_submit(self, essay_id: int, text: str | None = None, time_ms: int = 0) -> dict[str, Any]:
        return self._app.ka_essay.submit(essay_id, text, _int(time_ms, 0))

    @_endpoint
    def ka_essay_self_assess(self, essay_id: int, chosen: dict[str, int]) -> dict[str, Any]:
        return self._app.ka_essay.self_assess(essay_id, chosen)

    @_endpoint
    def ka_essay_ai_review(self, essay_id: int) -> dict[str, Any]:
        return self._app.ka_essay.ai_review(essay_id)

    @_endpoint
    def ka_essay_delete(self, essay_id: int) -> dict[str, Any]:
        return self._app.ka_essay.delete(essay_id)

    # ------------------------------------------------- Georgian exam simulation + progress (Phase 20)
    @_endpoint
    def ka_exam_overview(self) -> dict[str, Any]:
        return self._app.ka_exam.overview()

    @_endpoint
    def ka_exam_start(self) -> dict[str, Any]:
        return self._app.ka_exam.start()

    @_endpoint
    def ka_exam_get(self, exam_id: int) -> dict[str, Any]:
        return self._app.ka_exam.get(exam_id)

    @_endpoint
    def ka_exam_save(self, exam_id: int, state: dict[str, Any]) -> dict[str, Any]:
        return self._app.ka_exam.save(exam_id, state)

    @_endpoint
    def ka_exam_finish(self, exam_id: int, state: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._app.ka_exam.finish(exam_id, state)

    @_endpoint
    def ka_exam_abandon(self, exam_id: int) -> dict[str, Any]:
        return self._app.ka_exam.abandon(exam_id)

    @_endpoint
    def ka_progress(self) -> dict[str, Any]:
        a = self._app
        practice = a.ka_practice.stats()
        sections = {s["id"]: s["name_ka"] for s in a.georgian.program.get("language", [])}
        essays = [e for e in a.ka_essay.overview()["essays"] if e["submitted"]]
        self_scores = [e["self_total"] for e in essays if e["self_total"] is not None]
        return {
            "literature": practice["literature"], "language": practice["language"],
            "lang_sections": [{"id": k, "name_ka": v, **practice["lang_sections"].get(k, {"total": 0, "seen": 0, "known": 0})}
                              for k, v in sections.items()],
            "topics": practice["topics"], "mistakes": practice["mistakes"], "answered": practice["answered"],
            "editing": a.ka_editing.list()["texts"], "reading": a.ka_reading.list()["sets"],
            "essays": {"submitted": len(essays), "assessed": len(self_scores),
                       "avg_self": round(sum(self_scores) / len(self_scores), 1) if self_scores else None,
                       "last": essays[:5]},
            "exams": [h for h in a.ka_exam.overview()["history"] if h["finished"]],
        }

    @_endpoint
    def ai_status(self) -> dict[str, Any]:
        return self._app.ka_essay.reviewer.store.status()

    @_endpoint
    def ai_save_key(self, key: str, model: str | None = None) -> dict[str, Any]:
        return self._app.ka_essay.reviewer.store.save(key, model)

    @_endpoint
    def ai_clear_key(self) -> dict[str, Any]:
        return self._app.ka_essay.reviewer.store.clear()

    @_endpoint
    def ka_exam_format(self) -> dict[str, Any]:
        return self._app.georgian.exam_format

    @_endpoint
    def ka_term(self, term: str) -> dict[str, Any]:
        name = _key(term)
        card = next((c for c in self._app.georgian.term_cards() if c["term"] == name), None)
        if card is None:
            raise NotFoundError(name, message_ka="ტერმინი ვერ მოიძებნა.")
        return card

    @_endpoint
    def ka_text(self, work_id: str) -> dict[str, Any]:
        """The text of a work: the student's own copy first, otherwise the bundled public-domain text."""
        from mathos.subjects.georgian_cards import parse_text_file, read_user_text

        wid = _key(work_id)
        if wid not in self._app.georgian.works:
            raise NotFoundError(wid, message_ka="ნაწარმოები ვერ მოიძებნა.")
        own = read_user_text(self._app.paths.texts_dir, wid)
        bundled = self._app.georgian.text(wid)
        if own is not None:
            meta, body = parse_text_file(own)
            return {"origin": "user", "meta": meta, "body": body, "has_bundled": bundled is not None}
        if bundled is not None:
            return {"origin": "bundled", **bundled, "has_bundled": True}
        return {"origin": None, "meta": {}, "body": "", "has_bundled": False}

    @_endpoint
    def ka_save_text(self, work_id: str, text: str) -> dict[str, Any]:
        """Store the student's own copy of a work (from a .md / .txt file they chose)."""
        from mathos.subjects.georgian_cards import MAX_USER_TEXT, user_text_path

        wid = _key(work_id)
        if wid not in self._app.georgian.works:
            raise NotFoundError(wid, message_ka="ნაწარმოები ვერ მოიძებნა.")
        if not isinstance(text, str) or not text.strip():
            raise BadRequestError("empty text", message_ka="ფაილი ცარიელია.")
        if len(text) > MAX_USER_TEXT:
            raise BadRequestError("text too long", message_ka="ფაილი ძალიან დიდია (მაქს. 2 მილიონი სიმბოლო).")
        path = user_text_path(self._app.paths.texts_dir, wid)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(text.replace("\r\n", "\n"), encoding="utf-8")
        tmp.replace(path)
        log.info("Saved the student's text for %s (%d chars)", wid, len(text))
        return {"saved": True, "chars": len(text)}

    @_endpoint
    def ka_delete_text(self, work_id: str) -> bool:
        from mathos.subjects.georgian_cards import user_text_path

        wid = _key(work_id)
        try:
            path = user_text_path(self._app.paths.texts_dir, wid)
        except ValueError:
            raise NotFoundError(wid, message_ka="ნაწარმოები ვერ მოიძებნა.") from None
        if path.is_file():
            path.unlink()
            return True
        return False

    # --------------------------------------------------------------- answers
    @_endpoint
    def check_answer(self, spec: dict[str, Any], user_answer: str) -> dict[str, Any]:
        spec = _dict(spec)
        if "value" not in spec:
            raise BadRequestError("spec without value", message_ka="მოთხოვნა არასწორად არის შედგენილი.")
        answer_spec = AnswerSpec(
            kind=spec.get("kind", "number"),
            value=str(spec["value"]),
            tolerance=spec.get("tolerance"),
            choices=tuple(spec.get("choices", ())),
        )
        result = check_answer(answer_spec, user_answer)
        return {"correct": result.correct, "understood": result.understood,
                "message_ka": result.message_ka, "normalized": result.normalized}

    # -------------------------------------------------------------- practice
    @_endpoint
    def practice_options(self) -> dict[str, Any]:
        return self._app.exercises.options()

    @_endpoint
    def start_practice(self, config: dict[str, Any]) -> dict[str, Any]:
        return self._app.exercises.start(config if isinstance(config, dict) else {})

    @_endpoint
    def practice_state(self, session_id: int) -> dict[str, Any]:
        return self._app.exercises.state(session_id)

    @_endpoint
    def practice_hint(self, session_id: int) -> dict[str, Any]:
        return self._app.exercises.hint(session_id)

    @_endpoint
    def practice_reveal(self, session_id: int) -> dict[str, Any]:
        return self._app.exercises.reveal(session_id)

    @_endpoint
    def practice_submit(self, session_id: int, answer: str) -> dict[str, Any]:
        return self._app.exercises.submit(session_id, answer)

    @_endpoint
    def practice_next(self, session_id: int) -> dict[str, Any]:
        return self._app.exercises.next(session_id)

    @_endpoint
    def finish_practice(self, session_id: int) -> dict[str, Any]:
        return self._app.exercises.finish(session_id)

    # -------------------------------------------------------------- progress
    @_endpoint
    def get_progress(self, range_key: str = "month") -> dict[str, Any]:
        return self._app.progress.build(str(range_key))

    # -------------------------------------------------------------- mistakes
    @_endpoint
    def list_mistakes(self, status: str = "open", category_id: str | None = None,
                      topic_id: str | None = None) -> dict[str, Any]:
        return self._app.mistakes.list(str(status), category_id or None, topic_id or None)

    @_endpoint
    def get_mistake(self, mistake_id: int) -> dict[str, Any]:
        return self._app.mistakes.detail(mistake_id)

    @_endpoint
    def resolve_mistake(self, mistake_id: int, resolved: bool = True) -> dict[str, Any]:
        return self._app.mistakes.set_resolved(mistake_id, bool(resolved))

    @_endpoint
    def note_mistake(self, mistake_id: int, note: str) -> dict[str, Any]:
        return self._app.mistakes.set_note(mistake_id, note)

    @_endpoint
    def delete_mistake(self, mistake_id: int) -> bool:
        return self._app.mistakes.delete(mistake_id)

    # ------------------------------------------------------- daily mission
    @_endpoint
    def get_daily(self) -> dict[str, Any]:
        return self._app.daily.overview()

    @_endpoint
    def start_daily(self) -> dict[str, Any]:
        return self._app.daily.start()

    # ------------------------------------------------------- formula review
    @_endpoint
    def review_queue(self) -> dict[str, Any]:
        self._app.profile.require()
        return self._app.reviews.queue()

    @_endpoint
    def review_grade(self, formula_id: str, grade: int) -> dict[str, Any]:
        self._app.profile.require()
        result = self._app.reviews.grade(str(formula_id), grade)
        result["new_achievements"] = self._app.achievements.evaluate()
        return result

    @_endpoint
    def review_add(self, formula_id: str) -> dict[str, Any]:
        self._app.profile.require()
        added = self._app.reviews.add(str(formula_id), due_now=True)
        return {"added": added, "in_deck": self._app.reviews.in_deck(str(formula_id))}

    @_endpoint
    def review_remove(self, formula_id: str) -> bool:
        return self._app.reviews.remove(str(formula_id))

    @_endpoint
    def review_add_new(self, limit: int = 5) -> dict[str, Any]:
        """New cards for the topics the student is working on (weak / recommended / started)."""
        app = self._app
        app.profile.require()
        table = app.stats.topic_table()
        weak = [r["topic_id"] for r in sorted((r for r in table if r["attempts"]), key=lambda r: r["mastery"])]
        rec = app.recommender.recommend(table, app.dashboard.studied_topics())
        topics = [rec["topic_id"], *weak, *app.recommender.path]
        added = app.reviews.add_new_batch(topics, max(1, min(20, _int(limit, 5))))
        return {"added": added, **app.reviews.queue()}

    # ------------------------------------------------------- exam simulation
    @_endpoint
    def exam_overview(self) -> dict[str, Any]:
        return self._app.exam.overview()

    @_endpoint
    def start_exam(self, blueprint_id: str, category_id: str | None = None) -> dict[str, Any]:
        return self._app.exam.start(str(blueprint_id), category_id or None)

    @_endpoint
    def exam_state(self, exam_id: int) -> dict[str, Any]:
        return self._app.exam.state(exam_id)

    @_endpoint
    def exam_visit(self, exam_id: int, qid: int) -> dict[str, Any]:
        return self._app.exam.visit(exam_id, qid)

    @_endpoint
    def exam_answer(self, exam_id: int, qid: int, answer: str) -> dict[str, Any]:
        return self._app.exam.answer(exam_id, qid, answer)

    @_endpoint
    def exam_flag(self, exam_id: int, qid: int, flagged: bool) -> dict[str, Any]:
        return self._app.exam.flag(exam_id, qid, bool(flagged))

    @_endpoint
    def submit_exam(self, exam_id: int) -> dict[str, Any]:
        return self._app.exam.submit(exam_id)

    @_endpoint
    def exam_report(self, result_id: int) -> dict[str, Any]:
        return self._app.exam.report(result_id)

    # -------------------------------------------------------------- calculator
    @_endpoint
    def calculate(self, expression: str, angle_mode: str = "deg") -> dict[str, Any]:
        return run_calculator(expression, str(angle_mode))

    @_endpoint
    def preview_answer(self, text: str, kind: str = "number") -> dict[str, Any]:
        return self._app.exercises.preview(text, kind)


def endpoint_names() -> list[str]:
    return sorted(name for name, member in vars(Api).items()
                  if getattr(member, "__mathos_endpoint__", False))
