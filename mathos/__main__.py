"""Entry point.

    MathOS.exe                      native desktop window (production)
    python -m mathos                same, from source
    python -m mathos --dev          UI in the default browser via local bridge (debugging)
    python -m mathos --validate     validate content and every problem generator, then exit (non-zero on errors)
"""

from __future__ import annotations

import argparse
import logging
import sys
import webbrowser

from mathos import __version__
from mathos.api import Api
from mathos.app import Application
from mathos.core.errors import MathOSError
from mathos.core.logging_setup import configure_logging
from mathos.core.paths import APP_NAME, AppPaths

log = logging.getLogger("mathos")


def _validate_generators(app: Application, seeds: int = 5) -> bool:
    """Generate every problem type at every difficulty: each must pass its independent verification."""
    from mathos.generators import all_generators

    failures = []
    gens = all_generators()
    for gid, gen in sorted(gens.items()):
        if gen.topic_id not in app.content.topics:
            failures.append(f"{gid}: unknown topic {gen.topic_id}")
        for difficulty in range(1, 7):
            for seed in range(seeds):
                try:
                    gen.generate(seed, difficulty)
                except Exception as exc:  # noqa: BLE001 — report every broken generator
                    failures.append(f"{gid} d{difficulty} seed {seed}: {exc}")
    _say(f"generators: {len(gens)} × 6 difficulties × {seeds} seeds — "
         + ("OK" if not failures else f"{len(failures)} FAILED"))
    for line in failures[:20]:
        _say("  " + line)
    return not failures


def _run_window(app: Application, api: Api, debug: bool) -> int:
    try:
        import webview  # pywebview
    except ImportError:
        log.error("pywebview is not installed — opening MathOS in the default browser instead")
        return _run_dev(app, api, port=0, open_browser=True, stop_idle=True)

    window = webview.create_window(
        title=f"{APP_NAME} — მათემატიკა",
        url=str(app.paths.ui_dir / "index.html"),
        js_api=api,
        width=1400, height=880, min_size=(1100, 720),
        background_color="#0B0F17",
        text_select=True,
    )
    log.debug("window created: %s", window)
    api._set_save_dialog(_WebviewSaveDialog(window, webview))
    # http_server=True serves ui/ over a private localhost server so ES modules load.
    # On Windows we insist on Edge WebView2: the old MSHTML engine cannot run the UI.
    options: dict = {"http_server": True, "debug": debug, "private_mode": False,
                     "storage_path": str(app.paths.user_data / "webview")}
    if sys.platform == "win32":
        options["gui"] = "edgechromium"
    try:
        webview.start(**options)
    except Exception:  # noqa: BLE001 — e.g. WebView2 runtime missing: still let the student study
        log.exception("Native window failed — opening MathOS in the default browser instead")
        api._set_save_dialog(None)
        return _run_dev(app, api, port=0, open_browser=True, stop_idle=True)
    app.close()
    return 0


class _WebviewSaveDialog:
    """Native "Save as…" dialog through pywebview (works across pywebview 4–6)."""

    def __init__(self, window, webview_module) -> None:
        self._window = window
        self._webview = webview_module

    def ask_save_path(self, default_name: str):
        from pathlib import Path

        file_dialog = getattr(self._webview, "FileDialog", None)
        mode = file_dialog.SAVE if file_dialog is not None else self._webview.SAVE_DIALOG
        result = self._window.create_file_dialog(mode, save_filename=default_name,
                                                 file_types=("JSON (*.json)",))
        if not result:
            return None
        chosen = result[0] if isinstance(result, (list, tuple)) else result
        path = Path(chosen)
        return path if path.suffix.lower() == ".json" else path.with_suffix(".json")


def _run_dev(app: Application, api: Api, port: int, open_browser: bool, stop_idle: bool = False) -> int:
    from mathos.devserver import make_server, stop_when_idle

    server = make_server(api, app.paths.ui_dir, port=port)
    if stop_idle:
        stop_when_idle(server, idle_seconds=15 * 60)
    url = f"http://127.0.0.1:{server.server_address[1]}/index.html"
    _say(f"MathOS dev bridge: {url}  (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def _say(text: object) -> None:
    """print() that is safe in the windowed .exe, where there is no console."""
    if sys.stdout is not None:
        print(text, flush=True)


def _fatal(title: str, text: str) -> None:
    """Show a start-up problem to the student: a message box in the windowed .exe (no console), else stderr."""
    if sys.platform == "win32" and (getattr(sys, "frozen", False) or sys.stderr is None):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)   # MB_ICONERROR
            return
        except Exception:  # noqa: BLE001 — fall back to stderr below
            pass
    if sys.stderr is not None:
        print(f"{title}: {text}", file=sys.stderr, flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mathos", description="MathOS — personal mathematics trainer")
    parser.add_argument("--dev", action="store_true", help="serve the UI in a browser (development)")
    parser.add_argument("--port", type=int, default=0, help="dev server port (default: random)")
    parser.add_argument("--no-browser", action="store_true", help="dev mode: don't open a browser")
    parser.add_argument("--debug", action="store_true", help="verbose logging + webview devtools")
    parser.add_argument("--validate", action="store_true", help="validate content and exit")
    parser.add_argument("--backup-now", action="store_true", help="write a database snapshot and exit")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    paths = AppPaths.detect()
    paths.ensure_user_dirs()
    configure_logging(paths.logs_dir, debug=args.debug or args.dev)
    try:
        app = Application.build(paths, deep_validation=args.validate)
    except MathOSError as exc:                      # e.g. an old copy of the app opening a newer database
        log.error("Start-up failed: %s", exc)
        _fatal(f"MathOS {__version__} — ვერ გაიხსნა",
               f"{exc.message_ka}\n\nმონაცემების საქაღალდე: {paths.user_data}\nგაშვებული პროგრამა: {sys.executable}")
        return 2

    if args.validate:
        _say(app.content.stats())
        _say(f"subjects: {', '.join(app.subjects.available_ids())} open; georgian program: "
             f"{app.georgian.overview()['counts']}")
        g = app.georgian
        _say(f"georgian cards: {len(g.cards.works)} works, {len(g.cards.authors)} authors, {len(g.cards.terms)} terms, "
             f"{len(g.cards.texts)} public-domain texts; questions: {len(g.quiz.questions)} {g.quiz.counts()}; "
             f"editing texts: {len(g.editing.texts)} ({sum(len(t.errors) for t in g.editing.texts.values())} errors); "
             f"reading sets: {len(g.reading.sets)} ({sum(len(r.questions) for r in g.reading.sets.values())} questions); "
             f"essay prompts: {len(g.essay.prompts)}, criteria: {len(g.essay.criteria.get('criteria', []))}")
        _say(f"english: program {app.english.overview()['counts']}, exam {app.english.overview()['exam']['total_points']} points / "
             f"{len(app.english.exam_format.get('tasks', []))} tasks")
        _say(f"history: program {app.history.overview()['counts']}, exam {app.history.exam_format.get('total_points')} points / "
             f"{len(app.history.exam_format.get('tasks', []))} task types")
        _say(f"geography: program {app.geography.overview()['counts']}, exam {app.geography.exam_format.get('total_points')} points / "
             f"{app.geography.exam_format.get('items')} items")
        _say(f"physics: program {app.physics.overview()['counts']}, exam {app.physics.exam_format.get('total_points')} points / "
             f"{app.physics.exam_format.get('items')} items")
        _say(app.validation.summary())
        gen_ok = _validate_generators(app)
        app.close()
        return 0 if app.validation.ok and gen_ok else 1
    if args.backup_now:
        _say(app.backups.snapshot("manual"))
        app.close()
        return 0

    api = Api(app)
    if args.dev:
        return _run_dev(app, api, args.port, open_browser=not args.no_browser)
    return _run_window(app, api, args.debug)


if __name__ == "__main__":
    sys.exit(main())
