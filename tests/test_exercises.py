"""Phase 5: practice sessions — recording, XP, hints, reveal, adaptivity, timing, API."""

from datetime import datetime, timezone

import pytest

from conftest import ROOT
from mathos.api import Api, endpoint_names
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths

UTC = timezone.utc


@pytest.fixture()
def env(tmp_home):
    clock = FixedClock(datetime(2026, 10, 5, 10, 0, tzinfo=UTC))
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), clock)
    api = Api(app)
    assert api.create_profile("ნინო", 10)["ok"]
    yield app, api, clock
    app.close()


def ok(env_or_resp):
    assert env_or_resp["ok"], env_or_resp
    return env_or_resp["data"]


def correct_answer(app, sid):
    session = app.exercises._live[sid]
    return session.slots[session.current].problem.answer.value


def start(api, **cfg):
    base = {"scope": "topic", "topic_id": "linear-equations", "difficulty": 2, "count": 3}
    base.update(cfg)
    return ok(api.start_practice(base))


def test_practice_endpoints_registered():
    names = set(endpoint_names())
    assert {"practice_options", "start_practice", "practice_state", "practice_hint", "practice_reveal",
            "practice_submit", "practice_next", "finish_practice", "preview_answer"} <= names


def test_options_list_only_topics_with_generators(env):
    app, api, _ = env
    opts = ok(api.practice_options())
    assert opts["generator_count"] >= 45 and len(opts["difficulties"]) == 6
    topic_ids = {t["id"] for c in opts["categories"] for t in c["topics"]}
    assert "linear-equations" in topic_ids and "quadratic-equations" in topic_ids
    assert all(t["generators"] >= 1 for c in opts["categories"] for t in c["topics"])


def test_state_hides_answer_until_answered(env):
    app, api, _ = env
    st = start(api)
    assert st["count"] == 3 and st["index"] == 0 and not st["finished"]
    prob = st["problem"]
    assert "answer" not in prob and "steps" not in prob and prob["hint_count"] == 3
    assert prob["prompt_ka"] and prob["answer_format_ka"]
    assert "result" not in st


def test_correct_answer_records_attempt_and_xp(env):
    app, api, clock = env
    st = start(api)
    sid = st["session_id"]
    clock.advance(seconds=40)
    res = ok(api.practice_submit(sid, correct_answer(app, sid)))
    assert res["understood"] and res["correct"] and res["xp"] == 20     # 10 · d2 · score 1.0 · streak 1 → 20.4 → 20
    assert res["steps"] and res["answer_latex"]
    totals = app.repos.attempts.totals()
    assert totals == {"attempted": 1, "correct": 1, "incorrect": 0}
    row = app.db.query_one("SELECT * FROM attempts")
    assert row["time_ms"] == 40000 and row["difficulty"] == 2 and row["xp_awarded"] == 20
    assert app.profile.require().xp == 20
    assert app.profile.studied_today()                          # solving counts as studying today
    # second submit on the same problem is refused
    again = api.practice_submit(sid, "1")
    assert not again["ok"] and again["error"]["code"] == "practice"


def test_wrong_answer_shows_solution_and_logs_mistake(env):
    app, api, _ = env
    sid = start(api)["session_id"]
    import sympy as sp
    wrong = str(sp.sympify(correct_answer(app, sid)) + 1000)   # far from the answer: +7 was "double" when the answer was 7
    res = ok(api.practice_submit(sid, wrong))
    assert res["understood"] and not res["correct"] and res["xp"] == 0
    assert res["verdict_ka"].startswith("არასწორია")
    assert len(res["steps"]) >= 2
    assert app.repos.mistakes.count_open() == 1
    m = app.db.query_one("SELECT * FROM mistakes")
    assert m["user_answer"] == wrong and m["why_wrong"] == "wrong_answer"


def test_unreadable_answer_is_not_counted(env):
    app, api, _ = env
    sid = start(api)["session_id"]
    res = ok(api.practice_submit(sid, "abc??"))
    assert res["understood"] is False and res["message_ka"]
    assert app.repos.attempts.totals()["attempted"] == 0
    assert not api.practice_submit(sid, "   ")["ok"]           # empty input → error, not a wrong answer


def test_hints_reduce_xp_and_run_out(env):
    app, api, _ = env
    sid = start(api, difficulty=3)["session_id"]
    for n in (1, 2, 3):
        h = ok(api.practice_hint(sid))
        assert h["hints_used"] == n and h["hint"]["text_ka"]
    assert not api.practice_hint(sid)["ok"]
    st = ok(api.practice_state(sid))
    assert len(st["problem"]["hints_shown"]) == 3
    res = ok(api.practice_submit(sid, correct_answer(app, sid)))
    assert res["correct"] and res["xp"] == round(10 * 3 * 0.4 * 1.02)
    assert "მინიშნებით" in res["verdict_ka"]


def test_reveal_counts_as_not_solved(env):
    app, api, _ = env
    sid = start(api)["session_id"]
    res = ok(api.practice_reveal(sid))
    assert res["solution_viewed"] and not res["correct"] and res["steps"]
    row = app.db.query_one("SELECT * FROM attempts")
    assert row["solution_viewed"] == 1 and row["is_correct"] == 0 and row["xp_awarded"] == 0
    assert not api.practice_submit(sid, correct_answer(app, sid))["ok"]


def test_full_session_summary(env):
    app, api, clock = env
    sid = start(api, count=3)["session_id"]
    ok(api.practice_submit(sid, correct_answer(app, sid)))
    ok(api.practice_next(sid))
    ok(api.practice_submit(sid, "123456"))
    ok(api.practice_next(sid))
    ok(api.practice_reveal(sid))
    clock.advance(minutes=3)
    st = ok(api.practice_next(sid))
    assert st["finished"] and st["progress"] == ["correct", "wrong", "revealed"] or st["progress"][1] in ("wrong", "correct")
    s = st["summary"]
    assert s["answered"] == 3 and s["count"] == 3 and s["advice_ka"]
    assert s["by_topic"][0]["topic_id"] == "linear-equations"
    stored = app.repos.sessions.get(sid)
    assert stored["ended_at"] and '"summary"' in stored["config_json"]
    # finished session: actions refused, state still readable
    assert not api.practice_hint(sid)["ok"]
    assert ok(api.practice_state(sid))["finished"]


def test_time_limit_ends_session(env):
    app, api, clock = env
    sid = start(api, count=5, time_limit_min=1)["session_id"]
    assert ok(api.practice_state(sid))["time_left_s"] == 60
    clock.advance(seconds=61)
    st = ok(api.practice_state(sid))
    assert st["finished"] and st["summary"]["reason"] == "time"
    assert not api.practice_submit(sid, "1")["ok"]


def test_adaptive_difficulty_moves(env):
    app, api, _ = env
    st = start(api, difficulty="auto", count=8)
    sid = st["session_id"]
    session = app.exercises._live[sid]
    assert session.level == 1                                  # no history → start at 1
    for _ in range(2):
        ok(api.practice_submit(sid, correct_answer(app, sid)))
        ok(api.practice_next(sid))
    assert session.level == 2                                  # two clean solutions → up
    ok(api.practice_submit(sid, "999999"))
    assert session.level == 1                                  # a miss → down


def test_category_and_mixed_scopes_cover_several_generators(env):
    app, api, _ = env
    sid = ok(api.start_practice({"scope": "category", "category_id": "geometry", "difficulty": 2, "count": 10}))["session_id"]
    gens = {s.generator_id for s in app.exercises._live[sid].slots}
    assert len(gens) == 10                                     # round-robin: no repeats while the pool lasts
    sid2 = ok(api.start_practice({"scope": "mixed", "difficulty": 1, "count": 5}))["session_id"]
    assert ok(api.practice_state(sid2))["problem"]


def test_bad_configs_give_georgian_errors(env):
    _, api, _ = env
    for cfg in ({"scope": "topic", "topic_id": "nope"}, {"scope": "weird"}, {"scope": "mixed", "difficulty": 9},
                {"scope": "mixed", "count": "x"}):
        r = api.start_practice(cfg)
        assert not r["ok"] and r["error"]["message_ka"]
    r = api.start_practice({"scope": "topic", "topic_id": "trig-graphs"})   # topic without generators
    assert not r["ok"] and "სავარჯიშოები" in r["error"]["message_ka"]
    assert not api.practice_state(424242)["ok"]


def test_practice_requires_profile(tmp_home):
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home))
    r = Api(app).start_practice({"scope": "mixed"})
    assert not r["ok"]
    app.close()


def test_preview_answer(env):
    _, api, _ = env
    assert ok(api.preview_answer("3/4", "number"))["latex"] == r"\frac{3}{4}"
    assert "sqrt" in ok(api.preview_answer("2√3", "number"))["latex"]
    assert ok(api.preview_answer("2; -1", "set"))["latex"] == r"2;\; -1"
    assert ok(api.preview_answer("", "number"))["latex"] is None


def test_dashboard_reflects_practice(env):
    app, api, _ = env
    sid = start(api, count=2)["session_id"]
    ok(api.practice_submit(sid, correct_answer(app, sid)))
    dash = ok(api.get_dashboard())
    assert dash["goal"]["done"] == 1 and dash["profile"]["level"]["xp"] > 0
    unlocked = {a["id"] for a in ok(api.get_achievements()) if a["unlocked_at"]}
    assert "first-solve" in unlocked


def test_wrong_answer_gets_diagnosis_and_writeup(env):
    app, api, _ = env
    import sympy as sp
    sid = start(api, count=5)["session_id"]
    for _ in range(5):
        ans = sp.sympify(correct_answer(app, sid))
        if ans != 0:
            break
        ok(api.practice_reveal(sid))
        ok(api.practice_next(sid))
    res = ok(api.practice_submit(sid, str(-ans)))
    assert not res["correct"] and res["diagnosis"]["id"] == "sign"
    assert "ნიშანი" in res["diagnosis"]["title_ka"]
    w = res["writeup"]
    assert w["given"] and w["find_ka"] and w["solution"] and w["answer_latex"] == res["answer_latex"]
    m = app.db.query_one("SELECT why_wrong FROM mistakes ORDER BY id DESC LIMIT 1")
    assert m["why_wrong"] == "sign"
    # the write-up also comes with the state after reload
    assert ok(api.practice_state(sid))["result"]["diagnosis"]["id"] == "sign"
