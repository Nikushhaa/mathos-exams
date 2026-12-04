"""Phase 9: spaced-repetition formula review, daily mission, new achievements."""

from datetime import datetime, timezone

import pytest

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths
from mathos.generators import all_generators
from mathos.services.review import AGAIN_MINUTES, MIN_EASE, schedule

T0 = datetime(2026, 10, 5, 10, 0, tzinfo=timezone.utc)


@pytest.fixture()
def env(tmp_home):
    clock = FixedClock(T0)
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), clock)
    api = Api(app)
    api.create_profile("ნინო", 10)
    yield app, api, clock
    app.close()


def ok(r):
    assert r["ok"], r
    return r["data"]


# ------------------------------------------------------------------ SM-2
def test_schedule_progression():
    ease, iv, reps, lapse = schedule(2.5, 0, 0, 2)
    assert (iv, reps, lapse) == (1.0, 1, 0)
    ease, iv, reps, _ = schedule(ease, iv, reps, 2)
    assert (iv, reps) == (3.0, 2)
    ease, iv, reps, _ = schedule(ease, iv, reps, 2)
    assert iv == pytest.approx(7.5) and reps == 3
    e2, iv2, r2, l2 = schedule(ease, iv, reps, 0)                # forgot
    assert (iv2, r2, l2) == (0.0, 0, 1) and e2 == pytest.approx(ease - 0.2)
    assert schedule(1.35, 5, 4, 0)[0] == MIN_EASE                # ease never below the floor
    assert schedule(2.5, 0, 0, 3)[1] == 3.0                      # easy first time → 3 days
    assert schedule(2.5, 10, 4, 1)[1] == pytest.approx(12.0)     # hard → ×1.2
    assert schedule(2.95, 10, 4, 3)[0] == 3.0                    # ease capped


# ------------------------------------------------------------------ review
def test_viewing_a_formula_adds_card_for_tomorrow(env):
    app, api, clock = env
    assert ok(api.log_view("formula", "triangle-area"))
    assert ok(api.get_formula("triangle-area"))["in_review"]
    assert ok(api.review_queue())["cards"] == []                 # not due yet: first recall is tomorrow
    clock.advance(hours=21)
    cards = ok(api.review_queue())["cards"]
    assert [c["formula_id"] for c in cards] == ["triangle-area"]
    c = cards[0]
    assert c["is_new"] and c["prompt_ka"] and c["answer_latex"] and len(c["grades"]) == 4


def test_grading_moves_due_date_and_counts(env):
    app, api, clock = env
    ok(api.review_add("pythagorean-theorem"))
    r = ok(api.review_grade("pythagorean-theorem", 0))
    assert r["next_ka"] == f"{AGAIN_MINUTES} წთ"
    assert ok(api.review_queue())["cards"] == []
    clock.advance(minutes=AGAIN_MINUTES + 1)
    assert len(ok(api.review_queue())["cards"]) == 1             # forgotten → back the same day
    for _ in range(3):
        r = ok(api.review_grade("pythagorean-theorem", 2))
        clock.advance(days=8)
    assert r["learned"]
    st = ok(api.review_queue())["stats"]
    assert st["learned"] == 1 and st["total"] == 1
    assert app.reviews.reviews_done() == 4
    assert not api.review_grade("pythagorean-theorem", 7)["ok"]
    assert not api.review_grade("no-such", 2)["ok"]
    assert ok(api.review_remove("pythagorean-theorem")) and ok(api.review_queue())["stats"]["total"] == 0


def test_new_batch_comes_from_working_topics(env):
    app, api, _ = env
    data = ok(api.review_add_new(5))
    assert len(data["added"]) == 5 and len(data["cards"]) == 5
    again = ok(api.review_add_new(5))
    assert not set(again["added"]) & set(data["added"])          # never adds a card twice


# ------------------------------------------------------------------ daily mission
def test_new_student_plan_starts_with_basics(env):
    app, api, _ = env
    d = ok(api.get_daily())
    assert d["total"] == 10 and d["done"] == 0 and not d["completed"]
    assert {g["kind"] for g in d["groups"]} <= {"start", "next"}
    plan = app.daily.today_plan()
    gens = all_generators()
    for it in plan["items"]:
        assert it["generator_id"] in gens and 1 <= it["difficulty"] <= 2
    assert ok(api.get_daily()) == d                              # stable for the day


def test_plan_targets_weak_topics_and_mistakes(env):
    app, api, clock = env
    sid = ok(api.start_practice({"scope": "topic", "topic_id": "fractions", "difficulty": 2, "count": 4}))["session_id"]
    for _ in range(4):
        ok(api.practice_submit(sid, "123456"))                     # all wrong → weak topic + 4 mistakes
        ok(api.practice_next(sid))
    clock.advance(days=1)
    d = ok(api.get_daily())
    kinds = {g["kind"] for g in d["groups"]}
    assert "mistake" in kinds and "weak" in kinds
    plan = app.daily.today_plan()
    assert plan["items"][0]["kind"] == "mistake" and plan["items"][0]["mistake_id"]
    assert sum(1 for i in plan["items"] if i["kind"] == "mistake") == 2      # 20 % of 10
    assert any(i["topic_id"] == "fractions" and i["kind"] == "weak" for i in plan["items"])


def test_completing_the_mission_gives_bonus_and_achievement(env):
    app, api, _ = env
    st = ok(api.start_daily())
    sid = st["session_id"]
    assert st["count"] == 10
    xp_before = app.profile.require().xp
    last = None
    for i in range(10):
        session = app.exercises._live[sid]
        slot = session.slots[session.current]
        if i < 6:
            last = ok(api.practice_submit(sid, slot.problem.answer.value))
        else:
            last = ok(api.practice_reveal(sid))
        if i < 9:
            ok(api.practice_next(sid))
    assert last["mission"]["completed"] and last["mission"]["bonus_xp"] == 50
    d = ok(api.get_daily())
    assert d["completed"] and d["done"] == 10 and d["correct"] == 6
    earned = sum(r["xp_awarded"] for r in app.db.query("SELECT xp_awarded FROM attempts"))
    assert app.profile.require().xp == xp_before + earned + 50
    unlocked = {a["id"] for a in ok(api.get_achievements()) if a["unlocked_at"]}
    assert "mission-1" in unlocked
    r = api.start_daily()
    assert not r["ok"] and "შესრულებულია" in r["error"]["message_ka"]
    assert ok(api.get_dashboard())["mission"]["completed"]


def test_mission_resumes_only_remaining_items_and_renews_next_day(env):
    app, api, clock = env
    sid = ok(api.start_daily())["session_id"]
    for _ in range(3):
        ok(api.practice_reveal(sid))
        ok(api.practice_next(sid))
    assert ok(api.get_daily())["done"] == 3
    st = ok(api.start_daily())
    assert st["count"] == 7
    clock.advance(days=1)
    d = ok(api.get_daily())
    assert d["done"] == 0 and d["history"][1]["done"] == 3 and not d["history"][1]["completed"]


def test_new_achievement_conditions_load(env):
    app, _, _ = env
    ids = {a.id for a in app.achievements.definitions}
    assert {"mission-1", "mission-7", "mistakes-10", "hard-10", "reviews-50", "formulas-10", "streak-3"} <= ids
    snap = app.achievements.snapshot()
    assert snap.missions_completed == 0 and snap.reviews_done == 0
