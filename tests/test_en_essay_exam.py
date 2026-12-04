"""Phase 26 (English e7 + e8): the essay (analysis, self-assessment, AI review) and the exam simulation."""

import json
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.services.ai_review import parse_reply_en
from mathos.subjects import load_english
from mathos.subjects.english_essay import analyze, caps_for, count_words, score_self

GOOD = ("In my opinion, schools are right to ban mobile phones during lessons. First of all, students cannot concentrate "
        "when a phone is on the desk, because messages and games are always more interesting than grammar. Secondly, "
        "some students use phones to cheat in tests, which is unfair to everyone else.\n\n"
        "However, phones can also be useful. For example, a teacher can ask the class to check a new word in an online "
        "dictionary or to take a photo of the board. Some parents also want to call their children after school.\n\n"
        "In conclusion, I believe that phones should stay in bags during lessons, but students should be allowed to use "
        "them in the breaks. That is a fair rule for both students and teachers, and it helps everybody to learn better.")


@pytest.fixture(scope="module")
def en():
    lib = load_english(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


# ----------------------------------------------------------------- analysis

def test_word_count_follows_the_exam_rules():
    assert count_words("I don't think it's a well-known problem, is it?") == 9      # contraction / hyphen = one word
    assert count_words("the a an of in") == 5                                        # articles and prepositions count
    assert 120 <= count_words(GOOD) <= 170


def test_caps():
    assert caps_for(0, 0)[0] == 0 and caps_for(40, 1)[0] == 0
    assert caps_for(60, 5)[0] == 2 and caps_for(61, 5)[0] == 4 and caps_for(109, 8)[0] == 4 and caps_for(110, 8)[0] == 8


def test_analyze_good_essay():
    a = analyze(GOOD)
    assert a["enough_words"] and not a["over_limit"] and a["cap"] == 8 and a["opinion"]
    assert {"first of all", "however", "for example", "in conclusion"} <= set(a["linkers"])
    assert a["slips"] == [] and a["names"] == [] and a["paragraphs"] == 3
    assert all(n["level"] == "good" for n in a["notes"])


def test_analyze_finds_slips_and_names():
    t = ("i think alot of peoples dont agree becouse he don't want it. Does it have any sense? She have no time. "
         "my friend Levan says we should to stay at home.")
    a = analyze(t)
    found = {s["found"].lower() for s in a["slips"]}
    assert {"i", "alot", "peoples", "dont", "becouse", "he don't", "she have", "should to"} <= found
    assert "it have" not in found                                                     # "Does it have" is correct
    assert any("დიდი ასო" == s["fix"] for s in a["slips"])                           # "my friend …" starts small
    assert a["names"] == ["Levan"] and a["cap"] == 2                                  # ≤ 60 words


def test_long_essay_note():
    a = analyze(GOOD + " " + GOOD)
    assert a["over_limit"] and any("170-ის შემდეგ" in n["text_ka"] for n in a["notes"])


def test_score_self(en):
    crit = en.exam_format["essay"]["criteria"]
    r = score_self(crit, {"fluency": 7, "accuracy": 6}, 8)
    assert r["total"] == 13 and r["complete"] and r["max"] == 16
    r = score_self(crit, {"fluency": 7, "accuracy": "x"}, 4)
    assert r["total"] == 4 and not r["complete"]
    assert score_self(crit, {"fluency": 9, "accuracy": True}, 8)["total"] == 0


def test_parse_reply_en(en):
    crit = en.exam_format["essay"]["criteria"]
    reply = 'Here: {"criteria":[{"id":"fluency","points":12,"comment_ka":"კარგი"},{"id":"accuracy","points":5}],"errors":[],"summary_ka":"ok"}'
    r = parse_reply_en(reply, crit, 8)
    assert [c["points"] for c in r["criteria"]] == [8, 5] and r["total"] == 13 and r["max"] == 16
    assert parse_reply_en(reply, crit, 2)["total"] == 4


def test_prompts(en):
    assert len(en.essay.prompts) >= 10 and en.essay.useful and en.essay.tips_ka
    assert "აპისთვის" in en.essay.note_ka


# ----------------------------------------------------------------- database

def test_schema_v9(tmp_path):
    assert LATEST_VERSION >= 9 and {"en_essays", "en_exams"} <= set(USER_TABLES)
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:8]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 8")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and "prompt_en" in db.columns("en_essays") and "items_json" in db.columns("en_exams")
    db.close()


# ----------------------------------------------------------------- essay API

def test_essay_flow(api, app):
    assert api.en_essay_start("phones-school")["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    e = api.en_essay_start("phones-school")["data"]
    assert api.en_essay_start("phones-school")["data"]["id"] == e["id"]              # continue the open draft
    assert api.en_essay_save(e["id"], GOOD[:100], 1000)["data"]["words"] > 10
    assert api.en_essay_self_assess(e["id"], {"fluency": 5})["error"]["code"] == "essay"
    r = api.en_essay_submit(e["id"], GOOD, 900_000)["data"]
    assert r["submitted"] and r["xp"] == 10 and r["analysis"]["enough_words"]
    assert api.en_essay_save(e["id"], "x")["error"]["code"] == "essay"
    s = api.en_essay_self_assess(e["id"], {"fluency": 7, "accuracy": 6})["data"]
    assert s["total"] == 13 and s["xp"] == 3
    assert api.en_essay_self_assess(e["id"], {"fluency": 7, "accuracy": 7})["data"]["xp"] == 0
    assert api.en_essay_ai_review(e["id"])["error"]["code"] == "ai"                  # no key
    reply = {"content": [{"type": "text", "text": json.dumps({"criteria": [{"id": "fluency", "points": 6, "comment_ka": "კარგია"},
                                                                         {"id": "accuracy", "points": 6}], "errors": [],
                                                           "strengths_ka": ["კავშირები"], "improve_ka": [], "summary_ka": "კარგი"})}]}
    sent = {}

    def fake(url, headers, body, timeout):
        sent["body"] = json.loads(body)
        return 200, json.dumps(reply).encode()
    app.ka_essay.reviewer.store.save("sk-ant-" + "a" * 30)
    app.en_essay.reviewer.transport = fake
    ai = api.en_essay_ai_review(e["id"])["data"]
    assert ai["total"] == 12 and "Fluency" in sent["body"]["system"] and "phones" in sent["body"]["messages"][0]["content"]
    o = api.en_essay_overview()["data"]
    assert o["essays"][0]["self_total"] == 14 and o["essays"][0]["ai_total"] == 12 and o["ai"]["configured"]
    e2 = api.en_essay_start("phones-school")["data"]
    assert e2["id"] != e["id"]
    assert api.en_essay_submit(e2["id"], GOOD)["data"]["xp"] == 0                     # XP once per prompt
    assert api.en_essay_delete(e2["id"])["data"]["deleted"] == e2["id"]
    assert len(app.backups.export_data()["tables"]["en_essays"]) == 1
    assert api.en_essay_get(999)["error"]["code"] == "not_found"


# ----------------------------------------------------------------- exam

def _right_state(app, x, essay=True):
    r, v, u = app.english.reading.texts, app.english.vocab.texts, app.english.use
    return {"matching": [q["answer"] for q in r[x["matching"]["id"]]["questions"]],
            "mc": [q["answer"] for q in r[x["mc"]["id"]]["questions"]],
            "vocab": {str(g["n"]): g["answer"] for g in v[x["vocab"]["id"]]["gaps"]},
            "cloze": {str(g["n"]): g["answer"] for g in u.cloze[x["cloze"]["id"]]["gaps"]},
            "dialogue": {str(g["n"]): g["answer"] for g in u.dialogues[x["dialogue"]["id"]]["gaps"]},
            "essay_text": GOOD if essay else "", "essay_ms": 1_800_000}


def test_exam_flow(api, app):
    assert api.en_exam_start()["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    o = api.en_exam_overview()["data"]
    assert o["available"] and o["max_points"] == 62 and o["test_points"] == 70 and o["minutes"] == 150
    assert [p["task"] for p in o["parts"]] == [2, 3, 4, 5, 6, 7]
    x = api.en_exam_start()["data"]
    assert 149 * 60_000 < x["remaining_ms"] <= 150 * 60_000
    assert api.en_exam_start()["data"]["id"] == x["id"]
    assert "\"answer\":" not in json.dumps({k: x[k] for k in ("matching", "mc", "vocab", "cloze", "dialogue")})
    st = _right_state(app, x)
    api.en_exam_save(x["id"], {**st, "matching": ["Z"] + st["matching"][1:], "mc": [True] + st["mc"][1:]})
    saved = api.en_exam_get(x["id"])["data"]["state"]
    assert saved["matching"][0] is None and saved["mc"][0] is None                   # cleaned
    done = api.en_exam_finish(x["id"], st)["data"]
    r = done["result"]
    assert done["finished"] and r["auto"] == 46 and r["essay"] is None and r["total"] is None and r["essay_id"]
    assert all(p["score"] == p["total"] for p in r["parts"].values())
    assert api.en_exam_save(x["id"], st)["error"]["code"] == "exam"
    api.en_essay_self_assess(r["essay_id"], {"fluency": 8, "accuracy": 7})
    again = api.en_exam_get(x["id"])["data"]["result"]
    assert again["total"] == 61 and again["essay_source"] == "self"
    # the parts are in the ordinary practice history too
    assert api.en_reading_list()["data"]["done"] == 2 and api.en_task4_list()["data"]["done"] == 1
    assert api.en_use_list()["data"]["done"] == 2
    p = api.en_progress()["data"]
    assert len(p["exams"]) == 1 and p["exams"][0]["total"] == 61 and p["essays"]["submitted"] == 1
    assert len(p["grammar"]) == 18 and len(p["vocab"]) == 13 and len(p["tasks"]) == 26
    y = api.en_exam_start()["data"]
    assert y["id"] != x["id"] and y["matching"]["id"] != x["matching"]["id"] and y["prompt"]["id"] != x["prompt"]["id"]


def test_exam_empty_and_expired(api, app):
    api.create_profile("ნიკუშა", 10)
    x = api.en_exam_start()["data"]
    st = _right_state(app, x, essay=False)
    st["vocab"] = {}
    api.en_exam_save(x["id"], st)
    with app.db.transaction() as tx:
        tx.execute("UPDATE en_exams SET deadline_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (x["id"],))
    assert api.en_exam_overview()["data"]["open"] is None
    y = api.en_exam_start()["data"]
    assert y["id"] != x["id"]
    old = api.en_exam_get(x["id"])["data"]["result"]
    assert old["over_time"] and old["auto"] == 34 and old["parts"]["vocab"]["answered"] is False
    assert old["essay_id"] is None and old["essay_missing_ka"]
    assert api.en_exam_save(y["id"], "x")["error"]["code"] == "exam"
    assert api.en_exam_abandon(y["id"])["data"]["deleted"] == y["id"]
    assert api.en_exam_abandon(x["id"])["error"]["code"] == "exam"
    assert api.en_exam_get(12345)["error"]["code"] == "not_found"
    assert len(app.backups.export_data()["tables"]["en_exams"]) == 1
