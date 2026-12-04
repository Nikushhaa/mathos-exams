"""Phase 16 (Georgian g4): the language part of the program — rules and exercises."""

import json
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_georgian
from mathos.subjects.georgian_language import SECTION_ORDER, load_language

KA = ROOT / "content" / "georgian"


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


# ----------------------------------------------------------------- content

def test_every_program_item_has_a_topic(ka):
    sections = ka.program["language"]
    assert [s["id"] for s in sections] == list(SECTION_ORDER)
    expected = {f"{s['id']}-{i}" for s in sections for i in range(1, len(s["items_ka"]) + 1)}
    assert set(ka.lang.topics) == expected and len(expected) == 39
    for tid, t in ka.lang.topics.items():
        assert t["rules_ka"] and t["exercise_count"] >= 3, tid
        assert t["program_item_ka"] in next(s for s in sections if s["id"] == t["section"])["items_ka"]


def test_exercises_become_practice_questions(ka):
    lang = [q for q in ka.quiz.questions.values() if q.family == "lang"]
    assert len(lang) == sum(t["exercise_count"] for t in ka.lang.topics.values()) >= 150
    for q in lang:
        options = [q.answer_ka, *q.wrong_ka]
        assert 2 <= len(options) <= 4 and len(set(options)) == len(options), q.id
        assert q.id.startswith(f"lang:{q.lang_topic}.") and q.topic == "language" and q.work_id is None
        assert q.lang_topic.startswith(q.section + "-")


def test_rules_known_from_the_norm(ka):
    """A few facts the exercises rely on (checked against grammar references)."""
    bank = ka.quiz.questions
    by_answer = {q.answer_ka: q for q in bank.values() if q.family == "lang"}
    assert "ოცდამეერთე" in by_answer and "მეოცდაერთე" in by_answer["ოცდამეერთე"].wrong_ka
    assert "გააკეთებია." in " ".join(by_answer["მასწავლებელმა დავალება გააკეთებინა."].wrong_ka)
    assert "მთას და ბარს" in by_answer["მთასა და ბარს"].wrong_ka
    assert "ქალაქში თბილისში" in by_answer["ქალაქ თბილისში"].wrong_ka
    assert "უფრო უკეთესი" in by_answer["უკეთესი"].wrong_ka
    # "and" is a coordinating conjunction under every school terminology
    q = next(q for q in bank.values() if q.q_ka == "რომელია მაერთებელი კავშირი?")
    assert q.answer_ka == "და"


def test_validator_rejects_broken_language_content(tmp_path, ka):
    folder = tmp_path / "georgian"
    shutil.copytree(KA, folder)
    path = folder / "language" / "morphology.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["topics"] = [t for t in data["topics"] if t["item"] != 12]          # a program item without a topic
    ex = data["topics"][0]["exercises"]
    ex[0]["wrong_ka"] = [ex[0]["answer_ka"]]                                   # the answer among the wrong ones
    ex[1]["wrong_ka"] = []                                                     # no wrong answer at all
    ex[2]["explain_ka"] = "because"                                            # not Georgian
    data["topics"][1]["item"] = 99
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    (folder / "language" / "punctuation.json").unlink()
    problems = load_language(folder, ka.program).problems
    assert any("morphology-1]: exercise 1 needs one answer and 1–3 different wrong answers" in p for p in problems)
    assert any("morphology-1]: exercise 2 needs one answer" in p for p in problems)
    assert any("morphology-1]: exercise 3 needs a Georgian question and explanation" in p for p in problems)
    assert any("'item' must be a program item number" in p for p in problems)
    assert any("topic for program item 12" in p for p in problems)
    assert any("punctuation.json: file not found" in p for p in problems)


# ----------------------------------------------------------------- API

def test_language_endpoints(api, app):
    sections = api.ka_language()["data"]
    assert sum(len(s["topics"]) for s in sections) == 39
    assert all(t["title_ka"] and t["exercises"] >= 3 for s in sections for t in s["topics"])
    t = api.ka_language_topic("morphology-2")["data"]
    assert t["section"] == "morphology" and t["prev"]["id"] == "morphology-1" and t["next"]["id"] == "morphology-3"
    assert "exercises" not in t                                               # answers stay on the server
    assert api.ka_language_topic("lexicology-1")["data"]["prev"] is None
    assert api.ka_language_topic("punctuation-2")["data"]["next"] is None
    assert api.ka_language_topic("morphology-99")["error"]["code"] == "not_found"


def test_search_finds_language_topics(api, app):
    api.select_subject("georgian")
    hits = api.search("ნაცვალსახელი")["data"]
    assert any(h["route"] == "/ka/language/morphology-5" for h in hits)


# ----------------------------------------------------------------- practice

def _play(api, app, cfg, right=True):
    quiz = app.georgian.quiz.questions
    st = api.ka_practice_start(cfg)["data"]
    sid, asked = st["session_id"], []
    while not st["finished"]:
        q = st["question"]
        good = q["options"].index(quiz[q["id"]].answer_ka)
        res = api.ka_practice_answer(sid, good if right else (good + 1) % len(q["options"]))["data"]
        asked.append((q, res))
        st = api.ka_practice_next(sid)["data"]
    return st["summary"], asked


def test_language_scopes(api, app):
    api.create_profile("ნიკუშა", 10)
    summary, asked = _play(api, app, {"scope": "lang_topic", "id": "morphology-2", "count": 30})
    ids = {q["id"] for q, _ in asked}
    assert ids == {f"lang:morphology-2.{i}" for i in range(1, app.georgian.lang.topics["morphology-2"]["exercise_count"] + 1)}
    assert all(q["lang_topic"] == "morphology-2" and q["lang_title_ka"] for q, _ in asked)
    assert all(r["lang_route"] == "/ka/language/morphology-2" and r["work_route"] is None for _, r in asked)
    assert summary["correct"] == len(asked) and summary["review_lang"] == []
    _, asked = _play(api, app, {"scope": "lang_section", "id": "syntax", "count": 8})
    assert len(asked) == 8 and all(q["lang_topic"].startswith("syntax-") for q, _ in asked)
    _, asked = _play(api, app, {"scope": "language", "count": 10})
    assert all(q["id"].startswith("lang:") for q, _ in asked)
    _, asked = _play(api, app, {"scope": "all", "count": 10})
    assert not any(q["id"].startswith("lang:") for q, _ in asked)            # "mixed" stays literature
    stats = api.ka_stats()["data"]
    assert stats["lang_topics"]["morphology-2"]["known"] == stats["lang_topics"]["morphology-2"]["total"]
    assert stats["language"]["seen"] >= 18 and stats["literature"]["seen"] == 10
    assert stats["lang_sections"]["syntax"]["seen"] >= 8
    assert api.ka_practice_start({"scope": "lang_topic", "id": "nope"})["error"]["code"] == "not_found"
    assert api.ka_practice_start({"scope": "lang_section", "id": "nope"})["error"]["code"] == "not_found"


def test_mistakes_are_kept_per_part(api, app):
    api.create_profile("ნიკუშა", 10)
    summary, lang_wrong = _play(api, app, {"scope": "lang_topic", "id": "syntax-5", "count": 30}, right=False)
    assert summary["review_lang"] == [{"id": "syntax-5", "title_ka": app.georgian.lang.topics["syntax-5"]["title_ka"],
                                       "wrong": len(lang_wrong)}]
    assert "წესები" in summary["advice_ka"] and "ბარათ" not in summary["advice_ka"]
    _, lit_wrong = _play(api, app, {"scope": "work", "id": "merani", "count": 3}, right=False)
    stats = api.ka_stats()["data"]
    assert stats["lang_mistakes"] == len(lang_wrong) and stats["mistakes"] == len(lang_wrong) + len(lit_wrong)
    st = api.ka_practice_start({"scope": "mistakes", "id": "language", "count": 30})["data"]
    assert st["total"] == len(lang_wrong) and st["question"]["id"].startswith("lang:syntax-5.")
    api.ka_practice_stop(st["session_id"])
    st = api.ka_practice_start({"scope": "mistakes", "id": "literature", "count": 30})["data"]
    assert st["total"] == len(lit_wrong)
    api.ka_practice_stop(st["session_id"])
    assert api.ka_practice_start({"scope": "mistakes", "count": 30})["data"]["total"] == len(lang_wrong) + len(lit_wrong)
    assert api.ka_practice_start({"scope": "new", "id": "language", "count": 30})["data"]["question"]["id"].startswith("lang:")
    assert api.ka_practice_start({"scope": "mistakes", "id": "music"})["error"]["code"] == "not_found"
