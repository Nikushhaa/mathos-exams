"""Phase 25 (English e5): task 5 (grammar cloze) and task 6 (dialogue completion)."""

import json
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_english
from mathos.subjects.english_use import check_use


@pytest.fixture(scope="module")
def en():
    lib = load_english(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_cloze_format(en):
    assert len(en.use.cloze) >= 6
    positions = []
    for t in en.use.cloze.values():
        assert len(t["gaps"]) == 12
        for g in t["gaps"]:
            assert len(set(g["options"])) == 4 and g["topic"] in en.grammar
            positions.append(g["answer"])
    assert all(positions.count(k) >= len(positions) // 5 for k in range(4))       # right answers spread over A–D


def test_dialogue_format(en):
    assert len(en.use.dialogues) >= 6
    for d in en.use.dialogues.values():
        letters = [s["letter"] for s in d["sentences"]]
        answers = [g["answer"] for g in d["gaps"]]
        assert sorted(letters) == list("ABCDEFGH") and len(set(answers)) == 6 and len(d["extra"]) == 2
        assert set(answers) | set(d["extra"]) == set(letters)
        assert [x["gap"] for x in d["lines"] if "gap" in x] == [1, 2, 3, 4, 5, 6]
        gap_speakers = {x["who"] for x in d["lines"] if "gap" in x}
        assert len(gap_speakers) == 1                                             # one person's lines are missing
    assert answers != sorted(answers)                                             # letters are not in gap order


def test_check_use(en):
    c = en.use.cloze["lost-dog"]
    full = check_use("cloze", c, {g["n"]: g["answer"] for g in c["gaps"]})
    assert full["score"] == 12 and full["gaps"][0]["answer_text"] == "to" and full["gaps"][0]["topic"] == "prepositions"
    d = en.use.dialogues["doctor"]
    r = check_use("dialogue", d, {1: d["gaps"][0]["answer"], 2: d["extra"][0]})
    assert r["score"] == 1 and r["extra"] == d["extra"] and r["gaps"][2]["chosen"] is None
    assert r["gaps"][0]["answer_text"].startswith("I've had a terrible headache")


def test_validator(tmp_path):
    shutil.copytree(ROOT / "content" / "english", tmp_path / "english")
    f = tmp_path / "english" / "use_of_english.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["cloze"][0]["gaps"][3]["topic"] = "no-such-rule"
    d["cloze"][1]["text_en"] = d["cloze"][1]["text_en"].replace("{5}", "")
    d["dialogues"][0]["gaps"][1]["answer"] = d["dialogues"][0]["gaps"][0]["answer"]
    d["dialogues"][1]["extra"] = ["A"]
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_english(tmp_path).problems
    assert any("bad gaps: [4]" in p for p in problems)
    assert sum("cloze '" in p for p in problems) == 2 and sum("dialogue '" in p for p in problems) == 2


def test_api(api, app):
    lst = api.en_use_list()["data"]
    assert len(lst["items"]) == 12 and lst["done"] == 0
    c = api.en_use_item("first-job")["data"]
    assert c["exam_task"] == 5 and len(c["gaps"]) == 12 and "answer" not in json.dumps(c["gaps"])
    assert sum(isinstance(p, int) for p in c["parts"]) == 12
    d = api.en_use_item("shoes")["data"]
    assert d["exam_task"] == 6 and d["gaps"] == 6 and [s["letter"] for s in d["sentences"]] == list("ABCDEFGH")
    assert "answer" not in json.dumps(d)
    assert api.en_use_submit("shoes", {"1": "A"})["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    dlg = app.english.use.dialogues["shoes"]
    right = {str(g["n"]): g["answer"] for g in dlg["gaps"]}
    assert api.en_use_submit("shoes", {"1": "A", "2": "A"})["error"]["code"] == "use"
    assert api.en_use_submit("shoes", {"1": "Z"})["error"]["code"] == "use"
    r = api.en_use_submit("shoes", {k: v for k, v in right.items() if int(k) <= 3})["data"]
    assert r["score"] == 3 and r["xp"] == 9 and r["kind"] == "dialogue"
    r = api.en_use_submit("shoes", right)["data"]
    assert r["score"] == 6 and r["xp"] == 9
    cl = app.english.use.cloze["first-job"]
    answers = {str(g["n"]): g["answer"] for g in cl["gaps"]}
    answers["1"] = True                                                            # not an option index
    r = api.en_use_submit("first-job", answers)["data"]
    assert r["score"] == 11 and r["gaps"][0]["chosen"] is None
    lst = api.en_use_list()["data"]
    assert lst["done"] == 1 and lst["tried"] == 2
    assert api.en_overview()["data"]["use"] == {"items": 12, "tried": 2, "done": 1}
    tasks = {r["task"] for r in app.backups.export_data()["tables"]["en_tasks"]}
    assert tasks == {"dialogue", "grammar-cloze"}
    assert api.en_reading_list()["data"]["tried"] == 0 and api.en_task4_list()["data"]["tried"] == 0
    assert api.en_use_item("nope")["error"]["code"] == "not_found"


def test_search(api):
    api.select_subject("english")
    assert any(h["route"] == "/en/use/doctor" for h in api.search("doctor")["data"])
