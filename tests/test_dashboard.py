"""Phase 3: mastery model, recommendations, achievements, dashboard aggregate."""

from datetime import datetime, timedelta, timezone

import pytest

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths
from mathos.services.achievements import ProgressSnapshot, is_met, load_achievements
from mathos.services.mastery import AttemptFact, attempt_score, compute_mastery, difficulty_ceiling, mastery_label
from mathos.services.recommend import curriculum_path

UTC = timezone.utc
T0 = datetime(2026, 10, 1, 12, 0, tzinfo=UTC)


# ------------------------------------------------------------------ mastery
def facts(pattern, difficulty=3, start=T0, step=timedelta(minutes=5)):
    return [AttemptFact(start + i * step, difficulty, ch == "1") for i, ch in enumerate(pattern)]


def test_no_attempts_is_zero():
    r = compute_mastery([], T0)
    assert r.mastery == 0 and r.attempts == 0 and mastery_label(0, 0) == "დაუწყებელი"


def test_attempt_score_rules():
    base = dict(answered_at=T0, difficulty=2)
    assert attempt_score(AttemptFact(**base, is_correct=True)) == 1.0
    assert attempt_score(AttemptFact(**base, is_correct=True, hints_used=1)) == 0.8
    assert attempt_score(AttemptFact(**base, is_correct=True, hints_used=3)) == 0.4
    assert attempt_score(AttemptFact(**base, is_correct=True, solution_viewed=True)) == 0.0
    assert attempt_score(AttemptFact(**base, is_correct=False)) == 0.0
    assert attempt_score(AttemptFact(**base, is_correct=True, slow=True)) == pytest.approx(0.9)


def test_mastery_is_bounded_and_monotone_in_correctness():
    good = compute_mastery(facts("1111111111"), T0 + timedelta(hours=1))
    mixed = compute_mastery(facts("1010101010"), T0 + timedelta(hours=1))
    bad = compute_mastery(facts("0000000000"), T0 + timedelta(hours=1))
    assert 0 <= bad.mastery < mixed.mastery < good.mastery <= 1
    assert bad.mastery == 0


def test_more_evidence_more_confidence():
    few = compute_mastery(facts("11"), T0 + timedelta(hours=1))
    many = compute_mastery(facts("1111111111"), T0 + timedelta(hours=1))
    assert few.confidence < many.confidence and few.mastery < many.mastery


def test_recent_answers_matter_more_but_one_answer_cannot_swing_it():
    improving = compute_mastery(facts("0000011111"), T0 + timedelta(hours=1))
    declining = compute_mastery(facts("1111100000"), T0 + timedelta(hours=1))
    assert improving.performance > declining.performance
    before = compute_mastery(facts("1111111111"), T0 + timedelta(hours=1))
    after = compute_mastery(facts("11111111110"), T0 + timedelta(hours=1))
    assert before.performance - after.performance < 0.2


def test_forgetting_lowers_mastery_over_time():
    history = facts("11111111")
    fresh = compute_mastery(history, T0 + timedelta(hours=1))
    later = compute_mastery(history, T0 + timedelta(days=30))
    assert later.mastery < fresh.mastery and later.retention < fresh.retention


def test_spaced_practice_builds_stability():
    massed = facts("11111111", step=timedelta(minutes=2))
    spaced = facts("11111111", step=timedelta(days=2))
    assert compute_mastery(spaced, spaced[-1].answered_at).stability_days > \
        compute_mastery(massed, massed[-1].answered_at).stability_days


def test_difficulty_ceiling():
    h = facts("111", difficulty=2) + facts("101", difficulty=4, start=T0 + timedelta(hours=1))
    assert difficulty_ceiling(h) == 2
    h += facts("11", difficulty=4, start=T0 + timedelta(hours=2))
    assert difficulty_ceiling(h) == 4


# ---------------------------------------------------------- recommendations
@pytest.fixture()
def clock():
    return FixedClock(datetime(2026, 10, 5, 18, 0, tzinfo=timezone(timedelta(hours=4))))


@pytest.fixture()
def capp(tmp_home, clock):
    a = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), clock=clock)
    a.profile.create("ნიკუშა", 10)
    yield a
    a.close()


def add_attempts(app, topic, pattern, difficulty=2):
    for ch in pattern:
        app.clock.advance(minutes=3)
        app.repos.attempts.add(answered_at=app.clock.now_iso(), study_day=app.profile.today().isoformat(),
                               generator_id="test", seed=1, topic_id=topic, difficulty=difficulty,
                               is_correct=int(ch == "1"), time_ms=10000)


def test_curriculum_path_respects_prerequisites(capp):
    path = curriculum_path(capp.content)
    pos = {t: i for i, t in enumerate(path)}
    assert len(path) == len(capp.content.topics)
    for topic in capp.content.topics.values():
        for pre in topic.prerequisites:
            assert pos[pre] < pos[topic.id], (pre, topic.id)


def test_first_recommendation_starts_from_foundations(capp):
    rec = capp.dashboard.build()["recommendation"]
    assert rec["topic_id"] == "arithmetic" and rec["kind"] == "next"
    assert rec["headline_ka"] == "დღეს გირჩევთ: არითმეტიკული მოქმედებები"


def test_studied_topics_move_the_path_forward(capp):
    api = Api(capp)
    api.log_view("topic", "arithmetic")
    rec = capp.dashboard.build()["recommendation"]
    assert rec["topic_id"] != "arithmetic" and rec["kind"] == "next"
    assert all(p in {"arithmetic"} for p in capp.content.topics[rec["topic_id"]].prerequisites)


def test_weak_topic_is_recommended(capp):
    add_attempts(capp, "linear-equations", "1111111111")
    add_attempts(capp, "percentages", "0100100010")
    rec = capp.dashboard.build()["recommendation"]
    assert rec["topic_id"] == "percentages" and rec["kind"] == "weak"
    assert rec["formulas"] and rec["formulas"][0]["id"] == "percent-of-number"


def test_weak_prerequisite_is_recommended_first(capp):
    add_attempts(capp, "fractions", "0001000100")             # foundation is weak
    add_attempts(capp, "percentages", "0010000100")           # depends on fractions
    rec = capp.dashboard.build()["recommendation"]
    assert rec["topic_id"] == "fractions" and rec["kind"] in ("prerequisite", "weak")


def test_weakest_list_needs_evidence(capp):
    add_attempts(capp, "fractions", "00")                     # only 2 attempts → not listed
    add_attempts(capp, "percentages", "0101010")
    weakest = capp.dashboard.build()["weakest"]
    assert [w["topic_id"] for w in weakest] == ["percentages"]


# ------------------------------------------------------------- achievements
def test_achievement_definitions_are_valid():
    defs = load_achievements(ROOT / "content" / "achievements.json")
    names = {a.name_ka for a in defs}
    for required in ("პირველი 10 ამოცანა", "100 ამოცანა", "500 ამოცანა", "1000 ამოცანა", "7 დღე ზედიზედ",
                     "30 დღე ზედიზედ", "90% სიზუსტე", "ტრიგონომეტრიის ოსტატი", "გეომეტრიის ოსტატი",
                     "ფორმულების მცოდნე"):
        assert required in names


def test_achievement_conditions():
    snap = ProgressSnapshot(correct_total=95, attempted_total=100, streak=7,
                            category_mastery={"trigonometry": 0.91}, formulas_learned=3)
    assert is_met({"type": "correct_total", "value": 10}, snap)
    assert not is_met({"type": "correct_total", "value": 100}, snap)
    assert is_met({"type": "streak", "value": 7}, snap)
    assert is_met({"type": "accuracy", "value": 0.9, "min_attempts": 100}, snap)
    assert not is_met({"type": "accuracy", "value": 0.9, "min_attempts": 101}, snap)
    assert is_met({"type": "category_mastery", "category": "trigonometry", "value": 0.9}, snap)
    assert not is_met({"type": "category_mastery", "category": "geometry", "value": 0.9}, snap)


def test_achievement_unlocks_once(capp):
    add_attempts(capp, "fractions", "1" * 10)
    first = capp.achievements.evaluate()
    assert [a["id"] for a in first] == ["first-solve", "solved-10"]
    assert capp.achievements.evaluate() == []
    assert capp.dashboard.build()["achievements_unlocked"] == 2


# ---------------------------------------------------------------- dashboard
def test_dashboard_aggregate_shape(capp):
    add_attempts(capp, "fractions", "1101")
    d = Api(capp).get_dashboard()["data"]
    assert d["profile"]["name"] == "ნიკუშა"
    assert d["goal"] == {"target": 10, "done": 4, "progress": 0.4}
    assert d["profile"]["accuracy"] == 0.75
    assert len(d["week"]) == 7 and d["week"][-1]["attempted"] == 4
    assert len(d["categories"]) == 10 and 0 <= d["overall_mastery"] <= 1
    assert d["achievements_total"] == 20


def test_dashboard_goal_progress_caps_at_one(capp):
    add_attempts(capp, "fractions", "1" * 14)
    assert capp.dashboard.build()["goal"]["progress"] == 1.0


def test_curriculum_includes_mastery_when_profile_exists(capp):
    add_attempts(capp, "fractions", "11111")
    tree = Api(capp).get_curriculum()["data"]
    fractions = next(t for c in tree for t in c["topics"] if t["id"] == "fractions")
    assert fractions["attempts"] == 5 and fractions["mastery"] > 0
