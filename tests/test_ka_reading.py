"""Phase 18 (Georgian g6): reading comprehension — passages from bundled texts, questions, scoring, XP."""

import json
import shutil
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.subjects import load_georgian
from mathos.subjects.georgian_cards import normalize_quote
from mathos.subjects.georgian_reading import load_reading

KA = ROOT / "content" / "georgian"


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


# ----------------------------------------------------------------- content

def test_sets_come_from_bundled_texts(ka):
    sets = ka.reading.sets
    assert len(sets) >= 7 and sum(len(s.questions) for s in sets.values()) >= 65
    assert "vepkhistkaosani-nadiroba" in sets                         # the exam's program text in 2026
    for s in sets.values():
        assert normalize_quote(s.passage_ka) in ka.cards.texts[s.work_id]["norm"], s.id
        for q in s.questions:
            assert len({q.answer_ka, *q.wrong_ka}) == 4
            assert q.evidence_ka and normalize_quote(q.evidence_ka) in normalize_quote(s.passage_ka), (s.id, q.n)


def test_the_answer_is_not_given_away_by_its_length(ka):
    longest = total = 0
    for s in ka.reading.sets.values():
        for q in s.questions:
            total += 1
            m = max(len(w) for w in q.wrong_ka)
            longest += len(q.answer_ka) > m
            assert len(q.answer_ka) <= 1.25 * m or len(q.answer_ka) <= 10, (s.id, q.n)
    assert longest / total < 0.4                                       # near chance (25 %), not a giveaway


def test_validator_rejects_broken_sets(tmp_path, ka):
    folder = tmp_path / "georgian"
    shutil.copytree(KA, folder)
    path = folder / "reading" / "merani.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["passage_ka"] = data["passage_ka"].replace("მერანი", "ბედაური", 1)      # not the poet's words any more
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    p2 = folder / "reading" / "otaraant-qvrivi-madli.json"
    d2 = json.loads(p2.read_text(encoding="utf-8"))
    d2["questions"][0]["evidence_ka"] = "ქვრივი ყველას ტკბილად ელაპარაკებოდა"
    d2["questions"][1]["wrong_ka"] = [d2["questions"][1]["answer_ka"], "ა", "ბ"]
    p2.write_text(json.dumps(d2, ensure_ascii=False), encoding="utf-8")
    p3 = folder / "reading" / "aluda-qetelauri-brdzola.json"
    d3 = json.loads(p3.read_text(encoding="utf-8"))
    d3["work_id"] = "gamzrdeli"                                                   # a work without a bundled text
    p3.write_text(json.dumps(d3, ensure_ascii=False), encoding="utf-8")
    problems = load_reading(folder, ka.works, ka.cards.texts).problems
    assert any("merani.json: the passage does not occur word for word" in p for p in problems)
    assert any("question 1 evidence not found" in p for p in problems)
    assert any("question 2 needs one answer and three different wrong answers" in p for p in problems)
    assert any("aluda-qetelauri-brdzola.json: work 'gamzrdeli' has no bundled text" in p for p in problems)


def test_schema_v4_and_upgrade_from_v3(tmp_path):
    assert LATEST_VERSION >= 4 and "ka_reading" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:3]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 3")
    conn.execute("INSERT INTO profile (id, name, created_at) VALUES (1, 'ნიკა', '2026-01-01')")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and db.scalar("SELECT name FROM profile") == "ნიკა"
    assert "answers_json" in db.columns("ka_reading")
    db.close()


# ----------------------------------------------------------------- API / service

def _answers(app, set_id, wrong=()):
    s = app.georgian.reading.sets[set_id]
    return [q.wrong_ka[0] if q.n in wrong else q.answer_ka for q in s.questions]


def test_set_hides_answers_and_shuffles_per_attempt(api, app):
    api.create_profile("ნიკუშა", 10)
    first = api.ka_reading_set("merani")["data"]
    s = app.georgian.reading.sets["merani"]
    assert first["passage_ka"] == s.passage_ka and len(first["questions"]) == len(s.questions)
    assert all("answer_ka" not in q and "explain_ka" not in q for q in first["questions"])
    assert all(sorted(q["options"]) == sorted([s.questions[i].answer_ka, *s.questions[i].wrong_ka])
               for i, q in enumerate(first["questions"]))
    assert api.ka_reading_set("merani")["data"]["questions"] == first["questions"]       # stable until submitted
    api.ka_reading_submit("merani", _answers(app, "merani"))
    again = api.ka_reading_set("merani")["data"]["questions"]
    assert [q["options"] for q in again] != [q["options"] for q in first["questions"]]   # a new order next time


def test_submitting_scores_records_and_gives_xp_for_improvement(api, app):
    assert api.ka_reading_submit("merani", _answers(app, "merani"))["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    total = len(app.georgian.reading.sets["merani"].questions)
    part = _answers(app, "merani", wrong={1, 2})
    part[3] = None                                                                     # left unanswered
    r1 = api.ka_reading_submit("merani", part, 60000)["data"]
    assert r1["score"] == total - 3 and r1["xp"] == 3 * (total - 3) and r1["best_before"] is None
    assert r1["results"][0]["correct"] is False and r1["results"][3]["chosen_ka"] is None
    assert "უპასუხოდ" in r1["message_ka"] and r1["results"][0]["evidence_ka"]
    r2 = api.ka_reading_submit("merani", _answers(app, "merani"))["data"]
    assert r2["score"] == total and r2["xp"] == 9 and r2["best_before"] == total - 3        # only the improvement
    assert api.ka_reading_submit("merani", _answers(app, "merani"))["data"]["xp"] == 0
    lst = api.ka_reading_list()["data"]
    row = next(x for x in lst["sets"] if x["id"] == "merani")
    assert row["best"] == total and row["attempts"] == 3 and lst["done"] == 1
    assert api.ka_stats()["data"]["reading"] == {"sets": len(app.georgian.reading.sets), "tried": 1, "done": 1}
    assert len(app.backups.export_data()["tables"]["ka_reading"]) == 3
    assert api.get_profile()["data"]["studied_today"] is True


def test_reading_rejects_bad_input(api, app):
    api.create_profile("ნიკუშა", 10)
    assert api.ka_reading_set("nope")["error"]["code"] == "not_found"
    assert api.ka_reading_submit("nope", [])["error"]["code"] == "not_found"
    assert api.ka_reading_submit("merani", ["x"])["error"]["code"] == "reading"           # wrong length
    assert api.ka_reading_submit("merani", "abc")["error"]["code"] == "reading"
    n = len(app.georgian.reading.sets["merani"].questions)
    assert api.ka_reading_submit("merani", [None] * n)["error"]["code"] == "reading"       # nothing answered
    odd = api.ka_reading_submit("merani", ["not an option"] + [None] * (n - 1), "x")["data"]
    assert odd["score"] == 0 and odd["results"][0]["chosen_ka"] is None


def test_search_finds_reading_sets(api, app):
    api.select_subject("georgian")
    hits = api.search("პილპილ-მოყრილი მადლი")["data"]
    assert any(h["route"] == "/ka/reading/otaraant-qvrivi-madli" for h in hits)
