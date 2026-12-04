"""Phase 12: release checks — a whole student journey, backup round-trip, damaged-database
recovery, API robustness against bad input, and version consistency."""

import json
import re
from datetime import datetime, timezone


from conftest import ROOT
from mathos import __version__
from mathos.api import Api, endpoint_names
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths
from mathos.data.migrations import USER_TABLES

T0 = datetime(2026, 10, 5, 10, tzinfo=timezone.utc)


def build(home, clock=None):
    return Application.build(AppPaths(resources=ROOT, user_data=home), clock or FixedClock(T0))


def ok(r):
    assert r["ok"], r
    return r["data"]


def counts(app):
    return {t: int(app.db.scalar(f"SELECT COUNT(*) FROM {t}")) for t in USER_TABLES}


# ----------------------------------------------------------------- journey
def test_full_student_journey_and_backup_round_trip(tmp_path):
    clock = FixedClock(T0)
    app = build(tmp_path / "a", clock)
    api = Api(app)
    ok(api.create_profile("ელენე", 10))

    # practice: right, wrong, hint, reveal
    sid = ok(api.start_practice({"scope": "topic", "topic_id": "fractions", "difficulty": 2, "count": 4}))["session_id"]
    live = app.exercises._live[sid]
    ok(api.practice_submit(sid, live.slots[0].problem.answer.value)); ok(api.practice_next(sid))
    ok(api.practice_submit(sid, "99999")); ok(api.practice_next(sid))
    ok(api.practice_hint(sid)); ok(api.practice_submit(sid, live.slots[2].problem.answer.value)); ok(api.practice_next(sid))
    ok(api.practice_reveal(sid)); ok(api.practice_next(sid))
    # mistake notebook: fix one by retrying
    mistakes = ok(api.list_mistakes())["items"]
    assert len(mistakes) == 2
    retry = ok(api.start_practice({"scope": "mistakes", "mistake_ids": [mistakes[0]["id"]]}))["session_id"]
    ok(api.practice_submit(retry, app.exercises._live[retry].slots[0].problem.answer.value))
    # formula review
    ok(api.log_view("formula", "fraction-addition"))
    clock.advance(hours=21)
    card = ok(api.review_queue())["cards"][0]
    ok(api.review_grade(card["formula_id"], 2))
    # daily mission (partly) and a short exam
    did = ok(api.start_daily())["session_id"]
    ok(api.practice_reveal(did))
    eid = ok(api.start_exam("short"))["exam_id"]
    q0 = app.exam._live[eid].questions[0]
    ok(api.exam_answer(eid, 0, q0.problem.answer.value))
    rid = ok(api.submit_exam(eid))["result_id"]
    assert ok(api.exam_report(rid))["score"] >= 1
    # every page aggregate works
    for name, args in [("get_dashboard", ()), ("get_progress", ("all",)), ("get_curriculum", ()), ("get_daily", ()),
                       ("get_achievements", ()), ("exam_overview", ()), ("practice_options", ()), ("list_mistakes", ("all",))]:
        ok(getattr(api, name)(*args))
    before = counts(app)
    assert before["attempts"] >= 7 and before["exam_results"] == 1 and before["review_items"] == 1
    assert before["daily_missions"] == 1 and before["achievements"] >= 2
    profile_before = ok(api.get_profile())

    # export → import into a brand-new installation → identical data
    exported = json.dumps(app.backups.export_data(), ensure_ascii=False)
    app.close()
    app2 = build(tmp_path / "b", clock)
    api2 = Api(app2)
    ok(api2.import_progress(exported))
    after = counts(app2)
    assert after.pop("activity") == before.pop("activity") + 1      # the import itself is logged
    assert after == before
    p2 = ok(api2.get_profile())
    assert (p2["name"], p2["level"], p2["totals"]) == (profile_before["name"], profile_before["level"], profile_before["totals"])
    assert ok(api2.exam_report(rid))["score"] == ok(Api(build(tmp_path / "a", clock)).exam_report(rid))["score"]

    # reset needs the typed word; afterwards everything is empty
    assert not api2.reset_progress("კი")["ok"]
    ok(api2.reset_progress("წაშლა"))
    assert all(v == 0 for v in counts(app2).values())
    app2.close()


def test_restart_keeps_everything(tmp_path):
    app = build(tmp_path / "h")
    api = Api(app)
    ok(api.create_profile("ლუკა", 15))
    sid = ok(api.start_practice({"scope": "mixed", "difficulty": 1, "count": 2}))["session_id"]
    ok(api.practice_submit(sid, app.exercises._live[sid].slots[0].problem.answer.value))
    ok(api.save_settings({"sound": True, "animations": False}))
    snap = counts(app)
    app.close()
    app = build(tmp_path / "h")
    api = Api(app)
    assert counts(app) == snap
    assert ok(api.get_profile())["daily_goal"] == 15
    s = ok(api.get_settings())
    assert s["sound"] is True and s["animations"] is False
    app.close()


# ----------------------------------------------------------------- recovery
def test_damaged_database_is_restored_from_snapshot(tmp_path):
    home = tmp_path / "h"
    app = build(home)
    api = Api(app)
    ok(api.create_profile("ნინო", 10))
    sid = ok(api.start_practice({"scope": "mixed", "difficulty": 1, "count": 1}))["session_id"]
    ok(api.practice_submit(sid, app.exercises._live[sid].slots[0].problem.answer.value))
    app.backups.snapshot("auto")
    db_file = app.paths.database_file
    app.close()
    db_file.write_bytes(b"this is not a database" * 100)
    for extra in ("-wal", "-shm"):
        p = db_file.with_name(db_file.name + extra)
        if p.exists():
            p.unlink()

    app = build(home)
    api = Api(app)
    info = ok(api.app_info())
    assert info["has_profile"] and info["notices_ka"] and "აღდგენილია" in info["notices_ka"][0]
    assert app.repos.attempts.totals()["attempted"] == 1
    assert list(home.glob("mathos.db.damaged-*"))
    app.close()


def test_damaged_database_without_snapshot_starts_fresh_with_notice(tmp_path):
    home = tmp_path / "h"
    app = build(home)
    db_file = app.paths.database_file
    for p in app.paths.backups_dir.glob("*.db"):
        p.unlink()
    app.close()
    db_file.write_bytes(b"\x00garbage" * 500)
    for extra in ("-wal", "-shm"):
        p = db_file.with_name(db_file.name + extra)
        if p.exists():
            p.unlink()
    app = build(home)
    info = ok(Api(app).app_info())
    assert not info["has_profile"] and "ვერ მოიძებნა" in info["notices_ka"][0]
    app.close()


def test_damaged_settings_file_falls_back_to_defaults(tmp_path):
    home = tmp_path / "h"
    app = build(home)
    settings_file = app.paths.settings_file
    app.close()
    settings_file.write_text("{ not json", encoding="utf-8")
    app = build(home)
    assert ok(Api(app).get_settings())["language"] == "ka"
    app.close()


# ----------------------------------------------------------------- robustness
GARBAGE = [None, "", "x" * 5000, -1, 10**12, 3.5, [], {}, {"a": [1, 2]}, "../../etc/passwd", "<script>", "0; DROP TABLE attempts"]


def test_every_endpoint_survives_garbage_input(tmp_path):
    app = build(tmp_path / "g")
    api = Api(app)
    ok(api.create_profile("ტესტი", 10))
    skip = {"reset_progress", "import_progress", "export_progress"}
    for name in endpoint_names():
        if name in skip:
            continue
        fn = getattr(api, name)
        for arg in GARBAGE:
            for args in ((), (arg,), (arg, arg), (arg, arg, arg)):
                r = fn(*args)
                assert isinstance(r, dict) and isinstance(r.get("ok"), bool), (name, args)
                if not r["ok"]:
                    assert r["error"]["message_ka"], (name, args)
                    assert r["error"]["code"] != "internal", (name, args, r)
    assert app.db.scalar("SELECT COUNT(*) FROM profile") == 1
    app.close()


def test_import_rejects_garbage(tmp_path):
    app = build(tmp_path / "g")
    api = Api(app)
    for text in ["", "{}", "[1,2]", "not json", json.dumps({"app": "other"}), "x" * 10000]:
        r = api.import_progress(text)
        assert not r["ok"] and r["error"]["message_ka"]
    app.close()


def test_browser_fallback_server_stops_when_idle(tmp_path):
    from mathos.devserver import make_server, stop_when_idle
    app = build(tmp_path / "w")
    server = make_server(Api(app), app.paths.ui_dir)
    import threading
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    stop_when_idle(server, idle_seconds=0.2, poll=0.1)
    t.join(timeout=5)
    assert not t.is_alive()
    server.server_close()
    app.close()


# ----------------------------------------------------------------- release metadata
def test_versions_are_consistent():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__) and int(__version__.split(".")[0]) >= 1
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert re.search(r'^version = "(.+)"', pyproject, re.M).group(1) == __version__
    iss = (ROOT / "build" / "installer.iss").read_text(encoding="utf-8-sig")
    assert f'#define AppVersion "{__version__}"' in iss
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(r"^## (\S+)", changelog, re.M).group(1) == __version__
    assert f"MathOS-Setup-{__version__}.exe" in (ROOT / "README.md").read_text(encoding="utf-8")


def test_windows_scripts_use_crlf():
    for name in ("build_windows.bat", "run_dev.bat", "update.bat"):
        data = (ROOT / name).read_bytes()
        assert b"\r\n" in data and b"\n" not in data.replace(b"\r\n", b""), name


def test_user_guide_exists_in_georgian():
    guide = (ROOT / "docs" / "USER_GUIDE_ka.md").read_text(encoding="utf-8")
    for section in ("ინსტალაცია", "განახლება", "ვარჯიში", "გამოცდა", "მონაცემები"):
        assert section in guide
    assert len(guide) > 3000
