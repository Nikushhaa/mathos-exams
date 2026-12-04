"""Phase 7: progress aggregate — every number is re-derived from the attempts table (replay tests)."""

from datetime import datetime, timedelta, timezone

import pytest

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths
from mathos.services.mastery import AttemptFact, compute_mastery

UTC = timezone.utc
NOW = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)


@pytest.fixture()
def papp(tmp_home):
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), FixedClock(NOW))
    app.profile.create("ანა", 10)
    yield app
    app.close()


def add(app, topic, pattern, days_ago, difficulty=2, seconds=0):
    with app.db.transaction() as tx:
        for i, ch in enumerate(pattern):
            t = NOW - timedelta(days=days_ago, minutes=len(pattern) - i)
            tx.execute("INSERT INTO attempts (answered_at, study_day, generator_id, seed, topic_id, difficulty, is_correct, "
                       "time_ms, xp_awarded) VALUES (?,?,?,?,?,?,?,?,?)",
                       (t.isoformat(), app.clock.study_day(t).isoformat(), "g", i, topic, difficulty, int(ch == "1"),
                        20000, 20 if ch == "1" else 0))
        if seconds:
            day = app.clock.study_day(NOW - timedelta(days=days_ago)).isoformat()
            tx.execute("INSERT INTO study_sessions (mode, study_day, started_at, active_seconds) VALUES ('app', ?, ?, ?)",
                       (day, NOW.isoformat(), seconds))


def test_empty_profile_progress(papp):
    d = papp.progress.build("week")
    assert d["overview"]["attempted"] == 0 and d["overview"]["overall_mastery"] == 0
    assert len(d["series"]["points"]) == 7 and d["series"]["totals"]["accuracy"] is None
    assert len(d["topics"]) == 76 and len(d["categories"]) == 10
    assert d["strongest"] == [] and d["weakest"] == []
    assert len(d["heatmap"]["cells"]) >= 7 * 25 and all(c["level"] == 0 for c in d["heatmap"]["cells"])


def test_mastery_replay_matches_model(papp):
    add(papp, "fractions", "1101101", days_ago=5, difficulty=3)
    add(papp, "fractions", "111", days_ago=1, difficulty=4)
    add(papp, "percentages", "0010", days_ago=2)
    d = papp.progress.build("month")
    rows = {t["topic_id"]: t for t in d["topics"]}
    facts = [AttemptFact(datetime.fromisoformat(r["answered_at"]), r["difficulty"], bool(r["is_correct"]))
             for r in papp.db.query("SELECT * FROM attempts WHERE topic_id='fractions' ORDER BY answered_at")]
    expected = compute_mastery(facts, NOW)
    assert rows["fractions"]["mastery"] == expected.mastery
    assert rows["fractions"]["ceiling"] == expected.ceiling
    assert rows["fractions"]["attempts"] == 10 and rows["fractions"]["correct"] == 8
    assert rows["percentages"]["mastery"] < rows["fractions"]["mastery"]
    assert d["strongest"][0]["topic_id"] == "fractions" and d["weakest"][0]["topic_id"] == "percentages"


def test_series_heatmap_and_difficulty_sum_to_totals(papp):
    add(papp, "fractions", "1100", days_ago=0, seconds=600)
    add(papp, "roots", "101", days_ago=3, difficulty=5)
    add(papp, "roots", "1", days_ago=20)
    week = papp.progress.build("week")
    assert week["series"]["totals"]["attempted"] == 7 and week["series"]["totals"]["correct"] == 4
    assert week["series"]["points"][-1]["day"] == papp.profile.today().isoformat()
    assert week["series"]["points"][-1]["attempted"] == 4 and week["series"]["points"][-1]["seconds"] == 600
    month = papp.progress.build("month")
    assert month["series"]["totals"]["attempted"] == 8
    assert sum(p["xp"] for p in month["series"]["points"]) == 5 * 20
    assert sum(r["attempted"] for r in month["difficulty"]) == 8
    diff5 = next(r for r in month["difficulty"] if r["level"] == 5)
    assert diff5["attempted"] == 3 and diff5["correct"] == 2
    cells = {c["day"]: c for c in month["heatmap"]["cells"]}
    today = cells[papp.profile.today().isoformat()]
    assert today["attempted"] == 4 and today["minutes"] == 10 and today["level"] == 4
    assert month["overview"]["days_active"] == 3
    cat = next(c for c in month["categories"] if c["id"] == "numbers")
    assert cat["attempts"] == 8 and cat["started"] == 2


def test_long_history_uses_weekly_buckets(papp):
    add(papp, "fractions", "1", days_ago=200)
    add(papp, "fractions", "0", days_ago=0)
    d = papp.progress.build("all")
    assert d["series"]["bucket"] == "week"
    assert d["series"]["totals"]["attempted"] == 2 and d["series"]["totals"]["active_days"] == 2
    assert sum(p["attempted"] for p in d["series"]["points"]) == 2


def test_progress_api(papp):
    api = Api(papp)
    r = api.get_progress("nonsense")
    assert r["ok"] and r["data"]["range"] == "month"
    assert api.get_progress("all")["data"]["range"] == "all"
