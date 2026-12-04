"""Phase 8: mistake notebook — storing, explaining, retrying, resolving."""

import json
from datetime import datetime, timezone

import pytest
import sympy as sp

from conftest import ROOT
from mathos.api import Api
from mathos.app import Application
from mathos.core.clock import FixedClock
from mathos.core.paths import AppPaths


@pytest.fixture()
def env(tmp_home):
    app = Application.build(AppPaths(resources=ROOT, user_data=tmp_home), FixedClock(datetime(2026, 10, 5, 10, tzinfo=timezone.utc)))
    api = Api(app)
    api.create_profile("ლუკა", 10)
    yield app, api
    app.close()


def ok(r):
    assert r["ok"], r
    return r["data"]


def current(app, sid):
    s = app.exercises._live[sid]
    return s.slots[s.current]


def make_mistakes(app, api, n=3, topic="linear-equations"):
    sid = ok(api.start_practice({"scope": "topic", "topic_id": topic, "difficulty": 2, "count": n}))["session_id"]
    wrongs = []
    for i in range(n):
        p = current(app, sid).problem
        wrong = str(sp.sympify(p.answer.value) + 1000)
        ok(api.practice_submit(sid, wrong))
        wrongs.append((p, wrong))
        ok(api.practice_next(sid))
    return wrongs


def test_wrong_answers_land_in_notebook(env):
    app, api = env
    wrongs = make_mistakes(app, api, 3)
    data = ok(api.list_mistakes("open"))
    assert data["counts"] == {"open": 3, "resolved": 0, "all": 3}
    item = data["items"][0]
    assert item["topic_id"] == "linear-equations" and item["can_retry"] and item["difficulty"] == 2
    assert item["prompt_ka"] and item["user_answer"] and item["correct_answer_latex"]
    assert item["why_ka"]
    assert data["topics"][0] == {"id": "linear-equations", "name_ka": "წრფივი განტოლებები", "open": 3}
    assert data["categories"][0]["id"] == "algebra"
    assert {i["user_answer"] for i in data["items"]} == {w for _, w in wrongs}


def test_detail_recreates_problem_and_explanation(env):
    app, api = env
    make_mistakes(app, api, 1)
    mid = ok(api.list_mistakes())["items"][0]["id"]
    d = ok(api.get_mistake(mid))
    assert d["steps"] and d["writeup"]["given"] and d["answer_latex"]
    assert d["formula_cards"]
    # a sign error is diagnosed when the notebook shows it
    sid = ok(api.start_practice({"scope": "topic", "topic_id": "linear-equations", "difficulty": 2, "count": 3}))["session_id"]
    for _ in range(3):
        p = current(app, sid).problem
        if sp.sympify(p.answer.value) != 0:
            break
        ok(api.practice_reveal(sid)); ok(api.practice_next(sid))
    ok(api.practice_submit(sid, str(-sp.sympify(p.answer.value))))
    newest = ok(api.list_mistakes())["items"][0]
    assert newest["why_id"] == "sign" and "ნიშანი" in newest["why_ka"]
    assert ok(api.get_mistake(newest["id"]))["diagnosis"]["id"] == "sign"


def test_retry_exact_problem_resolves_without_duplicates(env):
    app, api = env
    wrongs = make_mistakes(app, api, 2)
    items = ok(api.list_mistakes())["items"]
    target = items[0]
    st = ok(api.start_practice({"scope": "mistakes", "mistake_ids": [target["id"]], "variant": "exact"}))
    sid = st["session_id"]
    assert st["count"] == 1
    slot = current(app, sid)
    # find the original by generator and seed: two random equations can share the answer (8x - 6 = 4x - 18 and
    # 3x - 5 = 5x + 1 both give -3), so the wrong answer alone does not identify it
    row = app.repos.mistakes.get(target["id"])
    original = next(p for p, _ in wrongs if (p.generator_id, p.seed) == (row["generator_id"], row["seed"]))
    assert slot.problem.prompt_ka == original.prompt_ka and slot.problem.prompt_latex == original.prompt_latex
    # wrong again → still open, retried once, no new notebook row
    res = ok(api.practice_submit(sid, "999999"))
    assert not res["correct"] and not res["mistake_resolved"]
    assert ok(api.list_mistakes("all"))["counts"]["all"] == 2
    assert app.repos.mistakes.get(target["id"])["times_retried"] == 1
    # second session, correct → resolved
    sid2 = ok(api.start_practice({"scope": "mistakes", "mistake_ids": [target["id"]]}))["session_id"]
    res = ok(api.practice_submit(sid2, current(app, sid2).problem.answer.value))
    assert res["correct"] and res["mistake_resolved"]
    counts = ok(api.list_mistakes())["counts"]
    assert counts == {"open": 1, "resolved": 1, "all": 2}
    assert app.repos.attempts.totals()["attempted"] == 4          # retries count as practice


def test_reveal_during_retry_does_not_resolve(env):
    app, api = env
    make_mistakes(app, api, 1)
    mid = ok(api.list_mistakes())["items"][0]["id"]
    sid = ok(api.start_practice({"scope": "mistakes", "mistake_ids": [mid]}))["session_id"]
    ok(api.practice_reveal(sid))
    assert not app.repos.mistakes.get(mid)["resolved"]


def test_similar_variant_uses_same_type_new_numbers(env):
    app, api = env
    make_mistakes(app, api, 3)
    sid = ok(api.start_practice({"scope": "mistakes", "variant": "similar"}))["session_id"]
    session = app.exercises._live[sid]
    rows = {r["id"]: r for r in app.repos.mistakes.list("all")}
    assert len(session.slots) == 3
    for s in session.slots:
        assert s.generator_id == rows[s.mistake_id]["generator_id"]
        assert s.difficulty == 2
    assert any(s.seed != rows[s.mistake_id]["seed"] for s in session.slots)


def test_all_open_mistakes_by_default_and_nothing_to_retry(env):
    app, api = env
    r = api.start_practice({"scope": "mistakes"})
    assert not r["ok"] and "შეცდომები არ არის" in r["error"]["message_ka"]
    make_mistakes(app, api, 2)
    for i in ok(api.list_mistakes())["items"]:
        ok(api.resolve_mistake(i["id"], True))
    assert not api.start_practice({"scope": "mistakes"})["ok"]


def test_resolve_note_delete(env):
    app, api = env
    make_mistakes(app, api, 2)
    a, b = ok(api.list_mistakes())["items"]
    assert ok(api.resolve_mistake(a["id"], True))["resolved"]
    assert ok(api.list_mistakes("resolved"))["items"][0]["id"] == a["id"]
    assert not ok(api.resolve_mistake(a["id"], False))["resolved"]
    assert ok(api.note_mistake(b["id"], "  ნიშანი გადატანისას!  "))["note"] == "ნიშანი გადატანისას!"
    assert not api.note_mistake(b["id"], "x" * 1001)["ok"]
    assert ok(api.delete_mistake(b["id"]))
    assert ok(api.list_mistakes("all"))["counts"]["all"] == 1
    assert not api.get_mistake(b["id"])["ok"]
    assert not api.get_mistake("abc")["ok"]


def test_filters_by_category(env):
    app, api = env
    make_mistakes(app, api, 1, "linear-equations")
    make_mistakes(app, api, 1, "fractions")
    assert len(ok(api.list_mistakes("open", "algebra"))["items"]) == 1
    assert len(ok(api.list_mistakes("open", "numbers"))["items"]) == 1
    assert len(ok(api.list_mistakes("open", None, "fractions"))["items"]) == 1


def test_changed_generator_falls_back_to_snapshot(env):
    app, api = env
    make_mistakes(app, api, 1)
    row = app.repos.mistakes.list("all")[0]
    snap = json.loads(row["problem_snapshot"])
    snap["prompt_latex"] = "x = 0"          # pretend the generator changed since the mistake was saved
    with app.db.transaction() as tx:
        tx.execute("UPDATE mistakes SET problem_snapshot = ? WHERE id = ?", (json.dumps(snap), row["id"]))
    d = ok(api.get_mistake(row["id"]))
    assert d["steps"] == snap["steps"] and d["writeup"] is None
