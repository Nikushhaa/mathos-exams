"""Phase 23 (English e3): vocabulary themes, word families, translation/word-form practice and task-4 texts."""

import json
import re
import shutil
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.subjects import load_english
from mathos.subjects.english_vocab import _stems, check_text, split_text

KA = re.compile(r"[ა-ჿ]")


@pytest.fixture(scope="module")
def en():
    lib = load_english(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_themes_and_words(en):
    v = en.vocab
    assert len(v.themes) >= 12 and v.words() >= 240
    for t in v.themes.values():
        assert len(t["words"]) >= 20 and KA.search(t["title_ka"])
        for w in t["words"]:
            assert KA.search(w["ka"]) and w["en"].split()[0][:4].lower() in w["ex_en"].lower()
    assert "აპისთვის" in v.note_ka and "აპისთვის" in v.texts_note_ka


def test_translation_items_have_one_right_answer(en):
    items = [e for e in en.vocab.exercises.values() if e.kind in ("en_ka", "ka_en")]
    assert len(items) == 2 * en.vocab.words()
    for e in items:
        assert len(e.wrong) == 3 and e.answer not in e.wrong and len(set(e.wrong)) == 3
        if e.kind == "en_ka":                      # no distractor shares a word stem with the right meaning
            assert all(not (_stems(w) & _stems(e.answer)) for w in e.wrong), e.id
            assert e.context_en and e.q_en
        else:
            assert e.q_ka and not e.q_en and not e.context_en       # the example would give the answer away
    again = load_english(ROOT / "content").vocab.exercises
    assert all(again[i].wrong == e.wrong for i, e in en.vocab.exercises.items())   # fixed seed: stable options


def test_word_formation(en):
    fams = {f["key"]: [x["en"] for x in f["forms"]] for f in en.vocab.families}
    wf = [e for e in en.vocab.exercises.values() if e.kind == "wf"]
    assert len(wf) >= 40
    for e in wf:
        key = re.search(r"\(([A-Z]+)\)$", e.q_en).group(1).lower()
        assert key in fams and e.q_en.count("___") == 1
        stems = {f.rstrip("e")[:5] for f in fams[key]}
        assert all(any(o.startswith(s[:4]) or s[:4] in o for s in stems) for o in (e.answer, *e.wrong)), e.id


def test_task4_texts(en):
    texts = en.vocab.texts
    assert len(texts) >= 6
    for t in texts.values():
        parts = split_text(t["text_en"])
        assert [p for p in parts if isinstance(p, int)] == list(range(1, 13))
        assert len(t["words"]) == 14 and len(t["extra"]) == 2 and t["words"] == sorted(t["words"], key=str.lower)
        assert {g["answer"] for g in t["gaps"]} | set(t["extra"]) == set(t["words"])
        for x in t["extra"]:                       # an extra word must not appear in the text at all
            assert not re.search(rf"\b{x}\b", t["text_en"], re.I)
    t = texts["festivals"]
    full = check_text(t, {g["n"]: g["answer"] for g in t["gaps"]})
    assert full["score"] == 12
    part = check_text(t, {1: "borrowed", 2: "history"})
    assert part["score"] == 1 and part["gaps"][0]["correct"] is False and part["gaps"][2]["chosen"] is None


def test_validator_rejects_broken_vocab(tmp_path):
    shutil.copytree(ROOT / "content" / "english", tmp_path / "english")
    f = tmp_path / "english" / "vocabulary.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["themes"][0]["words"][0]["ex_en"] = "No such word here."
    d["word_formation"][0]["wrong"] = [d["word_formation"][0]["answer"], "x"]
    d["families"][0]["forms"] = d["families"][0]["forms"][:1]
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    g = tmp_path / "english" / "vocab_texts.json"
    d = json.loads(g.read_text(encoding="utf-8"))
    d["texts"][0]["extra"] = ["nonsense", "quietly"]
    d["texts"][1]["text_en"] = d["texts"][1]["text_en"].replace("{12}", "")
    g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_english(tmp_path).problems
    assert any("example that uses it" in p for p in problems)
    assert any("word family" in p for p in problems)
    assert any("word-formation exercise" in p for p in problems)
    assert sum("text '" in p for p in problems) == 2


def test_schema_v8(tmp_path):
    assert LATEST_VERSION >= 8 and "en_tasks" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:7]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 7")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and "answers_json" in db.columns("en_tasks")
    db.close()


def test_vocab_api_and_practice(api, app):
    o = api.en_vocab_overview()["data"]
    assert len(o["themes"]) == 12 and o["stats"]["exercises"] == len(app.english.vocab.exercises)
    assert {t["id"] for t in o["topics"]} == {f"v-{t}" for t in app.english.vocab.themes} | {"v-families"}
    th = api.en_vocab_theme("health")["data"]
    assert th["prev"] == "travel" and th["next"] == "environment" and len(th["words"]) == 20
    assert api.en_vocab_theme("families")["data"]["families"]
    assert api.en_vocab_theme("nope")["error"]["code"] == "not_found"
    api.create_profile("ნიკუშა", 10)
    st = api.en_vocab_start({"scope": "topic", "id": "v-health", "dir": "ka_en", "count": 4})["data"]
    sid = st["session_id"]
    assert st["kind"] == "vocab" and st["total"] == 4 and st["exercise"]["kind"] == "ka_en"
    bank = app.english.vocab.exercises
    while not st["finished"]:
        ex = bank[st["exercise"]["id"]]
        res = api.en_practice_answer(sid, st["exercise"]["options"].index(ex.answer))["data"]   # routed by session id
        assert res["correct"] and res["topic_route"] == "/en/vocabulary/health"
        st = api.en_practice_next(sid)["data"]
    assert st["summary"]["correct"] == 4 and st["summary"]["kind"] == "vocab"
    # vocabulary answers do not count as grammar and vice versa
    assert api.en_grammar_overview()["data"]["stats"]["answered"] == 0
    assert api.en_vocab_overview()["data"]["stats"]["known"] == 4
    wf = api.en_vocab_start({"dir": "wf", "count": 3})["data"]
    assert wf["exercise"]["kind"] == "wf" and "(" in wf["exercise"]["q_en"]
    g = api.en_practice_start({"count": 3})["data"]
    assert g["kind"] == "grammar" and api.en_practice_stop(g["session_id"])["data"]["kind"] == "grammar"
    assert api.en_overview()["data"]["vocab"]["known"] == 4


def test_task4_api(api, app):
    assert api.en_task4_submit("festivals", {"1": "travel"})["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    lst = api.en_task4_list()["data"]
    assert len(lst["texts"]) == 6 and lst["done"] == 0
    t = api.en_task4_text("festivals")["data"]
    assert [w["letter"] for w in t["words"]] == list("ABCDEFGHIJKLMN") and t["gaps"] == 12
    assert "answer" not in json.dumps(t) and sum(isinstance(p, int) for p in t["parts"]) == 12
    text = app.english.vocab.texts["festivals"]
    right = {str(g["n"]): g["answer"] for g in text["gaps"]}
    assert api.en_task4_submit("festivals", {"1": "travel", "2": "travel"})["error"]["code"] == "task"
    assert api.en_task4_submit("festivals", {"1": "not-a-word"})["error"]["code"] == "task"
    half = {k: v for k, v in right.items() if int(k) <= 6}
    r1 = api.en_task4_submit("festivals", half, 60_000)["data"]
    assert r1["score"] == 6 and r1["xp"] == 18 and r1["gaps"][11]["chosen"] is None
    r2 = api.en_task4_submit("festivals", right)["data"]
    assert r2["score"] == 12 and r2["xp"] == 18 and r2["best_before"] == 6
    assert api.en_task4_submit("festivals", right)["data"]["xp"] == 0
    lst = api.en_task4_list()["data"]
    assert lst["done"] == 1 and lst["texts"][0]["best"] == 12 and lst["texts"][0]["attempts"] == 3
    assert len(app.backups.export_data()["tables"]["en_tasks"]) == 3
    assert api.en_task4_text("nope")["error"]["code"] == "not_found"


def test_search_finds_words_and_themes(api):
    api.select_subject("english")
    hits = api.search("pollution")["data"]
    assert any(h["kind"] == "en_word" and h["route"] == "/en/vocabulary/environment" for h in hits)
    assert any(h["kind"] == "en_vocab" for h in api.search("ჯანმრთელობა")["data"])
