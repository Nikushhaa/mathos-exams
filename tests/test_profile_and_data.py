"""Phase 2: database, profile, streak, study time, backups, export/import/reset."""

import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import Clock, FixedClock
from mathos.core.paths import AppPaths
from mathos.data.db import Database, DatabaseError
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.services.progression import level_info, xp_for_attempt, xp_to_reach

TBILISI = timezone(timedelta(hours=4))


@pytest.fixture()
def clock():
    return FixedClock(datetime(2026, 10, 5, 18, 0, tzinfo=TBILISI))


@pytest.fixture()
def capp(tmp_home, clock):
    a = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), clock=clock)
    yield a
    a.close()


@pytest.fixture()
def capi(capp):
    return Api(capp)


# ------------------------------------------------------------------ clock
def test_study_day_starts_at_four_am():
    c = Clock()
    assert c.study_day(datetime(2026, 10, 6, 1, 30, tzinfo=TBILISI)).isoformat() == "2026-10-05"
    assert c.study_day(datetime(2026, 10, 6, 4, 0, tzinfo=TBILISI)).isoformat() == "2026-10-06"


# --------------------------------------------------------------- database
def test_fresh_database_is_migrated(tmp_path):
    db = Database(tmp_path / "x.db")
    assert db.version == LATEST_VERSION
    tables = {r["name"] for r in db.query("SELECT name FROM sqlite_master WHERE type='table'")}
    assert set(USER_TABLES) <= tables
    assert db.scalar("PRAGMA journal_mode") == "wal"
    db.close()


def test_reopen_keeps_data_and_does_not_remigrate(tmp_path):
    db = Database(tmp_path / "x.db")
    with db.transaction() as tx:
        tx.execute("INSERT INTO profile (id, name, created_at) VALUES (1, 'ნიკუშა', 'now')")
    db.close()
    db = Database(tmp_path / "x.db")
    assert db.scalar("SELECT name FROM profile") == "ნიკუშა"
    db.close()


def test_transaction_rolls_back_on_error(tmp_path):
    db = Database(tmp_path / "x.db")
    with pytest.raises(RuntimeError):
        with db.transaction() as tx:
            tx.execute("INSERT INTO profile (id, name, created_at) VALUES (1, 'a', 'now')")
            raise RuntimeError("boom")
    assert db.scalar("SELECT COUNT(*) FROM profile") == 0
    db.close()


def test_newer_database_is_refused(tmp_path):
    path = tmp_path / "x.db"
    conn = sqlite3.connect(path)
    conn.execute(f"PRAGMA user_version = {LATEST_VERSION + 1}")
    conn.close()
    with pytest.raises(DatabaseError):
        Database(path)


# ------------------------------------------------------------ progression
def test_level_curve():
    assert [xp_to_reach(l) for l in (1, 2, 3, 4, 5)] == [0, 100, 283, 520, 800]
    assert level_info(0).level == 1
    assert level_info(99).level == 1
    assert level_info(100).level == 2
    info = level_info(150)
    assert info.level == 2 and info.level_start == 100 and info.next_level_at == 283
    assert 0 < info.progress < 1


def test_xp_for_attempt():
    assert xp_for_attempt(3, 1.0) == 30
    assert xp_for_attempt(3, 0.0) == 0
    assert xp_for_attempt(6, 1.0, streak_days=10) == 72   # +20 % cap
    assert xp_for_attempt(99, 1.0) == 60                   # clamped to difficulty 6


# ----------------------------------------------------------------- profile
def test_profile_lifecycle(capi):
    assert capi.get_profile()["data"] is None
    assert capi.get_dashboard()["error"]["code"] == "no_profile"
    created = capi.create_profile("  ნიკუშა  ", 12)["data"]
    assert created["name"] == "ნიკუშა" and created["daily_goal"] == 12 and created["level"]["level"] == 1
    assert capi.create_profile("სხვა", 5)["error"]["code"] == "profile_error"
    updated = capi.update_profile({"daily_goal": 20})["data"]
    assert updated["daily_goal"] == 20


@pytest.mark.parametrize("name, goal", [("", 10), ("x" * 41, 10), ("ნიკუშა", 0), ("ნიკუშა", 101), ("ნიკუშა", "abc")])
def test_profile_validation(capi, name, goal):
    r = capi.create_profile(name, goal)
    assert not r["ok"] and r["error"]["message_ka"]


def test_profile_survives_restart(tmp_home, clock):
    paths = AppPaths(resources=ROOT, user_data=tmp_home)
    a = Application.build(paths, clock=clock)
    a.profile.create("ნიკუშა", 10)
    a.profile.add_xp(150)
    a.close()
    b = Application.build(paths, clock=clock)
    s = b.profile.summary()
    assert s["name"] == "ნიკუშა" and s["level"]["xp"] == 150 and s["level"]["level"] == 2
    b.close()


def test_level_up_flag(capp):
    capp.profile.create("ნ", 10)
    assert capp.profile.add_xp(50)["leveled_up"] is False
    assert capp.profile.add_xp(60)["leveled_up"] is True


# ------------------------------------------------------------------ streak
def _day(clock, n):
    clock.advance(days=n)


def test_streak_counts_consecutive_days(capp, clock):
    p = capp.profile
    p.create("ნ", 10)
    p.register_study_day()
    assert p.effective_streak() == 1
    p.register_study_day()                       # same day twice → no change
    assert p.effective_streak() == 1
    for expected in (2, 3, 4):
        _day(clock, 1)
        p.register_study_day()
        assert p.effective_streak() == expected
    assert p.summary()["streak_best"] == 4


def test_late_night_counts_for_previous_day(capp, clock):
    p = capp.profile
    p.create("ნ", 10)
    p.register_study_day()                       # Oct 5, 18:00
    clock.set(datetime(2026, 10, 6, 2, 30))      # 02:30 → still Oct 5's study day
    p.register_study_day()
    assert p.effective_streak() == 1
    clock.set(datetime(2026, 10, 6, 19, 0))
    p.register_study_day()
    assert p.effective_streak() == 2


def test_streak_breaks_after_missed_day(capp, clock):
    p = capp.profile
    p.create("ნ", 10)
    p.register_study_day()
    _day(clock, 1); p.register_study_day()
    _day(clock, 2)                               # skipped a day, no freezes
    assert p.effective_streak() == 0             # shown as broken before studying
    p.register_study_day()
    assert p.effective_streak() == 1
    assert p.summary()["streak_best"] == 2


def test_streak_freeze_earned_and_used(capp, clock):
    p = capp.profile
    p.create("ნ", 10)
    for i in range(7):
        if i:
            _day(clock, 1)
        p.register_study_day()
    assert p.summary()["streak"] == 7 and p.summary()["streak_freezes"] == 1
    _day(clock, 2)                               # one day missed → freeze keeps it alive
    assert p.effective_streak() == 7
    p.register_study_day()
    s = p.summary()
    assert s["streak"] == 8 and s["streak_freezes"] == 0


# -------------------------------------------------------------- study time
def test_heartbeat_tracks_time_and_marks_study_day(capi, capp):
    capi.create_profile("ნ", 10)
    for _ in range(4):
        capi.heartbeat(60)
    assert capp.profile.summary()["studied_today"] is False   # 4 min < 5 min
    r = capi.heartbeat(60)["data"]
    assert r["today_seconds"] == 300 and r["streak"] == 1
    assert capp.profile.summary()["study_seconds_total"] == 300


def test_heartbeat_is_capped(capi, capp):
    capi.create_profile("ნ", 10)
    capi.heartbeat(100000)
    capi.heartbeat("nonsense")
    assert capp.profile.summary()["study_seconds_total"] == 60


def test_heartbeat_without_profile_is_harmless(capi):
    assert capi.heartbeat(30) == {"ok": True, "data": None}


# ------------------------------------------------------------- view logging
def test_log_view_and_continue(capi, capp):
    capi.create_profile("ნ", 10)
    assert capi.log_view("formula", "triangle-area")["data"] is True
    assert capi.log_view("formula", "triangle-area")["data"] is True   # deduplicated
    assert capi.log_view("formula", "no-such")["data"] is False
    assert capi.log_view("evil", "x")["data"] is False
    views = capp.repos.activity.recent(kinds=("view_formula",))
    assert len(views) == 1
    assert capp.dashboard.continue_item()["id"] == "triangle-area"


# -------------------------------------------------------- export / import
def _seed(capp):
    capp.profile.create("ნიკუშა", 15)
    capp.profile.add_xp(321)
    capp.profile.register_study_day()
    capp.repos.attempts.add(answered_at=capp.clock.now_iso(), study_day="2026-10-05", generator_id="g",
                            seed=1, topic_id="fractions", difficulty=2, is_correct=1, time_ms=4000)


def test_export_import_roundtrip(capp, capi, tmp_path, monkeypatch):
    _seed(capp)
    monkeypatch.setattr("mathos.api._documents_dir", lambda: tmp_path)
    out = capi.export_progress()["data"]
    text = open(out["path"], encoding="utf-8").read()
    data = json.loads(text)
    assert data["format"] == "mathos-backup" and data["tables"]["profile"][0]["name"] == "ნიკუშა"

    capi.reset_progress("წაშლა")
    assert capi.get_profile()["data"] is None

    result = capi.import_progress(text)["data"]
    assert result["imported"]["attempts"] == 1
    s = capi.get_profile()["data"]
    assert s["name"] == "ნიკუშა" and s["level"]["xp"] == 321 and s["totals"]["attempted"] == 1


def test_export_via_native_dialog(capp, tmp_path):
    _seed(capp)

    class Dialog:
        def ask_save_path(self, default_name):
            assert default_name.startswith("math_profile_backup_")
            return tmp_path / "chosen"

    api = Api(capp, save_dialog=Dialog())
    path = api.export_progress()["data"]["path"]
    assert path.endswith("chosen") or path.endswith(".json")

    class Cancel:
        def ask_save_path(self, default_name):
            return None

    assert Api(capp, save_dialog=Cancel()).export_progress()["data"] is None


@pytest.mark.parametrize("bad", [
    "not json",
    json.dumps({"format": "other"}),
    json.dumps({"format": "mathos-backup", "schema_version": LATEST_VERSION + 1, "tables": {}}),
    json.dumps({"format": "mathos-backup", "schema_version": 1, "tables": {"evil": []}}),
    json.dumps({"format": "mathos-backup", "schema_version": 1, "tables": {"profile": [{"id": 1, "hack": 1}]}}),
    json.dumps({"format": "mathos-backup", "schema_version": 1, "tables": {"profile": "x"}}),
    # passes structure checks but violates a CHECK constraint → whole import must roll back
    json.dumps({"format": "mathos-backup", "schema_version": 1, "tables": {
        "profile": [{"id": 1, "name": "x", "created_at": "t", "xp": -5}]}}),
])
def test_bad_import_is_rejected_and_data_untouched(capp, capi, bad):
    _seed(capp)
    r = capi.import_progress(bad)
    assert not r["ok"] and r["error"]["message_ka"]
    s = capi.get_profile()["data"]
    assert s["name"] == "ნიკუშა" and s["level"]["xp"] == 321


def test_reset_requires_confirmation_and_snapshots(capp, capi):
    _seed(capp)
    assert not capi.reset_progress("yes")["ok"]
    assert capi.get_profile()["data"] is not None
    r = capi.reset_progress("წაშლა")["data"]
    assert r["safety_snapshot"].startswith("pre-reset")
    assert capi.get_profile()["data"] is None
    # the snapshot really contains the old data
    snap = capp.paths.backups_dir / r["safety_snapshot"]
    conn = sqlite3.connect(snap)
    assert conn.execute("SELECT name FROM profile").fetchone()[0] == "ნიკუშა"
    conn.close()


def test_auto_snapshot_once_per_day_and_pruned(capp, clock):
    _seed(capp)
    first = capp.backups.auto_snapshot_if_due()
    assert first is not None
    assert capp.backups.auto_snapshot_if_due() is None       # < 24 h
    for i in range(20):                                      # fake older snapshots
        when = clock.now() - timedelta(days=i + 2)
        (capp.paths.backups_dir / f"auto-{when:%Y%m%d-%H%M%S}.db").write_bytes(b"x")
    clock.advance(days=2)
    assert capp.backups.auto_snapshot_if_due() is not None
    assert len(list(capp.paths.backups_dir.glob("auto-*.db"))) == 14


def test_no_snapshot_without_profile(capp):
    assert capp.backups.auto_snapshot_if_due() is None


def test_newer_database_message_and_startup(tmp_path, monkeypatch, capsys):
    """An old copy of the app meeting a newer database: a clear Georgian message, exit code 2, data untouched."""
    from mathos.__main__ import main
    from mathos.data.db import NewerDatabaseError
    from mathos.data.migrations import APP_VERSION_FOR_SCHEMA

    assert set(APP_VERSION_FOR_SCHEMA) == {v for v, _ in MIGRATIONS}               # every schema has its app version
    path = tmp_path / "x.db"
    conn = sqlite3.connect(path)
    conn.execute(f"PRAGMA user_version = {LATEST_VERSION + 1}")
    conn.close()
    with pytest.raises(NewerDatabaseError) as err:
        Database(path)
    assert "ძველი ვერსია" in err.value.message_ka and "არ წაშლილა" in err.value.message_ka

    home = tmp_path / "home"
    home.mkdir()
    db = home / "mathos.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE keep (x)")
    conn.execute(f"PRAGMA user_version = {LATEST_VERSION + 1}")
    conn.commit()
    conn.close()
    before = db.read_bytes()
    monkeypatch.setenv("MATHOS_HOME", str(home))
    assert main([]) == 2
    out = capsys.readouterr().err
    assert "ვერ გაიხსნა" in out and str(home) in out
    assert db.read_bytes() == before and not list(home.glob("mathos.db.damaged-*"))
