"""Phase 22 (English e2): grammar topics for every program group, exercises and practice."""

import json
import re
import shutil
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.subjects import load_english

KA = re.compile(r"[ა-ჿ]")


@pytest.fixture(scope="module")
def en():
    lib = load_english(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_every_program_group_has_a_topic(en):
    assert list(en.grammar) == [g["id"] for g in en.program["grammar"]]
    for t in en.grammar.values():
        assert KA.search(t["title_ka"]) and t["rules_ka"] and t["mistakes"] and t["examples"]
        assert sum(1 for e in en.exercises.values() if e.topic == t["id"]) >= 8
    assert len(en.exercises) >= 180
    assert "აპისთვის" in en.grammar_note_ka                              # labelled as written for the app


def test_exercises_are_well_formed(en):
    for e in en.exercises.values():
        opts = [e.answer, *e.wrong]
        assert len(set(opts)) == len(opts) and 3 <= len(opts) <= 4
        assert KA.search(e.explain_ka)
        if "___" in e.q_en:                                              # the answer fills one gap
            assert e.q_en.count("___") == 1
    # the right option is not given away by being the longest one
    longest = sum(1 for e in en.exercises.values() if len(e.answer) > max(len(w) for w in e.wrong))
    assert longest < len(en.exercises) * 0.3


def test_tenses_cover_the_program(en):
    text = " ".join(en.grammar["tenses-active"]["rules_ka"])
    for name in ("Present Simple", "Present Continuous", "Past Simple", "Past Continuous", "Present Perfect",
                 "Present Perfect Continuous", "Past Perfect", "Past Perfect Continuous", "Future Simple",
                 "Future Continuous", "Future Perfect", "Future in the Past"):
        assert name in text, name
    passive = " ".join(en.grammar["tenses-passive"]["rules_ka"])
    assert all(x in passive for x in ("is/are being done", "has/have been done", "had been done", "will be done"))
    assert "Conditional II" in " ".join(en.grammar["sentences"]["rules_ka"])


def test_validator_rejects_broken_grammar(tmp_path):
    shutil.copytree(ROOT / "content" / "english", tmp_path / "english")
    f = tmp_path / "english" / "grammar.json"
    g = json.loads(f.read_text(encoding="utf-8"))
    g["topics"][0]["exercises"][0]["wrong"] = [g["topics"][0]["exercises"][0]["answer"], "x"]
    g["topics"][1]["exercises"] = g["topics"][1]["exercises"][:3]
    g["topics"][2]["mistakes"][0]["right_en"] = g["topics"][2]["mistakes"][0]["wrong_en"]
    g["topics"].pop()
    f.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    problems = load_english(tmp_path).problems
    assert any("match the program" in p for p in problems)
    assert any("exercise 1 is incomplete" in p for p in problems)
    assert any("at least 8" in p for p in problems)
    assert any("different wrong and right" in p for p in problems)


def test_schema_v7_and_upgrade(tmp_path):
    assert LATEST_VERSION >= 7 and "en_attempts" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:6]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 6")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and "exercise_id" in db.columns("en_attempts")
    db.close()


def test_topic_api(api):
    o = api.en_grammar_overview()["data"]
    assert len(o["topics"]) == 18 and o["stats"]["seen"] == 0
    t = api.en_grammar_topic("articles")["data"]
    assert t["prev"] == "nouns" and t["next"] == "adjectives" and "exercises" in t and t["program_items_ka"]
    assert isinstance(t["exercises"], int)                               # answers are not sent with the rules
    assert api.en_grammar_topic("nope")["error"]["code"] == "not_found"


def test_practice_session(api, app):
    assert api.en_practice_start({})["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    st = api.en_practice_start({"scope": "topic", "id": "articles", "count": 5})["data"]
    sid = st["session_id"]
    assert st["total"] == 5 and st["exercise"]["topic"] == "articles" and "answer" not in st["exercise"]
    bank = app.english.exercises
    right = wrong = 0
    while not st["finished"]:
        ex = bank[st["exercise"]["id"]]
        good = st["exercise"]["options"].index(ex.answer)
        pick = good if st["index"] % 2 == 0 else (good + 1) % len(st["exercise"]["options"])
        res = api.en_practice_answer(sid, pick)["data"]
        again = api.en_practice_answer(sid, good)["data"]                 # the first answer counts
        assert again["correct"] == res["correct"] and res["correct_index"] == good and res["explain_ka"]
        right += res["correct"]
        wrong += not res["correct"]
        assert res["xp"] > 0 if res["correct"] else res["xp"] == 0
        st = api.en_practice_next(sid)["data"]
    s = st["summary"]
    assert (s["correct"], s["answered"]) == (3, 5) and s["review_topics"][0]["id"] == "articles"
    stats = api.en_grammar_overview()["data"]["stats"]
    assert stats["seen"] == 5 and stats["known"] == 3 and stats["mistakes"] == 2
    assert stats["topics"]["articles"]["seen"] == 5
    m = api.en_practice_start({"scope": "mistakes", "count": 10})["data"]
    assert m["total"] == 2 and bank[m["exercise"]["id"]].topic == "articles"
    n = api.en_practice_start({"scope": "new", "id": "articles", "count": 30})["data"]
    assert n["total"] == stats["topics"]["articles"]["total"] - 5
    assert api.en_overview()["data"]["grammar"]["mistakes"] == 2
    assert len(app.backups.export_data()["tables"]["en_attempts"]) == 5
    assert app.db.scalar("SELECT COUNT(*) FROM ka_attempts") == 0          # kept apart from Georgian


def test_bad_input(api):
    api.create_profile("ნიკუშა", 10)
    assert api.en_practice_start({"scope": "weird"})["error"]["code"] == "practice"
    assert api.en_practice_start({"scope": "topic"})["error"]["code"] == "not_found"
    assert api.en_practice_start({"scope": "topic", "id": "nope"})["error"]["code"] == "not_found"
    assert api.en_practice_start({"scope": "mistakes"})["error"]["code"] == "practice"   # none yet
    st = api.en_practice_start({"count": 999})["data"]
    assert st["total"] == 30
    assert api.en_practice_answer(st["session_id"], 9)["error"]["code"] == "practice"
    assert api.en_practice_next(st["session_id"])["error"]["code"] == "practice"         # unanswered
    assert api.en_practice_stop(st["session_id"])["data"]["finished"]
    assert api.en_practice_state(12345)["error"]["code"] == "not_found"
