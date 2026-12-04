"""Phase 24 (English e4): reading — task 2 (paragraph matching) and task 3 (multiple choice)."""

import json
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_english
from mathos.subjects.english_reading import check_reading


@pytest.fixture(scope="module")
def en():
    lib = load_english(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_texts_follow_the_exam_format(en):
    texts = en.reading.texts.values()
    assert sum(t["task"] == "matching" for t in texts) >= 4 and sum(t["task"] == "mc" for t in texts) >= 4
    for t in texts:
        assert len(t["questions"]) == 8
        if t["task"] == "matching":
            assert [p["letter"] for p in t["paragraphs"]] == list("ABCDEF")
            assert {q["answer"] for q in t["questions"]} == set("ABCDEF")          # every paragraph is used
            for q in t["questions"]:
                para = next(p for p in t["paragraphs"] if p["letter"] == q["answer"])
                assert q["evidence"] in para["text"]
                others = [p for p in t["paragraphs"] if p["letter"] != q["answer"]]
                assert all(q["evidence"] not in p["text"] for p in others)
        else:
            paras = t["text_en"].split("\n\n")
            for q in t["questions"]:
                assert sum(q["evidence"] in p for p in paras) == 1          # highlightable in one paragraph
                assert len(q["options"]) == 4 and len(set(q["options"])) == 4
    assert "აპისთვის" in en.reading.note_ka


def test_mc_answers_are_not_given_away(en):
    mc = [q for t in en.reading.texts.values() if t["task"] == "mc" for q in t["questions"]]
    positions = [q["answer"] for q in mc]
    assert all(positions.count(k) >= len(mc) // 8 for k in range(4))              # spread over A–D
    longest = sum(1 for q in mc if len(q["options"][q["answer"]]) == max(len(o) for o in q["options"]))
    assert longest <= len(mc) * 0.25


def test_check_reading(en):
    t = en.reading.texts["hobbies"]
    right = [q["answer"] for q in t["questions"]]
    assert check_reading(t, right)["score"] == 8
    r = check_reading(t, ["A", None])
    assert r["score"] == 0 and r["questions"][1]["chosen"] is None and r["questions"][0]["answer"] == "E"
    m = en.reading.texts["bakery"]
    r = check_reading(m, [q["answer"] for q in m["questions"]])
    assert r["score"] == 8 and r["questions"][0]["answer_text"] == m["questions"][0]["options"][m["questions"][0]["answer"]]


def test_validator(tmp_path):
    shutil.copytree(ROOT / "content" / "english", tmp_path / "english")
    f = tmp_path / "english" / "reading.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["texts"][0]["questions"][0]["evidence"] = "not in the text"
    d["texts"][1]["paragraphs"] = d["texts"][1]["paragraphs"][:5]
    mc = next(t for t in d["texts"] if t["task"] == "mc")
    mc["questions"][0]["options"][1] = mc["questions"][0]["options"][0]
    d["texts"][2]["questions"] = d["texts"][2]["questions"][:7]
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_english(tmp_path).problems
    assert any("questions [1] are incomplete" in p for p in problems)
    assert any("six paragraphs" in p for p in problems)
    assert any("needs 8 questions" in p for p in problems)
    assert sum("incomplete" in p for p in problems) == 2


def test_reading_api(api, app):
    lst = api.en_reading_list()["data"]
    assert len(lst["texts"]) == 8 and lst["done"] == 0
    t = api.en_reading_text("hobbies")["data"]
    assert t["exam_task"] == 2 and len(t["paragraphs"]) == 6 and "answer" not in json.dumps(t["questions"])
    m = api.en_reading_text("bakery")["data"]
    assert m["exam_task"] == 3 and all(len(q["options"]) == 4 for q in m["questions"]) and len(m["paragraphs"]) == 6
    assert api.en_reading_submit("hobbies", ["E"])["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    assert api.en_reading_submit("hobbies", [None] * 8)["error"]["code"] == "reading"
    assert api.en_reading_submit("hobbies", "E")["error"]["code"] == "reading"
    right = [q["answer"] for q in app.english.reading.texts["hobbies"]["questions"]]
    r = api.en_reading_submit("hobbies", right[:4] + ["Z", 3, None], 90_000)["data"]
    assert r["score"] == 4 and r["xp"] == 12 and r["questions"][4]["chosen"] is None
    r = api.en_reading_submit("hobbies", right)["data"]
    assert r["score"] == 8 and r["xp"] == 12 and r["best_before"] == 4
    mc_right = [q["answer"] for q in app.english.reading.texts["bakery"]["questions"]]
    r = api.en_reading_submit("bakery", [True] + mc_right[1:])["data"]                 # a bool is not an index
    assert r["score"] == 7 and r["questions"][0]["chosen"] is None
    lst = api.en_reading_list()["data"]
    assert lst["done"] == 1 and lst["tried"] == 2
    assert api.en_overview()["data"]["reading"] == {"texts": 8, "tried": 2, "done": 1}
    rows = app.backups.export_data()["tables"]["en_tasks"]
    assert {r["task"] for r in rows} == {"reading-matching", "reading-mc"}
    assert api.en_task4_list()["data"]["tried"] == 0                               # task 4 counts stay separate
    assert api.en_reading_text("nope")["error"]["code"] == "not_found"


def test_search(api):
    api.select_subject("english")
    assert any(h["route"] == "/en/reading/bakery" for h in api.search("bakery")["data"])
