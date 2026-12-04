"""Phase 15 (Georgian g3): literature questions and practice."""

import json
import shutil
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.subjects import load_georgian
from mathos.subjects.georgian_quiz import load_questions

KA = ROOT / "content" / "georgian"


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


# ----------------------------------------------------------------- the question bank

def test_every_work_has_questions(ka):
    bank = ka.quiz
    for wid in ka.works:
        hand = [q for q in bank.for_work(wid) if q.family == "hand"]
        assert len(hand) >= 2, wid
        assert f"author:{wid}" in bank.questions
    counts = bank.counts()
    assert counts["hand"] >= 200 and counts["quote"] >= 100 and counts["term"] >= 40
    assert len(bank.questions) >= 550


def test_every_question_is_well_formed(ka):
    for q in ka.quiz.questions.values():
        options = [q.answer_ka, *q.wrong_ka]
        n = len(options)
        assert (2 <= n <= 4 if q.family == "lang" else n == 4) and len(set(options)) == n, q.id
        assert q.q_ka.strip() and q.explain_ka.strip(), q.id


def test_generated_answers_come_from_the_program(ka):
    bank = ka.quiz.questions
    for wid, w in ka.works.items():
        author = ka.authors[w["author_id"]]["name_ka"]
        assert bank[f"author:{wid}"].answer_ka == author
        assert author not in bank[f"author:{wid}"].wrong_ka
    assert bank["kind:merani"].answer_ka == "ლექსი"
    assert bank["kind:jaqos-khiznebi"].answer_ka == "რომანი" and "მოთხრობა" not in bank["kind:jaqos-khiznebi"].wrong_ka
    assert bank["period:ilia-chavchavadze"].answer_ka == "რეალიზმი"
    q = bank["quote:stumar-maspindzeli:1"]
    assert q.answer_ka.startswith("„სტუმარ-მასპინძელი“") and "ძაღლ იყოს" in q.quote_ka
    # a character question never offers another work in which the same name occurs
    assert "char:aluda-qetelauri:ლელა" not in bank and "char:bakhtrioni:ლელა" not in bank
    for qid, q in bank.items():
        if qid.startswith("term:"):
            assert q.answer_ka not in q.quote_ka                     # the definition doesn't give the term away
    assert "ირონია" not in bank["term:სარკაზმი"].wrong_ka           # near-synonyms are never wrong options


def test_hand_questions_match_the_cards(ka):
    bank = ka.quiz.questions
    assert bank["hand:shushanikis-tsameba.2"].answer_ka == "ჯოჯიკის ცოლს"
    assert "ვარსქენს" in bank["hand:shushanikis-tsameba.2"].wrong_ka
    assert bank["hand:otaraant-qvrivi.4"].answer_ka == "მოხუცი მეწისქვილე სოსია"


def test_validator_rejects_broken_questions(tmp_path, ka):
    folder = tmp_path / "georgian"
    shutil.copytree(KA, folder)
    path = folder / "questions" / "merani.json"
    items = json.loads(path.read_text(encoding="utf-8"))
    items[0]["wrong_ka"] = [items[0]["answer_ka"], "ა", "ბ"]                   # the answer among the wrong ones
    items[1]["evidence_ka"] = "მერანი ცაში დაფრინავს და მღერის"                 # not in the text
    items[2]["topic"] = "gossip"
    path.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    (folder / "questions" / "igi.json").unlink()
    problems = load_questions(folder, ka.program, ka.cards).problems
    assert any("'hand:merani.1' needs one answer and three different wrong answers" in p for p in problems)
    assert any("'merani.2' evidence not found" in p for p in problems)
    assert any("'merani.3' has an unknown topic" in p for p in problems)
    assert any("igi.json: questions are missing" in p for p in problems)


# ----------------------------------------------------------------- database

def test_schema_v2_and_upgrade_from_v1(tmp_path):
    assert LATEST_VERSION >= 2 and "ka_attempts" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(MIGRATIONS[0][1])
    conn.execute("PRAGMA user_version = 1")
    conn.execute("INSERT INTO profile (id, name, created_at) VALUES (1, 'ნიკა', '2026-01-01')")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION
    assert db.scalar("SELECT name FROM profile") == "ნიკა"
    assert "question_id" in db.columns("ka_attempts")
    db.close()


# ----------------------------------------------------------------- practice

def _play(api, cfg, pick):
    st = api.ka_practice_start(cfg)["data"]
    sid = st["session_id"]
    results = []
    while not st["finished"]:
        q = st["question"]
        res = api.ka_practice_answer(sid, pick(q))["data"]
        results.append((q, res))
        st = api.ka_practice_next(sid)["data"]
    return st["summary"], results


def _right(app):
    def pick(q):
        return q["options"].index(app.georgian.quiz.questions[q["id"]].answer_ka)
    return pick


def test_practice_session_records_answers_and_xp(api, app):
    api.create_profile("ნიკუშა", 10)
    summary, results = _play(api, {"scope": "work", "id": "merani", "count": 5}, _right(app))
    assert summary["answered"] == summary["correct"] == 5
    assert all(r["correct"] and r["xp"] >= 10 for _, r in results)
    assert summary["xp"] == sum(r["xp"] for _, r in results)
    assert api.get_profile()["data"]["level"]["xp"] == summary["xp"]
    assert all(q["work_id"] == "merani" for q, _ in results)
    assert int(app.db.scalar("SELECT COUNT(*) FROM ka_attempts")) == 5
    assert int(app.db.scalar("SELECT COUNT(*) FROM attempts")) == 0          # mathematics untouched
    stats = api.ka_stats()["data"]
    assert stats["works"]["merani"]["known"] == 5 and stats["today"]["answered"] == 5
    assert api.get_profile()["data"]["studied_today"] is True


def test_only_the_first_answer_counts(api, app):
    api.create_profile("ნიკუშა", 10)
    st = api.ka_practice_start({"scope": "all", "count": 3})["data"]
    sid, q = st["session_id"], st["question"]
    right = q["options"].index(app.georgian.quiz.questions[q["id"]].answer_ka)
    wrong = (right + 1) % 4
    first = api.ka_practice_answer(sid, wrong)["data"]
    again = api.ka_practice_answer(sid, right)["data"]
    assert first["correct"] is False and again == first and again["correct_index"] == right
    assert int(app.db.scalar("SELECT COUNT(*) FROM ka_attempts")) == 1
    assert api.ka_practice_state(sid)["data"]["answered"]["chosen"] == wrong     # survives a page reload


def test_mistakes_and_new_scopes(api, app):
    api.create_profile("ნიკუშა", 10)
    assert api.ka_practice_start({"scope": "mistakes"})["error"]["code"] == "practice"
    quiz = app.georgian.quiz.questions

    def wrong(q):
        return (q["options"].index(quiz[q["id"]].answer_ka) + 1) % 4
    _, results = _play(api, {"scope": "work", "id": "suliko", "count": 30}, wrong)
    asked = {q["id"] for q, _ in results}
    assert asked == {q.id for q in app.georgian.quiz.for_work("suliko")}      # the whole work, no repeats
    assert api.ka_stats()["data"]["mistakes"] == len(asked)
    st = api.ka_practice_start({"scope": "mistakes", "count": 30})["data"]
    assert st["total"] == len(asked)
    api.ka_practice_stop(st["session_id"])
    _play(api, {"scope": "mistakes", "count": 30}, _right(app))                # fixing them all
    assert api.ka_stats()["data"]["mistakes"] == 0
    st = api.ka_practice_start({"scope": "new", "count": 30})["data"]
    first_ids = {st["question"]["id"]}
    assert not first_ids & asked


def test_practice_rejects_bad_input(api, app):
    api.create_profile("ნიკუშა", 10)
    assert api.ka_practice_start({"scope": "work", "id": "nope"})["error"]["code"] == "not_found"
    assert api.ka_practice_start({"scope": "galaxy"})["error"]["code"] == "practice"
    assert api.ka_practice_start("all")["error"]["code"] == "bad_request"
    st = api.ka_practice_start({"scope": "author", "id": "vazha-pshavela", "count": 999})["data"]
    assert st["total"] == 30
    sid = st["session_id"]
    assert api.ka_practice_next(sid)["error"]["code"] == "practice"              # answer first
    assert api.ka_practice_answer(sid, 7)["error"]["code"] == "practice"
    assert api.ka_practice_answer(sid, "x")["error"]["code"] == "practice"
    assert api.ka_practice_state(123456)["error"]["code"] == "not_found"
    done = api.ka_practice_stop(sid)["data"]
    assert done["finished"] and done["summary"]["answered"] == 0
    assert api.ka_practice_answer(sid, 0)["error"]["code"] == "practice"


def test_practice_needs_a_profile(api):
    assert api.ka_practice_start({"scope": "all"})["ok"] is False


def test_georgian_answers_are_exported_and_imported(api, app):
    api.create_profile("ნიკუშა", 10)
    _play(api, {"scope": "work", "id": "merani", "count": 3}, _right(app))
    data = app.backups.export_data()
    assert len(data["tables"]["ka_attempts"]) == 3
    text = json.dumps(data, ensure_ascii=False)
    app.backups.reset()
    assert int(app.db.scalar("SELECT COUNT(*) FROM ka_attempts")) == 0
    app.backups.import_text(text)
    assert int(app.db.scalar("SELECT COUNT(*) FROM ka_attempts")) == 3
    # an export from 1.2 (schema 1, no Georgian answers) still imports
    old = {**data, "schema_version": 1, "tables": {k: v for k, v in data["tables"].items() if k != "ka_attempts"}}
    app.backups.import_text(json.dumps(old, ensure_ascii=False))
    assert int(app.db.scalar("SELECT COUNT(*) FROM ka_attempts")) == 0
