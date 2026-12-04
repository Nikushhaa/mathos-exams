"""History h1–h4: the subject, the official 2026 program, the test format, topic cards, chronology and closed questions."""

import json
import re
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_history
from mathos.subjects.history import _short

HI = ROOT / "content" / "history"


@pytest.fixture(scope="module")
def hi():
    lib = load_history(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_program_mirrors_the_official_document(hi):
    p = hi.program
    assert p["year"] == 2026 and p["source"]["url"].startswith("https://naec.ge/")
    secs = p["sections"]
    assert [s["n"] for s in secs] == list(range(1, 12))
    assert [len(s["items_ka"]) for s in secs] == [5, 5, 10, 14, 11, 8, 5, 10, 2, 5, 4]
    assert secs[0]["name_ka"] == "ძველი აღმოსავლეთი და საქართველო" and secs[0]["items_ka"][-1] == "დიაოხი და კოლხა"
    c11 = next(s for s in secs if s["id"] == "c11-15")["items_ka"][-1]
    assert "დავით აღმაშენებელი" in c11 and "გიორგი III" in c11 and "თამარ მეფე" in c11
    end = secs[-1]["items_ka"]
    assert "დამოუკიდებლობის აღდგენა 1991 წლის 9 აპრილს" in end
    assert any("2008 წლის რუსეთის ინტერვენცია საქართველოში" in i for i in end)
    wwii = next(s for s in secs if s["id"] == "wwii")["items_ka"]
    assert "მოლოტოვ-რიბენტროპის პაქტი" in wwii[0] and wwii[1] == "ქართველები მეორე მსოფლიო ომში"
    assert all(not i.endswith((";", ".")) and "\n" not in i for s in secs for i in s["items_ka"])


def test_exam_format(hi):
    f = hi.exam_format
    assert (f["total_points"], f["minutes"], f["items"]) == (60, 160, 38)
    assert [(t["id"], t["points"]) for t in f["tasks"]] == [("closed", 35), ("map", 6), ("event", 5), ("source", 14)]
    assert [t["numbers"] for t in f["tasks"]] == ["1–35", "36", "37", "38"]
    event = next(t for t in f["tasks"] if t["id"] == "event")
    assert [p["points"] for p in event["parts"]] == [1, 1, 1, 2] and len(event["rules_ka"]) == 3
    assert "25%" in f["pass_ka"] and len(f["sources"]) == 3


def test_validator(tmp_path):
    shutil.copytree(HI, tmp_path / "history")
    f = json.loads((tmp_path / "history" / "exam_format.json").read_text(encoding="utf-8"))
    f["tasks"][0]["points"] = 30
    f["tasks"][2]["parts"][3]["points"] = 3
    (tmp_path / "history" / "exam_format.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    p = json.loads((tmp_path / "history" / "program.json").read_text(encoding="utf-8"))
    p["sections"][1]["id"] = p["sections"][0]["id"]
    p["sections"][2]["items_ka"] = []
    (tmp_path / "history" / "program.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    problems = load_history(tmp_path).problems
    assert any("add up to total_points" in x for x in problems)
    assert any("parts of task 'event'" in x for x in problems)
    assert sum("program.json" in x and "needs a unique id" in x for x in problems) == 2
    assert load_history(tmp_path / "missing").problems == [f"history/{n}.json: file not found"
                                                           for n in ("program", "exam_format", "cards", "questions", "maps",
                                                                     "events", "sources")]


def test_card_validator(tmp_path):
    shutil.copytree(HI, tmp_path / "history")
    c = json.loads((tmp_path / "history" / "cards.json").read_text(encoding="utf-8"))
    c["sections"][0]["dates"][0]["year"] = 3200                      # BC date with a positive year
    c["sections"][1]["persons"] = []
    (tmp_path / "history" / "cards.json").write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    q = json.loads((tmp_path / "history" / "questions.json").read_text(encoding="utf-8"))
    q["sections"][0]["questions"][0]["wrong"][0] = q["sections"][0]["questions"][0]["answer"]
    (tmp_path / "history" / "questions.json").write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
    problems = load_history(tmp_path).problems
    assert any("wrong era" in x for x in problems)
    assert any("card 'greece-rome'" in x for x in problems)
    assert any("ancient-east:1" in x for x in problems)


def test_short_titles_never_cut_a_name():
    long = "საქართველო XI-XV საუკუნეებში (ურთიერთობა ბიზანტიასთან და სელჩუკებთან, დავით აღმაშენებელი, დემეტრე I, გიორგი III, თამარ მეფე)"
    s = _short(long)
    assert s.endswith(" …") and "გიორგი II" not in s.replace("გიორგი III", "")
    assert _short("მოკლე") == "მოკლე"


def test_api_and_search(api):
    o = api.hi_overview()["data"]
    assert o["exam"]["total_points"] == 60 and o["counts"]["sections"] == 11 and o["counts"]["items"] == 79
    assert [p["status"] for p in o["phases"]] == ["done"] * 8
    assert api.hi_program()["data"]["year"] == 2026 and api.hi_exam_format()["data"]["minutes"] == 160
    assert api.select_subject("history")["data"]["home"] == "/hi"
    hits = api.search("ბიზანტია")["data"]
    assert hits and all(h["route"].startswith("/hi/") for h in hits)
    assert any(h["route"] == "/hi/exam-format" for h in api.search("რუკის ანალიზი")["data"])
    assert any(h["kind"] == "hi_section" for h in api.search("მეორე მსოფლიო ომი")["data"])


def test_every_search_kind_has_a_label():
    labels = json.loads((ROOT / "ui" / "i18n" / "ka.json").read_text(encoding="utf-8"))
    code = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "mathos" / "subjects").glob("*.py"))
    kinds = set(re.findall(r'"kind": "((?:ka|en|hi)_[a-z_]+)"', code)) | {"en_cloze", "en_dialogue", "formula", "topic"}
    assert {"ka_work", "en_word", "hi_item"} <= kinds
    assert [k for k in sorted(kinds) if f"search.kind.{k}" not in labels] == []


# ====================================================================== h2–h4
from mathos.subjects.history import build_chronology, date_span, dates_clash  # noqa: E402


def test_cards_cover_every_section(hi):
    assert list(hi.cards) == [s["id"] for s in hi.program["sections"]]
    for c in hi.cards.values():
        assert len(c["facts_ka"]) >= 5 and len(c["dates"]) >= 5 and c["persons"] and len(c["terms"]) >= 4, c["id"]
        assert c["overview_ka"].endswith(".")
        for d in c["dates"]:
            assert ("ძვ.წ." in d["when_ka"]) == (d["year"] < 0), d
    assert "არაფერია გადმოწერილი" in hi.cards_note_ka


def test_key_dates_are_right(hi):
    """A sample of anchor dates checked by hand against standard references."""
    when = {d["event_ka"]: d["when_ka"] for c in hi.cards.values() for d in c["dates"]}
    expect = {"მარათონის ბრძოლა": "ძვ.წ. 490 წ.", "დასავლეთ რომის იმპერიის დაცემა": "476 წ.",
              "საქართველოს გაერთიანება — ბაგრატ III": "1008 წ.", "დიდგორის ბრძოლა": "1121 წ.",
              "კონსტანტინოპოლის დაცემა": "1453 წ.", "გეორგიევსკის ტრაქტატი": "1783 წ.", "კრწანისის ბრძოლა": "1795 წ.",
              "რუსეთის მიერ ქართლ-კახეთის სამეფოს გაუქმება": "1801 წ.",
              "საქართველოს დამოუკიდებლობის გამოცხადება": "1918 წ. 26 მაისი",
              "საქართველოს დამოუკიდებლობის აღდგენა": "1991 წ. 9 აპრილი", "9 აპრილის ტრაგედია თბილისში": "1989 წ. 9 აპრილი"}
    assert {k: when.get(k) for k in expect} == expect


def test_date_spans_and_clashes():
    assert date_span({"when_ka": "1914–1918 წწ.", "year": 1914.5}) == (1914, 1918)
    assert date_span({"when_ka": "ძვ.წ. 431–404 წწ.", "year": -431}) == (-431, -404)
    assert date_span({"when_ka": "ძვ.წ. XVIII ს.", "year": -1760, "approx": True}) == (-1860, -1660)
    war = {"when_ka": "1914–1918 წწ.", "year": 1914.5}
    assert dates_clash(war, {"when_ka": "1918 წ. 11 ნოემბერი", "year": 1918.9})
    assert dates_clash({"when_ka": "1918 წ.", "year": 1918}, {"when_ka": "1918 წ. 26 მაისი", "year": 1918})
    assert not dates_clash(war, {"when_ka": "1921 წ.", "year": 1921})


def test_chronology_bank(hi):
    bank = hi.chrono
    assert len(bank) > 500 and {e.kind for e in bank.values()} == {"dates", "persons", "terms"}
    assert build_chronology(list(hi.cards.values())).keys() == bank.keys()          # deterministic ids
    events = {d["event_ka"]: d for c in hi.cards.values() for d in c["dates"]}
    by_when: dict = {}
    for d in events.values():
        by_when.setdefault(d["when_ka"], []).append(d)
    for e in bank.values():
        assert len(e.wrong) == 3 and len({e.answer, *e.wrong}) == 4, e.id
        kind = e.id.split(":")[1]
        if kind == "d2e":                     # no distractor event could also be "the" event of that date
            assert not any(dates_clash(events[w], events[e.answer]) for w in e.wrong), e.id
        elif kind == "e2d":
            right = events[e.q_ka.removeprefix("როდის მოხდა: ").removesuffix("?")]
            assert right["when_ka"] == e.answer
            assert not any(dates_clash(d, right) for w in e.wrong for d in by_when[w]), e.id
        elif kind == "early":
            years = {x: events[x]["year"] for x in (e.answer, *e.wrong)}
            assert min(years, key=years.get) == e.answer
        elif kind == "order":
            assert len(set(e.answer.split(" → "))) == 3
    for c in hi.cards:
        kinds = {e.id.split(":")[1] for e in bank.values() if e.topic == c}
        assert {"d2e", "e2d", "early", "order", "p2a", "a2p", "t2d", "d2t"} <= kinds, c


def test_closed_questions(hi):
    assert len(hi.tests) >= 80
    for c in hi.cards:
        assert sum(1 for e in hi.tests.values() if e.topic == c) >= 5, c
    assert "NAEC" in hi.questions_note_ka


def test_practice_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    o = api.hi_chrono_overview()["data"]
    assert o["kind"] == "chrono" and o["groups"]["dates"] > 200 and len(o["topics"]) == 11
    st = api.hi_chrono_start({"scope": "topic", "id": "c11-15", "dir": "dates", "count": 5})["data"]
    assert st["exercise"]["topic"] == "c11-15" and st["exercise"]["kind"] == "dates" and st["total"] == 5
    sid = st["session_id"]
    for _ in range(5):
        s = api.en_practice_state(sid)["data"]
        ex = app.hi_chrono.bank[s["exercise"]["id"]]
        r = api.en_practice_answer(sid, s["exercise"]["options"].index(ex.answer))["data"]
        assert r["correct"] and r["topic_route"] == "/hi/cards/c11-15"
        api.en_practice_next(sid)
    assert api.en_practice_state(sid)["data"]["finished"]
    assert app.db.scalar("SELECT COUNT(*) FROM hi_attempts") == 5
    assert app.db.scalar("SELECT COUNT(*) FROM hi_test_attempts") == 0
    t = api.hi_tests_start({"scope": "all", "count": 3})["data"]
    s = api.en_practice_state(t["session_id"])["data"]
    wrong = next(i for i, o in enumerate(s["exercise"]["options"]) if o != app.hi_tests.bank[s["exercise"]["id"]].answer)
    assert not api.en_practice_answer(t["session_id"], wrong)["data"]["correct"]
    assert app.db.scalar("SELECT COUNT(*) FROM hi_test_attempts") == 1
    assert api.hi_tests_overview()["data"]["stats"]["mistakes"] == 1
    assert api.hi_chrono_overview()["data"]["stats"]["known"] == 5
    card = api.hi_card("c11-15")["data"]
    assert card["progress"]["chrono"]["known"] == 5 and card["prev"] == "c4-10" and card["next"] == "c16-18"
    assert [d["year"] for d in card["dates"]] == sorted(d["year"] for d in card["dates"])
    assert api.hi_cards()["data"]["cards"][3]["progress"]["chrono"]["seen"] == 5
    assert not api.hi_card("nope")["ok"]
    assert not api.hi_chrono_start({"scope": "topic", "id": "nope"})["ok"]
    ov = api.hi_overview()["data"]
    assert ov["practice"]["chrono"]["known"] == 5 and ov["counts"]["tests"] == len(app.history.tests)


def test_card_search(api):
    api.select_subject("history")
    hits = api.search("დავით აღმაშენებელი")["data"]
    assert any(h["kind"] == "hi_person" and h["route"] == "/hi/cards/c11-15#persons" for h in hits)
    assert any(h["kind"] == "hi_term" for h in api.search("ოსტრაკიზმი")["data"])
    assert any(h["kind"] == "hi_date" for h in api.search("დიდგორის ბრძოლა")["data"])


# ====================================================================== h5: maps
def test_maps(hi):
    assert len(hi.maps) >= 9
    sections = {m["section"] for m in hi.maps.values()}
    assert len(sections) >= 8 and sections <= set(hi.cards)
    positions = []
    for m in hi.maps.values():
        svg = m["svg_text"]
        assert svg.startswith("<svg") and "<script" not in svg and "პირობითი ნიშნები" in svg, m["id"]
        assert m["title_ka"] and len(m["questions"]) == 6
        for q in m["questions"]:
            assert q["options"][q["correct"]] == q["answer"] and sorted(q["options"]) == sorted([q["answer"], *q["wrong"]])
            positions.append(q["correct"])
    assert all(positions.count(k) >= 5 for k in range(4))          # the right answer is not always in one place
    assert "Natural Earth" in hi.maps_note_ka and "სქემატურ" in hi.maps_note_ka


def test_map_validator(tmp_path):
    shutil.copytree(HI, tmp_path / "history")
    d = json.loads((tmp_path / "history" / "maps.json").read_text(encoding="utf-8"))
    d["maps"][0]["questions"] = d["maps"][0]["questions"][:5]
    d["maps"][1]["svg"] = "maps/nope.svg"
    (tmp_path / "history" / "maps" / "evil.svg").write_text("<svg><script>alert(1)</script></svg>", encoding="utf-8")
    d["maps"][2]["svg"] = "maps/evil.svg"
    (tmp_path / "history" / "maps.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_history(tmp_path).problems
    assert any("six questions" in x for x in problems)
    assert any("SVG file not found" in x for x in problems)
    assert any("plain <svg>" in x for x in problems)


def test_map_task_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    lst = api.hi_map_list()["data"]
    assert len(lst["maps"]) == len(app.history.maps) and lst["done"] == 0
    assert [m["section_n"] for m in lst["maps"]] == sorted(m["section_n"] for m in lst["maps"])
    m = api.hi_map("tamar")["data"]
    assert m["svg"].startswith("<svg") and len(m["questions"]) == 6 and "answer" not in m["questions"][0]
    right = [q["correct"] for q in app.history.maps["tamar"]["questions"]]
    answers = [right[0], (right[1] + 1) % 4, None, *right[3:]]
    r = api.hi_map_submit("tamar", answers, 60000)["data"]
    assert r["score"] == 4 and r["total"] == 6 and r["xp"] == 12
    assert [q["correct"] for q in r["questions"]] == [True, False, False, True, True, True]
    assert r["questions"][2]["chosen"] is None and r["questions"][1]["answer"] == right[1]
    r2 = api.hi_map_submit("tamar", right)["data"]
    assert r2["score"] == 6 and r2["xp"] == 6 and r2["best_before"] == 4            # XP only for the improvement
    assert api.hi_map_list()["data"]["done"] == 1 and api.hi_map("tamar")["data"]["best"] == 6
    assert app.db.scalar("SELECT COUNT(*) FROM hi_tasks WHERE task = 'map'") == 2
    assert not api.hi_map_submit("tamar", [None] * 6)["ok"]
    assert not api.hi_map("nope")["ok"]
    assert api.hi_overview()["data"]["practice"]["maps"]["done"] == 1
    api.select_subject("history")
    assert any(h["kind"] == "hi_map" for h in api.search("ცივი ომი")["data"])


# ====================================================================== h6–h8: events, sources, exam
from mathos.subjects.history_open import estimate_event, estimate_source, has_key, norm  # noqa: E402


def test_events_and_sources_content(hi):
    assert len(hi.events) >= 12 and len(hi.sources) >= 5
    assert not any("ვენის კონგრეს" in e["event_ka"] for e in hi.events.values())          # NAEC's own example is avoided
    for e in hi.events.values():
        assert [q["points"] for q in e["questions"]] == [1, 1, 1, 2]
    for s in hi.sources.values():
        assert sum(q["points"] for q in s["questions"]) == 14 and len(s["questions"]) == 10
        assert s["url"].startswith("https://") and ("wikisource" in s["url"] or "matsne.gov.ge" in s["url"])
        text = " ".join(s["paragraphs"])
        assert "''" not in text and "[[" not in text and "×" not in text      # wiki markup / page furniture removed
    acts = {s["id"]: " ".join(s["paragraphs"]) for s in hi.sources.values()}
    assert "მუდმივი ნეიტრალური სახელმწიფოა" in acts["act-1918"] and "1917 წლის 22 ნოემბერს" in acts["act-1918"]
    assert "1991 წლის 31 მარტის რეფერენდუმით" in acts["act-1991"]
    assert "განაწესნა ერის-თავნი რვანი და სპასპეტი" in acts["pharnavaz"]


def test_model_answers_are_found_in_the_source(hi):
    """Text questions (not opinion ones): the key elements occur in the source text (or its intro)."""
    for s in hi.sources.values():
        text = norm(" ".join(s["paragraphs"]) + " " + s.get("intro_ka", ""))
        for q in s["questions"]:
            if q.get("own"):
                continue
            found = [any(norm(k) in text for k in group) for group in q["keys"]]
            assert sum(found) >= min(q["points"], len(found)), (s["id"], q["n"], found)


def test_estimates(hi):
    assert has_key("ჴელი", ["ხელ"]) and norm("ჳ") == "ვ"
    e = hi.events["georgievsk-1783"]
    est = estimate_event(e, ["ირანის საფრთხე იყო ძლიერი", "რუსეთის იმპერიისთვის, რადგან ამიერკავკასიაში ფეხი მოიკიდა და ძლიერდებოდა",
                             "რუსეთისთვის", "ელაზნაურის ტრაქტატი 1804 წელს: ორივე შემთხვევაში ქართულმა სამეფომ რუსეთის მფარველობა მიიღო ხელშეკრულებით, "
                             "და ორივე შემთხვევაში ამას სამეფოს გაუქმება მოჰყვა"])
    assert [x["points"] for x in est] == [1, 1, 0, 2]
    s = hi.sources["act-1918"]
    est = estimate_source(s, ["თეთრ დარბაზში", "", "რევოლუციამ"] + [""] * 7)
    assert [x["points"] for x in est][:3] == [1, 0, 1] and sum(x["points"] for x in est) == 2


def test_open_task_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    assert len(api.hi_open_list("event")["data"]["items"]) == len(app.history.events)
    x = api.hi_open_get("source", "act-1991")["data"]
    assert "model_ka" not in x["questions"][0] and "keys" not in x["questions"][0] and x["total"] == 14
    a = api.hi_open_submit("source", "act-1991", ["XIX საუკუნეში", "1920 წლის 7 მაისის", "", "9 აპრილის ტრაგედია"])["data"]
    assert a["auto"] == 3 and not a["assessed"] and a["questions"][0]["model"]["items_ka"]
    assert not api.hi_open_assess("source", a["attempt_id"], [2] + [0] * 9)["ok"]            # more than the maximum
    r = api.hi_open_assess("source", a["attempt_id"], [1, 1, 0, 1] + [0] * 6)["data"]
    assert r["score"] == 3 and r["assessed"] and r["xp_now"] == 9
    r = api.hi_open_assess("source", a["attempt_id"], [1, 1, 1, 1] + [0] * 6)["data"]
    assert r["score"] == 4 and r["xp_now"] == 0                                               # XP once per attempt
    assert next(i for i in api.hi_open_list("source")["data"]["items"] if i["id"] == "act-1991")["best"] == 4
    assert not api.hi_open_submit("event", "bagrat-1008", ["", "", "", ""])["ok"]
    assert not api.hi_open_ai("event", a["attempt_id"])["ok"]                                  # wrong kind → not found
    assert not api.hi_open_ai("source", a["attempt_id"])["ok"]                                 # no API key configured


def test_ai_review_parsing():
    from mathos.services.ai_review import parse_reply_hi
    items = [{"n": "38.1", "points": 1}, {"n": "38.7", "points": 2}]
    r = parse_reply_hi('ok {"items": [{"n": "38.1", "points": 5, "comment_ka": "კარგია"}, {"n": "38.7", "points": "1"}], "summary_ka": "ჯამი"}', items)
    assert [i["points"] for i in r["items"]] == [1, 1] and r["points"] == 2 and r["summary_ka"] == "ჯამი"


def test_ai_review_end_to_end(api, app):
    import json as _json
    api.create_profile("ნიკუშა", 10)
    app.ka_essay.reviewer.store.save("sk-ant-test-key-0123456789abcdef")
    reply = {"content": [{"type": "text", "text": _json.dumps({"items": [{"n": "37.1", "points": 1, "comment_ka": "სწორია"}], "summary_ka": "კარგი"})}]}
    app.ka_essay.reviewer.transport = lambda url, headers, body, timeout: (200, _json.dumps(reply).encode())
    a = api.hi_open_submit("event", "bagrat-1008", ["დავით კურაპალატის მხარდაჭერა", "", "", ""])["data"]
    r = api.hi_open_ai("event", a["attempt_id"])["data"]
    assert r["ai"]["points"] == 1 and r["ai"]["items"][0]["comment_ka"] == "სწორია"


def test_exam_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    o = api.hi_exam_overview()["data"]
    assert o["max_points"] == 60 and o["minutes"] == 160 and o["available"] and o["open"] is None
    x = api.hi_exam_start()["data"]
    closed = x["closed"]
    assert len(closed) == 35 and len({q["id"] for q in closed}) == 35
    assert [q["section_n"] for q in closed] == sorted(q["section_n"] for q in closed)
    assert len({app.history.tests[q["id"]].topic for q in closed}) == 11                    # every topic
    assert "answer" not in closed[0] and "model_ka" not in x["source"]["questions"][0]
    assert api.hi_exam_start()["data"]["id"] == x["id"]                                      # one open exam at a time
    right = {q["id"]: q["options"].index(app.history.tests[q["id"]].answer) for q in closed[:10]}
    map_right = [q["correct"] for q in app.history.maps[x["map"]["id"]]["questions"]]
    state = {"closed": right, "map": map_right, "event": ["ა", "", "", ""], "source": [""] * 10, "flags": [closed[0]["id"], "bogus"]}
    assert api.hi_exam_save(x["id"], state)["ok"]
    saved = api.hi_exam_get(x["id"])["data"]["state"]
    assert saved["flags"] == [closed[0]["id"]] and len(saved["closed"]) == 10
    f = api.hi_exam_finish(x["id"])["data"]["result"]
    assert f["parts"]["closed"]["score"] == 10 and f["parts"]["map"]["score"] == 6
    assert f["event_attempt"] and f["source_attempt"] is None and f["missing_ka"] == ["38-ე დავალება"]
    assert f["total"] == 16 + f["event"]["score"] and not f["final"]
    api.hi_open_assess("event", f["event_attempt"], [0, 0, 0, 0])
    y = api.hi_exam_get(x["id"])["data"]["result"]
    assert y["total"] == 16 and y["final"]
    assert not api.hi_exam_save(x["id"], state)["ok"]
    assert app.db.scalar("SELECT COUNT(*) FROM hi_tasks WHERE task = 'map'") == 1               # graded through the map service
    p = api.hi_progress()["data"]
    assert len(p["topics"]) == 11 and p["exams"][0]["total"] == 16


def test_expired_exam_is_finished_on_next_start(api, app):
    from datetime import timedelta
    api.create_profile("ნიკუშა", 10)
    x = api.hi_exam_start()["data"]
    with app.db.transaction() as tx:
        tx.execute("UPDATE hi_exams SET deadline_at = ? WHERE id = ?", ((app.clock.now() - timedelta(minutes=1)).isoformat(timespec="seconds"), x["id"]))
    y = api.hi_exam_start()["data"]
    assert y["id"] != x["id"] and api.hi_exam_get(x["id"])["data"]["finished"]
    assert api.hi_exam_abandon(y["id"])["ok"] and not api.hi_exam_abandon(x["id"])["ok"]


def test_open_search(api):
    api.select_subject("history")
    assert any(h["kind"] == "hi_source" for h in api.search("ჟამთააღმწერელი")["data"])
    assert any(h["kind"] == "hi_event" for h in api.search("გეორგიევსკის ტრაქტატი")["data"])
