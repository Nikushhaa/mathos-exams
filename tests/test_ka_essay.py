"""Phase 19 (Georgian g7): the essay — official criteria, hints, drafts, self-assessment, optional AI review."""

import json
import sqlite3
import urllib.error

import pytest

from conftest import ROOT
from mathos.data.db import Database
from mathos.data.migrations import LATEST_VERSION, MIGRATIONS, USER_TABLES
from mathos.services.ai_review import AiKeyStore, parse_reply
from mathos.subjects import load_georgian
from mathos.subjects.georgian_essay import analyze, score_self

KEY = "sk-ant-api03-" + "x" * 40

GOOD = ("ვაჟა-ფშაველას პოემაში „ალუდა ქეთელაური“ ალუდა მუცალს კლავს, მაგრამ მარჯვენას არ აჭრის, რადგან მის ვაჟკაცობას აფასებს.\n"
        + "ეს საქციელი ადათს ეწინააღმდეგება, თუმცა ალუდა სინდისს მიჰყვება და მტერში ადამიანს ხედავს. " * 9 + "\n"
        + "დღეს ეს საკითხი აქტუალურია, რადგან თანამედროვე საზოგადოებაში მოწინააღმდეგის პატივისცემა ხშირად გვავიწყდება. " * 4 + "\n"
        + "დასკვნის სახით შეიძლება ითქვას, რომ მტრის ღირსების დაფასება სულიერი სიდიადის ნიშანია.")


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == [], lib.problems[:5]
    return lib


# ----------------------------------------------------------------- content

def test_criteria_follow_the_official_scheme(ka):
    c = ka.essay.criteria
    assert [x["id"] for x in c["criteria"]] == ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
    assert [x["max"] for x in c["criteria"]] == [2, 2, 6, 5, 3, 3, 1, 3, 5, 4] and c["total"] == 34
    assert {x["id"] for x in c["criteria"] if x.get("needs_150")} == {"VIII", "IX", "X"}
    assert c["source"]["url"].startswith("https://naec.ge/") and c["min_words"] == 150
    exam = next(p for p in ka.exam_format["parts"] if p["id"] == "essay")
    assert exam["points"] == 34


def test_prompts_are_tied_to_reading_passages(ka):
    assert len(ka.essay.prompts) == len(ka.reading.sets)
    assert "იმსჯელეთ" in ka.essay.task_ka and "აქტუალურია" in ka.essay.task_ka
    for p in ka.essay.prompts.values():
        assert p["reading_set"] in ka.reading.sets and p["statement_ka"].endswith(".")


# ----------------------------------------------------------------- hints

def test_analyze_counts_and_formal_rules():
    a = analyze(GOOD, ["ალუდა", "მუცალი", "ქეთელაური"])
    assert a["words"] > 150 and a["enough_words"] and a["gradable"] and a["paragraphs"] == 4
    assert a["relevance"] and set(a["refs_found"]) == {"ალუდა", "მუცალი", "ქეთელაური"}
    assert a["slips"] == []
    short = analyze("ალუდა გმირია. ის მტერს აფასებს.", ["ალუდა"])
    assert not short["enough_words"] and not short["gradable"]
    assert any("150" in n["text_ka"] for n in short["notes"]) and any("4–5" in n["text_ka"] for n in short["notes"])
    assert any("აბზაც" in n["text_ka"] for n in short["notes"])
    none = analyze("სულ სხვა რამეზე ვწერ ამ დღეს.", ["ალუდა"])
    assert any("ნაწარმოების, ავტორის" in n["text_ka"] for n in none["notes"])


def test_analyze_finds_reliable_slips_and_comma_places():
    text = ("ვთვლი რომ ეს უფრო უკეთესი გზაა. მე-ც ასე ვფიქრობ, რადგან რომ ყველაზე უდიდესი ფასეულობა ღირსებაა. "
            "კაროჩე, ბევრი რამ ადგილი ჰქონდა. ის მოვიდა მაგრამ წავიდა. ჯამრთელობა მნიშვნელოვანია.")
    found = {s["found_ka"] for s in analyze(text)["slips"]}
    assert {"ვთვლი რომ", "უფრო უკეთესი", "მე-ც", "რადგან რომ", "ყველაზე უდიდესი", "კაროჩე", "ადგილი ჰქონდა",
            "ჯამრთელობა"} <= found
    checks = {c["found_ka"] for c in analyze(text)["checks"]}
    assert "მოვიდა მაგრამ" in checks and "რადგან რომ" not in checks
    ok = analyze("ვიცი, რომ მოვა. ის რომ მოვიდეს, გავიხარებ. უფრო კარგი და ყველაზე კარგი გზა მეტი შრომაა.")
    assert ok["slips"] == [] and ok["checks"] == []           # correct usages are not flagged


def test_score_self_applies_the_exam_rules(ka):
    crit = ka.essay.criteria["criteria"]
    full = {c["id"]: c["max"] for c in crit}
    assert score_self(crit, full, True, True)["total"] == 34
    assert score_self(crit, full, False, True)["total"] == 34 - 3 - 5 - 4        # VIII–X need > 150 words
    assert score_self(crit, full, True, False)["total"] == 0                    # 4–5 sentences: not graded
    part = score_self(crit, {"I": 2, "III": 99, "IV": True}, True, True)
    assert part["total"] == 2 and not part["complete"]


# ----------------------------------------------------------------- AI

def test_ai_reply_is_validated(ka):
    crit = ka.essay.criteria["criteria"]
    reply = "Sure! " + json.dumps({"criteria": [{"id": c["id"], "points": 100, "comment_ka": "კარგი"} for c in crit]
                                   + [{"id": "XI", "points": 9}], "errors": [{"quote": "ა", "fix": "ბ"}] * 60,
                                   "summary_ka": "ჯამი"}, ensure_ascii=False) + " Hope it helps."
    r = parse_reply(reply, crit, True, True)
    assert r["total"] == 34 and len(r["criteria"]) == 10 and len(r["errors"]) == 40
    assert parse_reply(reply, crit, False, True)["total"] == 34 - 12
    with pytest.raises(Exception):
        parse_reply("no json here", crit, True, True)


def test_key_store(tmp_path):
    store = AiKeyStore(tmp_path / "ai.json")
    assert store.status()["configured"] is False
    with pytest.raises(Exception):
        store.save("hello")
    st = store.save(KEY, "claude-opus-5-5")
    assert st["configured"] and st["model"] == "claude-opus-5-5" and KEY not in json.dumps(st)
    assert store.save(KEY, "gpt-9")["model"] == "claude-sonnet-5-5"            # unknown model → default
    assert store.clear()["configured"] is False and not (tmp_path / "ai.json").exists()


# ----------------------------------------------------------------- database

def test_schema_v5_and_upgrade_from_v4(tmp_path):
    assert LATEST_VERSION >= 5 and "ka_essays" in USER_TABLES
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    for _, sql in MIGRATIONS[:4]:
        conn.executescript(sql)
    conn.execute("PRAGMA user_version = 4")
    conn.execute("INSERT INTO profile (id, name, created_at) VALUES (1, 'ნიკა', '2026-01-01')")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.version == LATEST_VERSION and "ai_json" in db.columns("ka_essays")
    db.close()


# ----------------------------------------------------------------- service / API

def test_draft_submit_self_assessment_and_xp(api, app):
    assert api.ka_essay_start("p-merani")["error"]["code"] == "no_profile"
    api.create_profile("ნიკუშა", 10)
    o = api.ka_essay_overview()["data"]
    assert len(o["prompts"]) == 7 and o["essays"] == [] and o["ai"]["configured"] is False
    e = api.ka_essay_start("p-aluda-qetelauri-brdzola")["data"]
    assert e["submitted"] is False and e["passage_ka"] and e["analysis"] is None
    assert api.ka_essay_start("p-aluda-qetelauri-brdzola")["data"]["id"] == e["id"]     # continues the draft
    saved = api.ka_essay_save(e["id"], GOOD, 600000)["data"]
    assert saved["words"] > 150 and saved["paragraphs"] == 4
    assert api.ka_essay_self_assess(e["id"], {"I": 2})["error"]["code"] == "essay"       # draft: not yet
    sub = api.ka_essay_submit(e["id"])["data"]
    assert sub["submitted"] and sub["xp"] == 15 and sub["analysis"]["relevance"]
    assert sub["time_ms"] == 600000 and "ალუდა" in sub["analysis"]["refs_found"]
    assert api.ka_essay_save(e["id"], "ახალი")["error"]["code"] == "essay"                # read-only now
    s1 = api.ka_essay_self_assess(e["id"], {c["id"]: c["max"] for c in o["criteria"]})["data"]
    assert s1["total"] == 34 and s1["complete"] and s1["xp"] == 5
    assert api.ka_essay_self_assess(e["id"], {"I": 1})["data"]["xp"] == 0                 # only once
    again = api.ka_essay_start("p-aluda-qetelauri-brdzola")["data"]
    assert again["id"] != e["id"] and again["text"] == ""                                 # a new version
    sub2 = api.ka_essay_submit(again["id"], GOOD)["data"]
    assert sub2["xp"] == 0                                                                 # first essay on a prompt only
    lst = api.ka_essay_overview()["data"]["essays"]
    assert {x["id"] for x in lst} == {e["id"], again["id"]} and all(x["submitted"] for x in lst)
    assert api.ka_stats()["data"]["essay"]["submitted"] == 2
    assert len(app.backups.export_data()["tables"]["ka_essays"]) == 2
    assert api.ka_essay_delete(again["id"])["data"]["deleted"] == again["id"]
    assert api.ka_essay_get(again["id"])["error"]["code"] == "not_found"


def test_short_essay_gets_no_xp(api, app):
    api.create_profile("ნიკუშა", 10)
    e = api.ka_essay_start("p-merani")["data"]
    sub = api.ka_essay_submit(e["id"], "მერანი ბედს ებრძვის. ის არ ნებდება.")["data"]
    assert sub["xp"] == 0 and not sub["analysis"]["enough_words"]
    assert api.ka_essay_submit(api.ka_essay_start("p-merani")["data"]["id"], "   ")["error"]["code"] == "essay"


def test_ai_review_with_a_fake_service(api, app):
    api.create_profile("ნიკუშა", 10)
    e = api.ka_essay_start("p-merani")["data"]
    api.ka_essay_submit(e["id"], GOOD)
    assert api.ka_essay_ai_review(e["id"])["error"]["code"] == "ai"                       # no key yet
    assert api.ai_save_key("bad")["error"]["code"] == "ai"
    assert api.ai_save_key(KEY)["data"]["configured"]
    crit = app.georgian.essay.criteria["criteria"]
    sent = {}

    def fake(url, headers, body, timeout):
        sent.update(url=url, headers=headers, body=json.loads(body))
        out = {"criteria": [{"id": c["id"], "points": c["max"] - 1, "comment_ka": "კომენტარი"} for c in crit],
               "errors": [{"quote": "ვთვლი", "fix": "მიმაჩნია", "kind": "VIII", "explain_ka": "კალკი"}],
               "strengths_ka": ["ტექსტზე დაყრდნობა"], "improve_ka": ["მეტი მაგალითი"], "summary_ka": "კარგია."}
        return 200, json.dumps({"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}).encode()

    app.ka_essay.reviewer.transport = fake
    r = api.ka_essay_ai_review(e["id"])["data"]
    assert r["total"] == 24 and r["max"] == 34 and r["model"] == "claude-sonnet-5-5" and r["errors"][0]["fix"] == "მიმაჩნია"
    assert sent["url"] == "https://api.anthropic.com/v1/messages" and sent["headers"]["x-api-key"] == KEY
    assert sent["headers"]["anthropic-version"] == "2023-06-01"
    user = sent["body"]["messages"][0]["content"]
    assert "მირბის, მიმაფრენს" in user and GOOD[:40] in user and "ნაშრომის აგება" in user
    assert api.ka_essay_get(e["id"])["data"]["ai"]["total"] == 24
    assert api.ka_essay_overview()["data"]["essays"][0]["ai_total"] == 24

    for status, code in ((401, "ai"), (429, "ai"), (500, "ai")):
        app.ka_essay.reviewer.transport = lambda *a, s=status: (s, b"{}")
        err = api.ka_essay_ai_review(e["id"])["error"]
        assert err["code"] == code and err["message_ka"]

    def offline(*a):
        raise urllib.error.URLError("no network")
    app.ka_essay.reviewer.transport = offline
    assert "ინტერნეტ" in api.ka_essay_ai_review(e["id"])["error"]["message_ka"]
    assert api.ka_essay_get(e["id"])["data"]["ai"]["total"] == 24                          # the earlier review stays


def test_essay_rejects_bad_input(api, app):
    api.create_profile("ნიკუშა", 10)
    assert api.ka_essay_start("nope")["error"]["code"] == "not_found"
    assert api.ka_essay_get("abc")["error"]["code"] == "not_found"
    e = api.ka_essay_start("p-merani")["data"]
    assert api.ka_essay_save(e["id"], 42)["error"]["code"] == "essay"
    assert api.ka_essay_save(e["id"], "ა" * 40000)["error"]["code"] == "essay"
    api.ka_essay_submit(e["id"], GOOD)
    assert api.ka_essay_self_assess(e["id"], "all")["error"]["code"] == "essay"
