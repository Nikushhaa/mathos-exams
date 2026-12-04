"""Phase 17 (Georgian g5): text editing — seeded errors, checking a rewrite, history and XP."""

import json
import shutil
import sqlite3

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.subjects import load_georgian
from mathos.subjects.georgian_editing import KINDS_KA, check, load_editing, tokenize

KA = ROOT / "content" / "georgian"


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


# ----------------------------------------------------------------- content

def test_texts_are_well_formed(ka):
    texts = ka.editing.texts
    assert len(texts) >= 12 and sum(len(t.errors) for t in texts.values()) >= 100
    kinds = {e.kind for t in texts.values() for e in t.errors}
    assert kinds == set(KINDS_KA)                                    # all four kinds of the exam task
    for t in texts.values():
        assert t.wrong_ka != t.right_ka and "{" not in t.wrong_ka and "|" not in t.right_ka
        for e in t.errors:
            assert e.topic is None or e.topic in ka.lang.topics, (t.id, e.index)


def test_the_corrected_text_passes_and_the_given_one_fails(ka):
    for t in ka.editing.texts.values():
        right, wrong = check(t, t.right_ka), check(t, t.wrong_ka)
        assert right["fixed"] == right["total"] == len(t.errors) and right["extra_count"] == 0, t.id
        assert wrong["fixed"] == 0 and wrong["extra_count"] == 0, t.id
        assert right["complete"] and wrong["complete"]


def test_every_accepted_alternative_counts(ka):
    tried = 0
    for t in ka.editing.texts.values():
        for e in t.errors:
            for alt in e.alts_ka:
                res = check(t, t.right_ka.replace(e.right_ka, alt, 1))
                assert res["fixed"] == res["total"] and res["extra_count"] == 0, (t.id, alt)
                tried += 1
    assert tried >= 4


def test_tokenizer_normalises_quotes_dashes_and_ellipsis():
    assert tokenize('„ვეფხისტყაოსანი“') == tokenize('"ვეფხისტყაოსანი"') == ['"', "ვეფხისტყაოსანი", '"']
    assert tokenize("ა - ბ") == tokenize("ა — ბ") == ["ა", "—", "ბ"]
    assert tokenize("რა...") == tokenize("რა…") == ["რა", "…"]
    assert tokenize("ნელ-ნელა, მე-10") == ["ნელ-ნელა", ",", "მე-10"]
    assert tokenize("  ორი\n\nსიტყვა ") == ["ორი", "სიტყვა"]                   # spacing and paragraphs don't matter


def test_partial_fix_missed_errors_and_unneeded_changes(ka):
    t = ka.editing.texts["ekskursia"]
    student = (t.wrong_ka.replace("მევიდა", "მოვიდა")                     # fixed
               .replace("გვითხრა რომ", 'გვითხრა, რომ')                     # fixed (missing comma)
               .replace("ყველაზე საუკეთესო", "საუკეთესო")                 # fixed (superfluous word)
               .replace("ქალაქში მცხეთაში", "ქალაქის მცხეთაში")            # a different wrong form
               .replace("ამიტომ", "ამიტომაც")                             # changed where nothing was wrong
               .replace("ტაძარი ძალიან", "ტაძარი ძლიერ"))
    res = check(t, student)
    assert res["fixed"] == 3 and res["total"] == 12
    by = {e["right_ka"]: e for e in res["errors"]}
    assert by["ქალაქ მცხეთაში"]["fixed"] is False and by["ქალაქ მცხეთაში"]["yours_ka"] == "ქალაქის მცხეთაში"
    assert by["საუკეთესო"]["fixed"] is True
    assert {(x["was_ka"], x["now_ka"]) for x in res["extras"]} == {("ამიტომ", "ამიტომაც"), ("ძალიან", "ძლიერ")}
    assert res["kinds"]["morph"]["fixed"] == 1


def test_an_extra_comma_must_be_removed(ka):
    t = ka.editing.texts["sporti"]                                          # „ჭიდაობა, და ჭადრაკი“
    e = next(e for e in t.errors if e.wrong_ka == ",")
    kept = check(t, t.right_ka.replace("ჭიდაობა და", "ჭიდაობა, და"))
    assert next(r for r in kept["errors"] if r["index"] == e.index)["fixed"] is False
    assert kept["fixed"] == kept["total"] - 1 and kept["extra_count"] == 0


def test_a_fragment_is_not_a_rewrite(ka):
    t = ka.editing.texts["ekskursia"]
    res = check(t, "ავტობუსი სკოლასთან ცხრა საათზე მოვიდა.")
    assert res["complete"] is False and res["fixed"] <= 1


def test_validator_rejects_broken_texts(tmp_path, ka):
    folder = tmp_path / "georgian"
    shutil.copytree(KA, folder)
    path = folder / "editing" / "baghi.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["errors"] = data["errors"][:-1]                                    # one explanation missing
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    p2 = folder / "editing" / "sporti.json"
    d2 = json.loads(p2.read_text(encoding="utf-8"))
    d2["text_ka"] = d2["text_ka"].replace("{ჯამრთელობისთვის|ჯანმრთელობისთვის}", "{ჯამ|ჯან}მრთელობისთვის")
    d2["errors"][1]["kind"] = "spelling"
    d2["errors"][2]["topic"] = "morphology-99"
    p2.write_text(json.dumps(d2, ensure_ascii=False), encoding="utf-8")
    p3 = folder / "editing" / "tserili.json"
    d3 = json.loads(p3.read_text(encoding="utf-8"))
    d3["text_ka"] = d3["text_ka"].replace("{მე-ც|მეც}", "{მეც|მეც}")
    p3.write_text(json.dumps(d3, ensure_ascii=False), encoding="utf-8")
    problems = load_editing(folder, ka.lang.topics).problems
    assert any("baghi.json: 8 marked errors but 7 explanations" in p for p in problems)
    assert any("sporti.json: the error markup must enclose whole words" in p for p in problems)
    assert any("unknown kind 'spelling'" in p for p in problems)
    assert any("unknown language topic 'morphology-99'" in p for p in problems)
    assert any("tserili.json: error 1" in p and "equals a correction" in p for p in problems)


# ----------------------------------------------------------------- database

def test_schema_v3_and_upgrade_from_v2(tmp_path):
    assert LATEST_VERSION >= 3 and "ka_edits" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:2]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 2")
    conn.execute("INSERT INTO profile (id, name, created_at) VALUES (1, 'ნიკა', '2026-01-01')")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and db.scalar("SELECT name FROM profile") == "ნიკა"
    assert "answer_text" in db.columns("ka_edits")
    db.close()


# ----------------------------------------------------------------- API / service

def test_checking_records_history_and_gives_xp_for_improvement(api, app):
    assert api.ka_editing_check("ekskursia", "ტექსტი")["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    t = app.georgian.editing.texts["ekskursia"]
    data = api.ka_editing_text("ekskursia")["data"]
    assert data["text_ka"] == t.wrong_ka and data["error_count"] == 12 and "errors" not in data
    assert sum(data["kind_counts"].values()) == 12 and data["best"] is None and data["last_answer"] is None

    first = api.ka_editing_check("ekskursia", t.wrong_ka.replace("მევიდა", "მოვიდა"), "edit", 5000)["data"]
    assert first["fixed"] == 1 and first["xp"] == 3 and first["best_before"] is None
    assert all("route" in e for e in first["errors"]) and first["pieces"]
    rule = next(e for e in first["errors"] if e["right_ka"] == "მოვიდა")
    assert rule["route"] == "/ka/language/morphology-6" and rule["topic_title_ka"]
    full = api.ka_editing_check("ekskursia", t.right_ka, "exam")["data"]
    assert full["fixed"] == 12 and full["xp"] == 33 and full["best_before"] == 1       # only the improvement
    again = api.ka_editing_check("ekskursia", t.right_ka)["data"]
    assert again["xp"] == 0
    assert api.get_profile()["data"]["level"]["xp"] == 36
    assert api.get_profile()["data"]["studied_today"] is True

    lst = api.ka_editing_list()["data"]
    row = next(x for x in lst["texts"] if x["id"] == "ekskursia")
    assert row["attempts"] == 3 and row["best"] == 12 and lst["done"] == 1
    assert api.ka_editing_text("ekskursia")["data"]["last_answer"] == t.right_ka
    hist = api.ka_editing_history("ekskursia")["data"]
    assert [h["fixed"] for h in hist] == [12, 12, 1] and hist[1]["mode"] == "exam"
    assert api.ka_stats()["data"]["editing"] == {"texts": len(app.georgian.editing.texts), "tried": 1, "done": 1}
    assert len(app.backups.export_data()["tables"]["ka_edits"]) == 3


def test_editing_rejects_bad_input(api, app):
    api.create_profile("ნიკუშა", 10)
    assert api.ka_editing_text("nope")["error"]["code"] == "not_found"
    assert api.ka_editing_check("nope", "ტექსტი")["error"]["code"] == "not_found"
    assert api.ka_editing_check("ekskursia", "   ")["error"]["code"] == "editing"
    assert api.ka_editing_check("ekskursia", None)["error"]["code"] == "editing"
    assert api.ka_editing_check("ekskursia", "ა" * 30_000)["error"]["code"] == "editing"
    odd = api.ka_editing_check("ekskursia", "მოკლე ტექსტი", "weird", "x")["data"]
    assert odd["complete"] is False and odd["xp"] == 0                     # a fragment never earns XP
    assert api.ka_editing_history("ekskursia")["data"][0]["mode"] == "edit"


def test_search_finds_editing_texts(api, app):
    api.select_subject("georgian")
    hits = api.search("ექსკურსია")["data"]
    assert any(h["route"] == "/ka/editing/ekskursia" for h in hits)
