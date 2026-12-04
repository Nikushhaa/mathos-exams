"""Phase 20 (Georgian g8): the exam simulation, the editing task's exam scheme and the progress page."""

import json
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.subjects import load_georgian
from mathos.subjects.georgian_editing import check

ESSAY = ("ტექსტში ავტორი ამ საკითხს ნათლად წარმოაჩენს და გმირის საქციელით გვიჩვენებს მის მნიშვნელობას. " * 14 + "\n"
         + "დღეს ეს საკითხი აქტუალურია, რადგან თანამედროვე საზოგადოებაშიც ხშირად ვხვდებით მსგავს არჩევანს. " * 3 + "\n"
         + "დასკვნის სახით, ეს დებულება დღესაც მართებულია.")


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


# ----------------------------------------------------------------- editing: the exam's 8 + 2 + 6 scheme

def test_editing_exam_points(ka):
    t = ka.editing.texts["ekskursia"]
    full = check(t, t.right_ka)["exam"]
    assert full["points"] == 16 and [g["max"] for g in full["groups"]] == [8, 2, 6]
    none = check(t, t.wrong_ka)["exam"]
    kinds = t.kind_counts()
    assert none["groups"][0]["missed"] == kinds["morph"] + kinds["syntax"]
    assert none["groups"][1]["missed"] == kinds["style"] and none["groups"][2]["missed"] == kinds["punct"]
    assert none["points"] == max(0, 8 - kinds["morph"] - kinds["syntax"]) + max(0, 2 - kinds["style"]) + max(0, 6 - kinds["punct"])
    extra = check(t, t.right_ka.replace("ამიტომ", "ამიტომაც").replace("ტაძარი ძალიან", "ტაძარი, ძალიან"))["exam"]
    assert extra["groups"][0]["new"] == 1 and extra["groups"][2]["new"] == 1 and extra["points"] == 14
    assert check(t, "ერთი წინადადება.")["exam"]["points"] == 0           # not a full rewrite: not graded


# ----------------------------------------------------------------- database

def test_schema_v6_and_upgrade_from_v5(tmp_path):
    assert LATEST_VERSION >= 6 and "ka_exams" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:5]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 5")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and "state_json" in db.columns("ka_exams")
    db.close()


# ----------------------------------------------------------------- the session

def _state(app, x, *, edit=True, read=True, essay=True, set_index=0):
    t = app.georgian.editing.texts[x["editing"]["id"]]
    sid = x["texts"][set_index]["id"]
    s = app.georgian.reading.sets[sid]
    return {"edit_text": t.right_ka if edit else "", "reading_set": sid if read or essay else None,
            "reading_answers": [q.answer_ka for q in s.questions] if read else [None] * len(s.questions),
            "essay_text": ESSAY if essay else "", "essay_ms": 3_600_000}


def test_full_exam(api, app):
    assert api.ka_exam_start()["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    o = api.ka_exam_overview()["data"]
    assert o["available"] and o["minutes"] == 180 and o["open"] is None
    x = api.ka_exam_start()["data"]
    assert 179 * 60_000 < x["remaining_ms"] <= 180 * 60_000 and not x["finished"]
    assert len(x["texts"]) == 2 and x["texts"][0]["id"] != x["texts"][1]["id"]
    assert all(len(t["questions"]) == 10 and t["statement_ka"] for t in x["texts"])
    assert all("answer_ka" not in q for t in x["texts"] for q in t["questions"])
    assert x["editing"]["text_ka"] == app.georgian.editing.texts[x["editing"]["id"]].wrong_ka
    assert api.ka_exam_start()["data"]["id"] == x["id"]                         # one open exam at a time
    assert api.ka_exam_overview()["data"]["open"]["id"] == x["id"]

    st = _state(app, x)
    assert api.ka_exam_save(x["id"], {**st, "reading_set": "not-offered"})["data"]
    assert api.ka_exam_get(x["id"])["data"]["state"]["reading_set"] is None        # only an offered text
    api.ka_exam_save(x["id"], st)
    assert api.ka_exam_get(x["id"])["data"]["state"]["edit_text"] == st["edit_text"]   # drafts survive a reload

    done = api.ka_exam_finish(x["id"])["data"]
    r = done["result"]
    assert done["finished"] and r["editing"] == 16 and r["reading"] == 10 and r["auto"] == 26
    assert r["essay"] is None and r["total"] is None and r["essay_id"]
    assert api.ka_exam_save(x["id"], st)["error"]["code"] == "exam"
    essay = api.ka_essay_get(r["essay_id"])["data"]
    assert essay["submitted"] and essay["prompt"]["reading_set"] == x["texts"][0]["id"] and essay["time_ms"] == 3_600_000
    crit = app.georgian.essay.criteria["criteria"]
    api.ka_essay_self_assess(r["essay_id"], {c["id"]: c["max"] - 1 for c in crit})
    again = api.ka_exam_get(x["id"])["data"]["result"]
    assert again["essay"] == 24 and again["essay_source"] == "self" and again["total"] == 50
    # the parts are also in the ordinary practice history
    assert api.ka_editing_list()["data"]["done"] == 1 and api.ka_reading_list()["data"]["done"] == 1
    hist = api.ka_exam_overview()["data"]["history"]
    assert hist[0]["total"] == 50 and hist[0]["finished"]
    p = api.ka_progress()["data"]
    assert len(p["exams"]) == 1 and p["exams"][0]["total"] == 50 and p["essays"]["assessed"] == 1
    assert sum(s["total"] for s in p["lang_sections"]) == 156
    assert len(app.backups.export_data()["tables"]["ka_exams"]) == 1
    # the next exam prefers material not used yet
    y = api.ka_exam_start()["data"]
    assert y["id"] != x["id"] and y["editing"]["id"] != x["editing"]["id"]
    assert x["texts"][0]["id"] not in {t["id"] for t in y["texts"]}


def test_empty_parts_score_zero(api, app):
    api.create_profile("ნიკუშა", 10)
    x = api.ka_exam_start()["data"]
    r = api.ka_exam_finish(x["id"], _state(app, x, edit=False, read=False, essay=False))["data"]["result"]
    assert r["editing"] == 0 and r["reading"] == 0 and r["essay_id"] is None and "თხზულება არ დაწერილა" in r["essay_missing_ka"]
    assert r["editing_detail"] is None and r["reading_detail"] is None


def test_time_running_out_while_closed(api, app):
    api.create_profile("ნიკუშა", 10)
    x = api.ka_exam_start()["data"]
    api.ka_exam_save(x["id"], _state(app, x, essay=False))
    with app.db.transaction() as tx:
        tx.execute("UPDATE ka_exams SET deadline_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (x["id"],))
    assert api.ka_exam_overview()["data"]["open"] is None
    y = api.ka_exam_start()["data"]                                             # the old one is graded and closed
    assert y["id"] != x["id"]
    old = api.ka_exam_get(x["id"])["data"]
    assert old["finished"] and old["result"]["over_time"] and old["result"]["editing"] == 16


def test_abandon_and_bad_input(api, app):
    api.create_profile("ნიკუშა", 10)
    assert api.ka_exam_get(999)["error"]["code"] == "not_found"
    x = api.ka_exam_start()["data"]
    assert api.ka_exam_save(x["id"], "text")["error"]["code"] == "exam"
    big = {"edit_text": "ა" * 50_000, "reading_answers": "x", "essay_ms": "soon"}
    api.ka_exam_save(x["id"], big)
    st = api.ka_exam_get(x["id"])["data"]["state"]
    assert len(st["edit_text"]) == 30_000 and st["reading_answers"] == [] and st["essay_ms"] == 0
    assert api.ka_exam_abandon(x["id"])["data"]["deleted"] == x["id"]
    assert api.ka_exam_get(x["id"])["error"]["code"] == "not_found"
    y = api.ka_exam_start()["data"]
    api.ka_exam_finish(y["id"])
    assert api.ka_exam_abandon(y["id"])["error"]["code"] == "exam"


def test_exam_sets_have_ten_questions_and_a_prompt(ka, app):
    sets = app.ka_exam._exam_sets()
    assert len(sets) >= 2
    for sid in sets:
        assert len(ka.reading.sets[sid].questions) == 10 and f"p-{sid}" in ka.essay.prompts
    assert json.loads(json.dumps(app.ka_exam.overview()))                       # serialisable
