"""Phase 21 (English e1): the subject, the official 2026 program and the test format."""

import json
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_english

EN = ROOT / "content" / "english"


@pytest.fixture(scope="module")
def en():
    lib = load_english(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_program_mirrors_the_official_document(en):
    p = en.program
    assert p["year"] == 2026 and p["level"] == "B1" and p["source"]["url"].startswith("https://www.naec.ge/")
    assert [s["id"] for s in p["skills"]] == ["reading", "listening", "writing", "language"]
    assert any("120-170" in i for i in next(s for s in p["skills"] if s["id"] == "writing")["items_ka"])
    ids = [g["id"] for g in p["grammar"]]
    assert ids == ["nouns", "articles", "adjectives", "numerals", "pronouns", "verbs", "tenses-active", "tenses-passive",
                   "adverbs", "prepositions", "conjunctions", "particles", "sentences", "sentence-parts",
                   "reported-speech", "word-formation", "constructions", "spelling"]
    tenses = next(g for g in p["grammar"] if g["id"] == "tenses-active")["items_ka"]
    assert "Future in the Past Simple" in tenses and "Present, Past Perfect Continuous" in tenses
    passive = next(g for g in p["grammar"] if g["id"] == "tenses-passive")["items_ka"]
    assert passive == ["Present, Past, Future Simple", "Present, Past Continuous", "Present, Past Perfect"]
    assert "Conditional I, II" in " ".join(next(g for g in p["grammar"] if g["id"] == "sentences")["items_ka"])


def test_exam_format(en):
    f = en.exam_format
    assert f["total_points"] == 70 and f["minutes"] == 150 and f["items"] == 55
    assert [t["points"] for t in f["tasks"]] == [8, 8, 8, 12, 12, 6, 16]
    assert [t["id"] for t in f["tasks"]] == ["listening", "reading-matching", "reading-mc", "vocabulary", "grammar",
                                            "dialogue", "essay"]
    e = f["essay"]
    assert (e["words_min"], e["words_max"]) == (120, 170)
    assert [(c["id"], c["max"]) for c in e["criteria"]] == [("fluency", 8), ("accuracy", 8)]
    assert all([b["range"] for b in c["bands"]] == ["8–7", "6–5", "4–3", "2–1", "0"] for c in e["criteria"])
    assert any("110" in r for r in e["rules_ka"]) and any("სახელ" in r for r in e["rules_ka"])
    assert len(f["sources"]) == 2


def test_validator_rejects_broken_files(tmp_path):
    shutil.copytree(EN, tmp_path / "english")
    f = json.loads((tmp_path / "english" / "exam_format.json").read_text(encoding="utf-8"))
    f["tasks"][0]["points"] = 9
    f["essay"]["criteria"][0]["max"] = 9
    (tmp_path / "english" / "exam_format.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    p = json.loads((tmp_path / "english" / "program.json").read_text(encoding="utf-8"))
    p["level"] = "B2"
    p["grammar"][1]["id"] = p["grammar"][0]["id"]
    (tmp_path / "english" / "program.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    problems = load_english(tmp_path).problems
    assert any("add up to total_points" in x for x in problems)
    assert any("essay criteria" in x for x in problems)
    assert any("level is B1" in x for x in problems)
    assert any("unique id" in x for x in problems)
    assert load_english(tmp_path / "missing").problems == ["english/program.json: file not found",
                                                           "english/exam_format.json: file not found",
                                                           "english/grammar.json: file not found",
                                                           "english/vocabulary.json: file not found",
                                                           "english/vocab_texts.json: file not found",
                                                           "english/reading.json: file not found",
                                                           "english/use_of_english.json: file not found",
                                                           "english/essay.json: file not found"]


def test_api_and_search(api, app):
    o = api.en_overview()["data"]
    assert o["exam"]["total_points"] == 70 and o["counts"]["grammar_groups"] == 18
    assert [p["status"] for p in o["phases"]] == ["done"] * 5 + ["skipped", "done", "done"]      # listening skipped
    assert o["counts"]["grammar_topics"] == 18 and o["grammar"]["exercises"] == o["counts"]["grammar_exercises"]
    assert api.en_program()["data"]["level"] == "B1"
    assert api.en_exam_format()["data"]["items"] == 55
    assert api.select_subject("english")["data"]["home"] == "/en"
    hits = api.search("Present Perfect")["data"]
    assert hits and hits[0]["id"] == "tenses-active" and hits[0]["route"] == "/en/grammar/tenses-active"
    assert any(h["route"] == "/en/exam-format" for h in api.search("მოსმენა")["data"])
