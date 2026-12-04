"""Phase 14 (Georgian g2): work & author cards, term definitions, bundled texts and the reader."""

import json
import shutil
from datetime import date

import pytest

from conftest import ROOT
from mathos.subjects import load_georgian
from mathos.subjects.georgian_cards import MAX_USER_TEXT, load_cards, normalize_quote, parse_text_file

KA = ROOT / "content" / "georgian"


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


def _program():
    return json.loads((KA / "program.json").read_text(encoding="utf-8"))


# ----------------------------------------------------------------- completeness

def test_every_program_author_work_and_term_has_a_card(ka):
    program = _program()
    works = [w["id"] for a in program["authors"] for w in a["works"]]
    assert len(works) == 66 and set(ka.cards.works) == set(works)
    assert set(ka.cards.authors) == {a["id"] for a in program["authors"]}
    terms = [t for g in program["literature_terms"] for t in g["terms_ka"]]
    assert set(ka.cards.terms) == set(terms) and len(terms) == 67
    for wid, card in ka.cards.works.items():
        assert card["summary_ka"] and card["theme_ka"] and card["idea_ka"], wid
        assert card["features_ka"] and card["exam_focus_ka"] and card["sources"], wid
        assert all(s["url"].startswith("https://") for s in card["sources"]), wid


def test_every_quotation_is_found_word_for_word(ka):
    n = 0
    for wid, card in ka.cards.works.items():
        for q in card.get("quotes", []):
            text = ka.cards.texts[wid]
            assert normalize_quote(q["text_ka"]) in text["norm"], (wid, q["text_ka"])
            n += 1
    assert n >= 100


def test_known_facts_in_cards(ka):
    w = ka.cards.works
    # Shushanik throws the cup at Jojik's wife, not at Varsken
    assert any("ჯოჯიკის ცოლ" in p for p in w["shushanikis-tsameba"]["summary_ka"])
    assert "ძაღლ იყოს თქვენის მკვდრისადა!" in [q["text_ka"] for q in w["stumar-maspindzeli"]["quotes"]]
    assert w["mgzavris-tserilebi"]["written_ka"].startswith("1861")
    a = ka.cards.authors
    assert a["galaktion-tabidze"]["years_ka"].startswith("1891 ან 1892")
    assert a["jemal-qarchkhadze"]["died"] == 1998 and a["konstantine-gamsakhurdia"]["years_ka"] == "1891–1975"


# ----------------------------------------------------------------- public domain

def test_bundled_texts_are_public_domain_and_cite_a_source(ka):
    year = date.today().year
    program = _program()
    author_of = {w["id"]: a["id"] for a in program["authors"] for w in a["works"]}
    assert len(ka.cards.texts) >= 40
    for wid, text in ka.cards.texts.items():
        assert text["meta"]["source"].startswith("https://"), wid
        card = ka.cards.authors[author_of[wid]]
        assert card.get("public_domain") is True or year - card["died"] > 70, wid
    for wid in ("didostatis-marjvena", "me-da-ghame", "igi", "alaverdoba", "haki-adzba"):
        assert wid not in ka.cards.texts            # still under copyright
    assert "gamzrdeli" not in ka.cards.texts        # Wikisource copy is truncated
    assert "ჩართულია" in ka.cards.texts["vepkhistkaosani"]["meta"]["note"]   # honest about being incomplete


def _copy_content(tmp_path):
    folder = tmp_path / "georgian"
    shutil.copytree(KA, folder)
    return folder


def test_validator_rejects_a_text_by_a_living_author(tmp_path):
    folder = _copy_content(tmp_path)
    (folder / "texts" / "igi.md").write_text("---\nsource: https://example.org\n---\n\nიგი სხვებს არ ჰგავდა, იგი სხვანაირი იყო და ეს ტექსტი გრძელია.",
                                             encoding="utf-8")
    problems = load_cards(folder, _program()).problems
    assert any("igi.md" in p and "public domain" in p for p in problems)
    # …and the 70-year rule moves with the calendar: Galaktion (d. 1959) becomes free in 2030
    (folder / "texts" / "igi.md").unlink()
    (folder / "texts" / "tovli.md").write_text("---\nsource: https://example.org\n---\n\nმე ძლიერ მიყვარს იისფერ თოვლის ქალწულებივით ხიდიდან ფენა",
                                               encoding="utf-8")
    assert any("tovli.md" in p for p in load_cards(folder, _program(), today=date(2029, 6, 1)).problems)
    assert not any("tovli.md" in p for p in load_cards(folder, _program(), today=date(2030, 1, 1)).problems)


def test_validator_rejects_invented_quotes_and_broken_cards(tmp_path):
    folder = _copy_content(tmp_path)
    path = folder / "works" / "merani.json"
    card = json.loads(path.read_text(encoding="utf-8"))
    card["quotes"].append({"text_ka": "მერანი მიფრინავს ცაში და მღერის"})
    card["context_ka"] = "სტრიქონი სიის ნაცვლად"
    del card["idea_ka"]
    path.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
    (folder / "works" / "igi.json").unlink()
    authors = json.loads((folder / "authors.json").read_text(encoding="utf-8"))
    authors["ilia-chavchavadze"]["public_domain"] = True          # only for unknown death years
    (folder / "authors.json").write_text(json.dumps(authors, ensure_ascii=False), encoding="utf-8")
    problems = load_cards(folder, _program()).problems
    assert any("merani.json: quotation not found" in p for p in problems)
    assert any("merani.json: 'context_ka'" in p for p in problems)
    assert any("merani.json: 'idea_ka' is required" in p for p in problems)
    assert any("igi.json: card is missing" in p for p in problems)
    assert any("ilia-chavchavadze" in p and "public_domain" in p for p in problems)


def test_quote_normalisation():
    assert normalize_quote("„ბალახი ვიყო სათიბი, / არა მწადიან ცელობა;“") == \
        normalize_quote("ბალახი ვიყო სათიბი,\nარა მწადიან ცელობა;")
    assert normalize_quote("ა — ბ") == normalize_quote("ა - ბ")
    meta, body = parse_text_file("---\ntitle: ა\nsource: https://x\n---\n\nტექსტი\r\n")
    assert meta == {"title": "ა", "source": "https://x"} and body == "ტექსტი"


# ----------------------------------------------------------------- API / reader

def test_work_card_api(api):
    w = api.ka_work("aluda-qetelauri")["data"]
    assert w["has_card"] and w["has_text"] and w["card"]["characters"][0]["name_ka"] == "ალუდა ქეთელაური"
    assert w["text_meta"]["source"].startswith("https://ka.wikisource.org/")
    a = api.ka_author("vazha-pshavela")["data"]
    assert a["card"]["years_ka"] == "1861–1915"
    t = api.ka_term("მეტაფორა")["data"]
    assert t["definition_ka"]
    assert api.ka_term("არარსებული")["error"]["code"] == "not_found"
    assert len(api.ka_literature()["data"]["definitions"]) == 67


def test_reader_prefers_the_students_own_copy(api, app):
    r = api.ka_text("merani")["data"]
    assert r["origin"] == "bundled" and r["has_bundled"] and "მირბის" in r["body"]
    assert api.ka_text("igi")["data"] == {"origin": None, "meta": {}, "body": "", "has_bundled": False}
    assert api.ka_save_text("igi", "---\ntitle: იგი\n---\n\nჩემი ასლი\r\nმეორე ხაზი")["data"]["saved"]
    own = api.ka_text("igi")["data"]
    assert own["origin"] == "user" and own["body"] == "ჩემი ასლი\nმეორე ხაზი" and own["meta"]["title"] == "იგი"
    assert (app.paths.texts_dir / "georgian" / "igi.md").is_file()
    assert api.ka_delete_text("igi")["data"] is True
    assert api.ka_delete_text("igi")["data"] is False
    assert api.ka_text("igi")["data"]["origin"] is None


def test_reader_rejects_bad_input(api, app):
    assert api.ka_save_text("../../evil", "x")["error"]["code"] == "not_found"
    assert api.ka_save_text("merani", "   ")["error"]["code"] == "bad_request"
    assert api.ka_save_text("merani", "ა" * (MAX_USER_TEXT + 1))["error"]["code"] == "bad_request"
    assert api.ka_save_text("merani", 42)["error"]["code"] == "bad_request"
    assert api.ka_delete_text("../x")["error"]["code"] == "not_found"
    assert api.ka_text("nope")["error"]["code"] == "not_found"
    assert not list(app.paths.texts_dir.glob("**/*.tmp"))
