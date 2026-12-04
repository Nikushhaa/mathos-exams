"""Phase 11: calculator, performance with a long history."""

import time
from datetime import datetime, timedelta, timezone

import pytest

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.errors import AnswerParseError
from mathos.core.paths import AppPaths
from mathos.mathcore.calculator import calculate


@pytest.mark.parametrize("expr, mode, decimal, exact", [
    ("2+3*4", "deg", "14", None),
    ("sin 30", "deg", "0,5", r"\frac{1}{2}"),
    ("cos(120) + tg 45", "deg", "0,5", r"\frac{1}{2}"),
    ("sin(pi/6)", "rad", "0,5", r"\frac{1}{2}"),
    ("arcsin(0,5)", "deg", "30", None),
    ("arcsin(0.5)", "rad", "0,5235987756", r"\frac{\pi}{6}"),
    ("√2·√8", "deg", "4", None),
    ("sqrt(12)", "deg", "3,4641016151", r"2 \sqrt{3}"),
    ("1/3 + 1/6", "deg", "0,5", r"\frac{1}{2}"),
    ("2^10", "deg", "1024", None),
    ("log_2(8)", "deg", "3", None),
    ("lg 1000", "deg", "3", None),
    ("5!", "deg", "120", None),
    ("2,5 * 4", "deg", "10", None),
    ("100/7", "deg", "14,2857142857", r"\frac{100}{7}"),
    ("abs(-3) + 2π", "deg", "9,2831853072", r"3 + 2 \pi"),
])
def test_calculator_values(expr, mode, decimal, exact):
    r = calculate(expr, mode)
    assert r["decimal"] == decimal
    assert r["exact_latex"] == exact


@pytest.mark.parametrize("expr", ["", "1/0", "tg 90", "sqrt(-4)", "x + 1", "2 +", "import os", "a" * 300])
def test_calculator_rejects_with_georgian_message(expr):
    with pytest.raises(AnswerParseError) as e:
        calculate(expr, "deg")
    assert e.value.message_ka


def test_calculator_degrees_do_not_leak_into_answer_checking():
    # the degree functions are only used by the calculator; answers still read sin(30) as radians
    from mathos.mathcore.answers import parse_expression
    import sympy as sp
    assert parse_expression("sin(30)") == sp.sin(30)


def test_calculate_endpoint(tmp_home):
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home))
    api = Api(app)
    assert api.calculate("sin 30", "deg")["data"]["decimal"] == "0,5"
    r = api.calculate("1/0")
    assert not r["ok"] and r["error"]["message_ka"]
    app.close()


def test_long_history_stays_fast(tmp_home):
    clock = FixedClock(datetime(2026, 10, 5, 10, tzinfo=timezone.utc))
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), clock)
    app.profile.create("ანა", 10)
    topics = [t for t in app.content.topics][:40]
    rows = []
    for i in range(6000):                                     # ~ a year of daily practice
        t = clock.now() - timedelta(minutes=i * 80)
        rows.append((t.isoformat(), clock.study_day(t).isoformat(), "g", i, topics[i % len(topics)],
                     1 + i % 6, int(i % 3 != 0), 20000, 10))
    with app.db.transaction() as tx:
        tx.executemany("INSERT INTO attempts (answered_at, study_day, generator_id, seed, topic_id, difficulty, is_correct, "
                       "time_ms, xp_awarded) VALUES (?,?,?,?,?,?,?,?,?)", rows)
    api = Api(app)
    t0 = time.perf_counter()
    assert api.get_dashboard()["ok"]
    first = time.perf_counter() - t0
    t0 = time.perf_counter()
    assert api.get_progress("all")["ok"] and api.get_curriculum()["ok"] and api.get_daily()["ok"]
    rest = time.perf_counter() - t0
    assert first < 3.0, first
    assert rest < 3.0, rest
    # cached mastery is invalidated by a new attempt
    before = app.stats.topic_results()
    with app.db.transaction() as tx:
        tx.execute("INSERT INTO attempts (answered_at, study_day, generator_id, seed, topic_id, difficulty, is_correct, time_ms) "
                   "VALUES (?,?,?,?,?,?,?,?)", (clock.now_iso(), clock.study_day().isoformat(), "g", 1, topics[0], 6, 1, 1000))
    after = app.stats.topic_results()
    assert after[topics[0]].attempts == before[topics[0]].attempts + 1
    app.close()


def _lum(hex_color):
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def test_text_colours_meet_wcag_aa():
    import re
    css = (ROOT / "ui" / "css" / "tokens.css").read_text(encoding="utf-8")
    tok = dict(re.findall(r"--(c-[a-z0-9-]+):\s*(#[0-9A-Fa-f]{6})", css))
    for fg in ("c-chalk", "c-chalk-2", "c-muted", "c-amber", "c-right", "c-wrong", "c-info"):
        for bg in ("c-ink", "c-panel", "c-panel-2"):
            hi, lo = sorted((_lum(tok[fg]), _lum(tok[bg])), reverse=True)
            assert (hi + 0.05) / (lo + 0.05) >= 4.5, (fg, bg)
