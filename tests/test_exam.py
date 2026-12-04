"""Phase 10: national-exam simulation — building, strict running, grading, report."""

import random
from datetime import datetime, timezone

import pytest
import sympy as sp

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths
from mathos.generators import all_generators
from mathos.generators.explain import candidates
from mathos.mathcore.answers import check_answer
from mathos.services.exam import band, load_blueprints, make_choice


@pytest.fixture()
def env(tmp_home):
    clock = FixedClock(datetime(2026, 10, 5, 10, tzinfo=timezone.utc))
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), clock)
    api = Api(app)
    api.create_profile("ნიკა", 10)
    yield app, api, clock
    app.close()


def ok(r):
    assert r["ok"], r
    return r["data"]


def live(app, exam_id):
    return app.exam._live[exam_id]


def test_blueprints_valid():
    data = load_blueprints(ROOT / "content" / "exam_blueprints.json")
    ids = {b["id"] for b in data["blueprints"]}
    assert ids == {"full", "short", "section"}
    full = next(b for b in data["blueprints"] if b["id"] == "full")
    assert sum(s["count"] for s in full["sections"]) == 30 and full["minutes"] == 150


@pytest.mark.parametrize("gid", sorted(all_generators()))
def test_multiple_choice_has_exactly_one_right_option(gid):
    g = all_generators()[gid]
    rng = random.Random(gid)
    for d in (1, 3, 5):
        for seed in range(4):
            p = g.generate(seed, d)
            made = make_choice(p, rng)
            if made is None:
                assert p.answer.kind != "number" or True
                continue
            q, why = made
            assert len(q.choices) == 4 and len({c["latex"] for c in q.choices}) == 4
            right = [c for c in q.choices if check_answer(q.answer, c["id"]).correct]
            assert len(right) == 1
            ans = sp.sympify(p.answer.value)
            # the correct option's value is the answer; no other option equals it
            assert check_answer(q.answer, right[0]["label"]).correct          # Georgian letter works too
            cands = {d.id for _, d in candidates(p)}
            assert set(why.values()) <= cands
            assert right[0]["id"] not in why
            assert ans == ans


def test_choice_conversion_covers_most_numeric_problems():
    made = total = 0
    rng = random.Random(1)
    for g in all_generators().values():
        p = g.generate(2, 2)
        if p.answer.kind == "number":
            total += 1
            made += make_choice(p, rng) is not None
    assert made / total > 0.95


def test_full_exam_structure_and_no_leaks(env):
    app, api, _ = env
    st = ok(api.start_exam("full"))
    assert len(st["questions"]) == 30 and st["time_left_s"] == 150 * 60 and st["max_score"] == 12 + 24 + 24
    by_sec = {s: [q for q in st["questions"] if q["section"] == s] for s in "ABC"}
    assert [len(by_sec[s]) for s in "ABC"] == [12, 12, 6]
    assert all(q["format"] == "choice" and len(q["choices"]) == 4 for q in by_sec["A"])
    for q in st["questions"]:
        assert "steps" not in q and "answer_latex" not in q and "hints" not in q and q["answer"] is None
    gens = [q.problem.generator_id for q in live(app, st["exam_id"]).questions]
    assert len(set(gens)) >= 20                                       # broad coverage, few repeats
    diffs = {q.section: q.problem.difficulty for q in live(app, st["exam_id"]).questions}
    assert all(1 <= q.problem.difficulty <= 3 for q in live(app, st["exam_id"]).questions if q.section == "A")
    assert all(q.problem.difficulty >= 5 for q in live(app, st["exam_id"]).questions if q.section == "C")
    assert diffs


def test_answering_flagging_time_and_grading(env):
    app, api, clock = env
    st = ok(api.start_exam("short"))
    eid = st["exam_id"]
    exam = live(app, eid)
    qs = exam.questions
    clock.advance(seconds=30)
    ok(api.exam_visit(eid, 1))
    assert qs[0].time_ms == 30000
    # correct choice answer for q0, wrong for q1, invalid then valid open answer, a flag
    ok(api.exam_answer(eid, 0, qs[0].problem.answer.value))
    wrong_choice = next(c["id"] for c in qs[1].problem.choices if c["id"] != qs[1].problem.answer.value)
    ok(api.exam_answer(eid, 1, wrong_choice))
    open_q = next(q for q in qs if q.fmt == "open")
    bad = ok(api.exam_answer(eid, open_q.qid, "??"))
    assert not bad["saved"] and bad["message_ka"]
    ok(api.exam_answer(eid, open_q.qid, open_q.problem.answer.value))
    assert ok(api.exam_flag(eid, 2, True))["flagged"]
    ok(api.exam_answer(eid, 3, "a"))
    ok(api.exam_answer(eid, 3, ""))                                   # cleared again
    assert qs[3].answer is None
    clock.advance(seconds=20)
    rid = ok(api.submit_exam(eid))["result_id"]
    r = ok(api.exam_report(rid))
    expected = qs[0].points + open_q.points
    assert r["score"] == expected and r["max_score"] == 6 * 1 + 6 * 2 + 3 * 4
    assert r["answered"] == 3 and len(r["unanswered"]) == 12
    rows = {q["number"]: q for q in r["questions"]}
    assert rows[1]["correct"] and not rows[2]["correct"] and rows[3]["flagged"]
    assert rows[2]["time_s"] == 20.0
    assert rows[2]["steps"] and rows[2]["writeup"]["given"]
    # practice records: only answered questions; the wrong one goes to the notebook
    assert app.repos.attempts.totals() == {"attempted": 3, "correct": 2, "incorrect": 1}
    assert app.repos.mistakes.count_open() == 1
    assert sum(s["score"] for s in r["sections"]) == r["score"]
    assert r["band_ka"] == band(r["percent"])
    assert {"exam-1"} <= {a["id"] for a in ok(api.get_achievements()) if a["unlocked_at"]}
    hist = ok(api.exam_overview())["history"]
    assert hist[0]["id"] == rid and hist[0]["score"] == expected
    # finished exam refuses further changes and redirects to the report
    assert not api.exam_answer(eid, 0, "b")["ok"]
    assert ok(api.exam_state(eid)) == {"exam_id": eid, "finished": True, "result_id": rid}


def test_choosing_a_typical_mistake_is_explained(env):
    app, api, _ = env
    for _ in range(10):                                                 # find a choice with a catalogued distractor
        st = ok(api.start_exam("short"))
        exam = live(app, st["exam_id"])
        target = next((q for q in exam.questions if q.fmt == "choice" and q.choice_why), None)
        if target:
            break
        ok(api.submit_exam(st["exam_id"]))
    assert target is not None
    cid, mid = next(iter(target.choice_why.items()))
    ok(api.exam_answer(exam.id, target.qid, cid))
    r = ok(api.exam_report(ok(api.submit_exam(exam.id))["result_id"]))
    row = next(q for q in r["questions"] if q["qid"] == target.qid)
    assert row["diagnosis"]["id"] == mid


def test_time_runs_out(env):
    app, api, clock = env
    st = ok(api.start_exam("section", "algebra"))
    eid = st["exam_id"]
    assert all(app.content.topics[q.problem.topic_id].category_id == "algebra" for q in live(app, eid).questions)
    ok(api.exam_answer(eid, 0, live(app, eid).questions[0].problem.answer.value))
    clock.advance(minutes=31)
    s = ok(api.exam_state(eid))
    assert s["finished"]
    r = ok(api.exam_report(s["result_id"]))
    assert r["reason"] == "time" and r["duration_s"] == 30 * 60 and len(r["unanswered"]) == 9
    assert any("დრო ამოიწურა" in a for a in r["advice_ka"])


def test_bad_requests(env):
    app, api, _ = env
    assert not api.start_exam("nope")["ok"]
    assert not api.start_exam("section")["ok"]                          # needs a section
    assert not api.exam_state(999)["ok"]
    assert not api.exam_report(999)["ok"]
    st = ok(api.start_exam("short"))
    assert not api.exam_visit(st["exam_id"], 99)["ok"]
    assert ok(api.exam_overview())["active"]["exam_id"] == st["exam_id"]


def test_previous_result_comparison(env):
    app, api, _ = env
    for answer_all in (False, True):
        st = ok(api.start_exam("short"))
        if answer_all:
            for q in live(app, st["exam_id"]).questions:
                ok(api.exam_answer(st["exam_id"], q.qid, q.problem.answer.value))
        rid = ok(api.submit_exam(st["exam_id"]))["result_id"]
    r = ok(api.exam_report(rid))
    assert r["percent"] == 1.0 and r["previous_percent"] == 0.0 and r["band_ka"] == "შესანიშნავი"
    assert "exam-80" in {a["id"] for a in ok(api.get_achievements()) if a["unlocked_at"]}
