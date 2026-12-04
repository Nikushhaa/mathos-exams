"""Phases 31–33 (geography g1–g8): the subject, the program and test format, cards, maps, closed questions,
calculations, figures, open tasks 28–37, regions, the exam simulation and progress."""

import json
import re
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_geography
from mathos.subjects.geography import PHASES, _short

GEO = ROOT / "content" / "geography"


@pytest.fixture(scope="module")
def geo():
    lib = load_geography(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_program_mirrors_the_official_document(geo):
    p = geo.program
    assert p["year"] == 2026 and p["source"]["url"].startswith("https://naec.ge/")
    assert len(p["skills_ka"]) == 5 and p["skills_ka"][0] == "სივრცეში ორიენტირება"
    secs = p["sections"]
    assert [s["name_ka"] for s in secs] == ["გეოგრაფიის შესავალი", "საბუნებისმეტყველო გეოგრაფია", "საზოგადოებრივი გეოგრაფია",
                                            "საქართველოს გეოგრაფია"]
    assert [len(s["topics"]) for s in secs] == [2, 6, 5, 7]
    topics = {t["id"]: t for s in secs for t in s["topics"]}
    assert topics["science"]["name_ka"] == "გეოგრაფიის მეცნიერების შესავალი, სტრუქტურა და კვლევის საგანი"
    assert topics["global-processes"]["name_ka"] == "გლობალური გეოგრაფიული პროცესები" and len(topics["global-processes"]["items_ka"]) == 3
    assert len(topics["ge-nature"]["items_ka"]) == 9 and "შავი ზღვა" in topics["ge-nature"]["items_ka"]
    assert "რუალ ამუნდსენი" in topics["science"]["items_ka"][-1]
    assert "ბრიზი, მუსონი, პასატი, ფიონი" in " ".join(topics["atmosphere"]["items_ka"])
    regions = topics["ge-regions"]["items_ka"][0]
    for r in ("თბილისი", "კახეთი", "სამეგრელო და ზემო სვანეთი", "აჭარა", "აფხაზეთი"):
        assert r in regions
    items = [i for t in topics.values() for i in t["items_ka"]]
    assert len(items) == 62 and all(not i.endswith((";", ".")) and "  " not in i for i in items)
    assert not any(re.search(r"[ა-ჿ]- [ა-ჿ]", i) and "ღონისძიებები-" not in i for i in items)   # no line-break hyphens left


def test_exam_format(geo):
    f = geo.exam_format
    assert (f["total_points"], f["minutes"], f["items"]) == (59, 160, 37)
    assert [(t["id"], t["items"], t["points"]) for t in f["tasks"]] == [("closed", 27, 27), ("open", 10, 32)]
    parts = f["tasks"][1]["parts"]
    assert [p["n"] for p in parts] == [str(n) for n in range(28, 38)] and [p["points"] for p in parts] == [3, 1, 1, 2, 2, 2, 3, 4, 8, 6]
    assert "pass_ka" not in f and "ზღვარი არ არის მითითებული" in f["note_ka"]           # not in NAEC's geography guide
    assert len(f["sources"]) == 3 and all(s["url"].startswith("https://") for s in f["sources"])


def test_phases():
    assert [p["id"] for p in PHASES] == [f"g{i}" for i in range(1, 9)]
    assert [p["status"] for p in PHASES] == ["done"] * 8


def test_validator(tmp_path):
    shutil.copytree(GEO, tmp_path / "geography")
    f = json.loads((tmp_path / "geography" / "exam_format.json").read_text(encoding="utf-8"))
    f["tasks"][0]["points"] = 30
    f["tasks"][1]["parts"][0]["points"] = 4
    (tmp_path / "geography" / "exam_format.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    p = json.loads((tmp_path / "geography" / "program.json").read_text(encoding="utf-8"))
    p["sections"][1]["topics"][0]["id"] = p["sections"][0]["topics"][0]["id"]
    p["skills_ka"] = []
    (tmp_path / "geography" / "program.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    problems = load_geography(tmp_path).problems
    assert any("add up to total_points" in x for x in problems)
    assert any("parts of task 'open'" in x for x in problems)
    assert any("needs a unique id" in x for x in problems)
    assert any("list of skills" in x for x in problems)
    assert load_geography(tmp_path / "missing").problems == ["geography/program.json: file not found",
                                                             "geography/exam_format.json: file not found"]


def test_short_titles():
    assert _short("ა" * 20) == "ა" * 20
    long = "ატმოსფერული წნევა; ჰაერის ტენიანობა; სხვადასხვა ტიპის ქარები, მათი წარმოშობა და გავრცელების კანონზომიერებები (ბრიზი, მუსონი)"
    assert _short(long).endswith(" …") and len(_short(long)) < len(long)


def test_api_and_search(api):
    o = api.geo_overview()["data"]
    assert o["exam"]["total_points"] == 59 and {k: o["counts"][k] for k in ("sections", "topics", "items", "cards")} == {
        "sections": 4, "topics": 20, "items": 62, "cards": 20}
    assert api.geo_program()["data"]["year"] == 2026 and api.geo_exam_format()["data"]["minutes"] == 160
    assert api.select_subject("geography")["data"]["home"] == "/geo"
    hits = api.search("ატმოსფერო")["data"]
    assert hits and all(h["route"].startswith("/geo/") for h in hits) and any(h["kind"] == "geo_topic" for h in hits)
    assert any(h["kind"] == "geo_item" for h in api.search("ურბანიზაცია")["data"])
    assert any(h["route"] == "/geo/exam-format" for h in api.search("ღია დავალებები")["data"])


def test_every_search_kind_has_a_label():
    labels = json.loads((ROOT / "ui" / "i18n" / "ka.json").read_text(encoding="utf-8"))
    code = (ROOT / "mathos" / "subjects" / "geography.py").read_text(encoding="utf-8")
    kinds = set(re.findall(r'"kind": "(geo_[a-z_]+)"', code))
    assert kinds == {"geo_topic", "geo_item", "geo_task", "geo_term", "geo_map"}
    assert all(f"search.kind.{k}" in labels for k in kinds)



# ====================================================================== g2: cards and term practice
from mathos.subjects.geography_gen import CALC, build_calc, build_charts, num  # noqa: E402


def test_cards_cover_every_topic(geo):
    assert list(geo.cards) == [t["id"] for t in geo.topics()]
    for c in geo.cards.values():
        assert len(c["overview_ka"]) > 150 and len(c["facts_ka"]) >= 5 and len(c["terms"]) >= 3, c["id"]
        assert all(f.endswith(".") for f in c["facts_ka"]), c["id"]
    total = sum(len(c["terms"]) for c in geo.cards.values())
    assert total >= 100 and len(geo.terms) == 2 * total + sum(len(c["numbers"]) for c in geo.cards.values())
    assert "NAEC" in geo.cards_note_ka and "2014" in geo.cards_note_ka


def test_key_facts_are_right(geo):
    text = lambda tid: " ".join([geo.cards[tid]["overview_ka"], *geo.cards[tid]["facts_ka"],  # noqa: E731
                                 *(n["value_ka"] + " " + n["what_ka"] for n in geo.cards[tid]["numbers"])])
    assert "69 700 კმ²" in text("ge-location") and "3 713 804" in text("ge-population") and "1 108 717" in text("ge-population")
    assert "შხარა" in text("ge-nature") and "1364" in text("ge-nature") and "ფარავან" in text("ge-nature")
    assert "1912" in text("ge-protection") and "1995" in text("ge-protection")
    assert "1945" in text("cooperation") and "193" in text("cooperation") and "27" in text("cooperation") and "2023" in text("cooperation")
    assert "≈6 °C" in text("atmosphere") and "760" in text("atmosphere") and "≈78%" in text("atmosphere")
    assert "≈111 კმ" in text("maps") and "15°" in text("earth") and "1642" in text("hydrosphere")


def test_term_exercises_never_offer_the_same_term_twice(geo):
    for e in geo.terms.values():
        assert len({e.answer, *e.wrong}) == 4 and e.explain_ka.endswith(".")
        if "ენდემი" in e.q_ka:
            assert not any(w.startswith("სახეობა, რომელიც მხოლოდ") for w in e.wrong)


def test_closed_questions(geo):
    assert len(geo.tests) >= 100
    for tid in geo.cards:
        assert sum(1 for e in geo.tests.values() if e.topic == tid) >= 4, tid
    assert all(len({e.answer, *e.wrong}) == 4 for e in geo.tests.values())


# ====================================================================== g3: maps
def test_maps(geo):
    assert len(geo.maps) == 9
    assert {m["topic"] for m in geo.maps.values()} >= {"hydrosphere", "lithosphere", "political-map", "ge-nature", "ge-regions",
                                                      "ge-protection"}
    for m in geo.maps.values():
        svg = m["svg_text"]
        assert svg.startswith("<svg") and "<script" not in svg and len(svg) < 80_000, m["id"]
        for q in m["questions"]:
            assert q["options"][q["correct"]] == q["answer"] and sorted(q["options"]) == sorted([q["answer"], *q["wrong"]])
            assert q["explain_ka"].endswith("."), q
    q = geo.maps["ge-regions"]["questions"]
    assert q[0]["answer"] == "სამცხე-ჯავახეთი" and q[1]["answer"] == "12" and q[1]["options"] == sorted(q[1]["options"], key=int)
    assert "Natural Earth" in geo.maps_note_ka and "სქემატურ" in geo.maps_note_ka


def test_map_validator(tmp_path):
    shutil.copytree(GEO, tmp_path / "geography")
    d = json.loads((tmp_path / "geography" / "maps.json").read_text(encoding="utf-8"))
    d["maps"][0]["questions"] = d["maps"][0]["questions"][:5]
    d["maps"][1]["topic"] = "nope"
    (tmp_path / "geography" / "maps" / "evil.svg").write_text("<svg><script>alert(1)</script></svg>", encoding="utf-8")
    d["maps"][2]["svg"] = "maps/evil.svg"
    (tmp_path / "geography" / "maps.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_geography(tmp_path).problems
    assert any("six questions" in x for x in problems)
    assert any("unknown topic 'nope'" in x for x in problems)
    assert any("plain <svg>" in x for x in problems)


def test_map_task_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    lst = api.geo_map_list()["data"]
    assert len(lst["maps"]) == 9 and lst["done"] == 0
    m = api.geo_map("ge-regions")["data"]
    assert m["svg"].startswith("<svg") and len(m["questions"]) == 6 and "answer" not in m["questions"][0]
    right = [q["correct"] for q in app.geography.maps["ge-regions"]["questions"]]
    r = api.geo_map_submit("ge-regions", [right[0], (right[1] + 1) % 4, None, *right[3:]], 1000)["data"]
    assert r["score"] == 4 and r["xp"] == 12 and "ორიენტირ" in r["advice_ka"]
    assert api.geo_map_submit("ge-regions", right)["data"]["xp"] == 6
    assert app.db.scalar("SELECT COUNT(*) FROM geo_tasks") == 2 and app.db.scalar("SELECT COUNT(*) FROM hi_tasks") == 0
    assert api.geo_overview()["data"]["practice"]["maps"]["done"] == 1
    assert not api.geo_map("tamar")["ok"]
    api.select_subject("geography")
    assert any(h["kind"] == "geo_map" for h in api.search("საქართველოს მხარეები")["data"])
    assert any(h["kind"] == "geo_term" and h["route"] == "/geo/cards/atmosphere#terms" for h in api.search("მუსონი")["data"])


# ====================================================================== g5: calculations
def test_number_format():
    assert num(3500) == "3 500" and num(0.875) == "0,875" and num(-1.5) == "−1,5" and num(12.0) == "12"


def test_calc_bank():
    a, b = build_calc(), build_calc()
    assert list(a) == list(b) and all(a[k].q_ka == b[k].q_ka for k in a)                       # deterministic
    assert len(a) == sum(n for _, _, n in CALC.values())
    assert len({e.q_ka for e in a.values()}) == len(a)
    for e in a.values():
        assert len({e.answer, *e.wrong}) == 4, e.id
        key = e.answer.replace("≈", "").replace("+", "").split()[0].rstrip("‰%")
        assert key in e.explain_ka, e.id
    ex = next(e for e in a.values() if "1:50 000" in e.q_ka and "7 სმ" in e.q_ka)
    assert ex.answer == "3,5 კმ"


def test_calc_answers_follow_the_rules():
    import re as _re
    for e in build_calc().values():
        g = e.id.split(":")[1]
        nums = [float(x.replace(" ", "").replace(",", ".").replace("−", "-")) for x in _re.findall(r"−?\d[\d ]*(?:,\d+)?", e.q_ka)]
        if g == "pressure":
            dp = nums[0] - nums[1]
            assert e.answer == f"≈{num(dp * 10.5)} მ"
        elif g == "temp-altitude":
            h0, t0, h1 = nums[0], nums[1], nums[2]
            t1 = t0 - 6 * (h1 - h0) / 1000
            assert e.answer.startswith(("+" if t1 > 0 else "−" if t1 < 0 else "") + num(abs(t1)))
        elif g == "density":
            assert e.answer == f"{num(nums[1] * 1e6 / nums[0])} კაცი/კმ²"


# ====================================================================== g6: figures
def test_chart_bank():
    c = build_charts()
    assert len(c) >= 40 and {e.topic for e in c.values()} == {"climate", "pyramid", "bar", "line", "pie"}
    for e in c.values():
        assert e.figure.startswith("<svg") and "<script" not in e.figure and "სასწავლო მონაცემები" in e.figure
        assert len({e.answer, *e.wrong}) == 4 and "figure" in e.public()
    assert "figure" not in build_calc()["calc:river:1"].public()
    assert c["chart:climate:cont:amp"].answer == "36 °C" and c["chart:climate:mons:wet"].answer == "ივლისი"
    assert c["chart:climate:south:hemi"].answer == "სამხრეთ ნახევარსფეროში"


# ====================================================================== the shared player
@pytest.mark.parametrize("bank,table", [("terms", "geo_term_attempts"), ("tests", "geo_test_attempts"),
                                        ("calc", "geo_calc_attempts"), ("charts", "geo_chart_attempts")])
def test_practice_flow(api, app, bank, table):
    api.create_profile("ნიკუშა", 10)
    o = api.geo_practice_overview(bank)["data"]
    assert o["kind"] == f"geo_{bank}" and o["topics"] and o["note_ka"]
    topic = o["topics"][0]["id"]
    st = api.geo_practice_start(bank, {"scope": "topic", "id": topic, "count": 3})["data"]
    sid, svc = st["session_id"], getattr(app, f"geo_{bank}")
    assert st["kind"] == f"geo_{bank}" and st["exercise"]["topic"] == topic
    for _ in range(st["total"]):
        s = api.en_practice_state(sid)["data"]
        ex = svc.bank[s["exercise"]["id"]]
        assert ("figure" in s["exercise"]) == (bank == "charts")
        assert api.en_practice_answer(sid, s["exercise"]["options"].index(ex.answer))["data"]["correct"]
        api.en_practice_next(sid)
    assert api.en_practice_state(sid)["data"]["finished"]
    assert app.db.scalar(f"SELECT COUNT(*) FROM {table}") == st["total"]
    assert api.geo_overview()["data"]["practice"][bank]["known"] == st["total"]
    assert not api.geo_practice_start("nope", {})["ok"]


def test_cards_api(api, app):
    api.create_profile("ნიკუშა", 10)
    cards = api.geo_cards()["data"]["cards"]
    assert len(cards) == 20 and cards[0]["id"] == "science" and cards[0]["progress"]["terms"]["total"] > 0
    c = api.geo_card("ge-nature")["data"]
    assert c["prev"] == "ge-location" and c["next"] == "ge-environment" and c["program_items_ka"]
    assert {m["id"] for m in c["maps"]} == {"ge-relief", "ge-waters"}
    st = api.geo_practice_start("terms", {"scope": "all", "dir": "numbers", "count": 3})["data"]
    assert st["exercise"]["kind"] == "numbers"
    assert not api.geo_card("nope")["ok"]


def test_schema_and_backup_tables():
    from mathos.data.migrations import APP_VERSION_FOR_SCHEMA, LATEST_VERSION, USER_TABLES
    assert LATEST_VERSION >= 14 and APP_VERSION_FOR_SCHEMA[13] == "1.20.0" and APP_VERSION_FOR_SCHEMA[14] == "1.21.0"
    assert "geo_exams" in USER_TABLES
    assert {"geo_term_attempts", "geo_test_attempts", "geo_calc_attempts", "geo_chart_attempts", "geo_tasks"} <= set(USER_TABLES)



# ====================================================================== g7: open tasks 28–37 and regions
from mathos.subjects import geography_open as gopen  # noqa: E402


def test_open_tasks_content(geo):
    t = geo.open_tasks
    assert len(t) >= 30 and {x["type"] for x in t.values()} == set(gopen.POINTS)
    assert sum(gopen.POINTS.values()) == 32
    for x in t.values():
        assert sum(q["points"] for q in x["questions"]) == gopen.POINTS[x["type"]], x["id"]
        for f in x["figures"]:
            svg = geo.open_figures[f]
            assert svg.startswith("<svg") and "<script" not in svg and len(svg) < 120_000, f
    regions = [x for x in t.values() if x.get("region")]
    assert len(regions) == 11 and sum(r["region"]["population"] for r in regions) == 3_713_804      # the 2014 census
    kakheti = t["region-kakheti"]["region"]
    assert (kakheti["area"], kakheti["population"], kakheti["centre_ka"]) == (11311, 318_583, "თელავი")
    for r in regions:
        dens = r["questions"][1]
        assert abs(dens["value"] - r["region"]["population"] / r["region"]["area"]) < 0.1
    assert "2014" in geo.open_note_ka and "NAEC" in geo.open_note_ka


def test_open_estimates(geo):
    est = lambda tid, answers: [e["points"] for e in gopen.estimate(geo.open_tasks[tid], answers)]  # noqa: E731
    assert est("region-imereti", ["იმერეთი, ცენტრი — ქუთაისი", "533 906 ÷ 6 475 ≈ 82,5", "რიონი და ყვირილა",
                                  "მანგანუმის მოპოვება ჭიათურაში, მევენახეობა", "აქ მანგანუმის საბადოა"]) == [1, 1, 1, 2, 1]
    assert est("region-imereti", ["იმერეთი", "80", "რიონი", "ტურიზმი", ""]) == [0, 0, 0, 1, 0]
    assert est("political-1", ["1, 3, 5", "2,4 და 6", "49-ე პარალელს მიუყვება", "ანდების ქედზე"]) == [1, 1, 1, 1]
    assert est("political-1", ["1, 3", "2, 4, 5, 6", "", ""]) == [0, 0, 0, 0]
    assert est("pyramids-1", ["A, ფართო ფუძე", "16 + 12,5 + 15,5 + 12,3 = 56,3%", "I ტიპი: შობადობა დაბალია"]) == [1, 1, 1]
    assert est("pyramids-1", ["A და B", "", ""])[0] == 0
    assert est("topo-1", ["140 მ", "90°", "160 − 92 = 68 მ"]) == [1, 1, 1]
    q = {"kind": "num", "points": 1, "value": 2199.0, "tol": 44}
    assert gopen.estimate_question(q, "1 108 717 ÷ 504,2 = 2 199")["points"] == 1
    assert gopen.numbers("1 108 717 და 504,2; −3") == [1108717.0, 504.2, -3.0]


def test_open_validator(tmp_path):
    shutil.copytree(GEO, tmp_path / "geography")
    d = json.loads((tmp_path / "geography" / "open.json").read_text(encoding="utf-8"))
    d["tasks"][0]["questions"][0]["points"] = 5
    d["tasks"][1]["figures"] = ["open/nope.svg"]
    d["tasks"] = [x for x in d["tasks"] if x["type"] != "30"]
    (tmp_path / "geography" / "open.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_geography(tmp_path).problems
    assert any("worth 3 points" in x for x in problems)
    assert any("not a plain <svg>" in x for x in problems)
    assert any("no task of type 30" in x for x in problems)


def test_open_task_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    lst = api.geo_open_list()["data"]
    assert len(lst["items"]) == len(app.geography.open_tasks) and [t["type"] for t in lst["types"]] == list(gopen.POINTS)
    t = api.geo_open_get("region-guria")["data"]
    assert t["points"] == 6 and t["figures"][0].startswith("<svg") and "model_ka" not in t["questions"][0] and t["table"]["rows"]
    a = api.geo_open_submit("region-guria", ["გურია, ოზურგეთი", "113 350 ÷ 2 033 ≈ 55,8", "სუფსა და ნატანები", "ჩაი, ციტრუსი",
                                             "ნოტიო სუბტროპიკული ჰავა"], 5000)["data"]
    assert a["auto"] == 6 and not a["assessed"] and a["region"]["centre_ka"] == "ოზურგეთი" and a["questions"][0]["model"]["items_ka"]
    r = api.geo_open_assess(a["attempt_id"], [1, 1, 1, 2, 0])["data"]
    assert r["assessed"] and r["score"] == 5 and r["xp_now"] == 15
    assert api.geo_open_assess(a["attempt_id"], [1, 1, 1, 2, 1])["data"]["xp_now"] == 0          # XP once per attempt
    assert not api.geo_open_assess(a["attempt_id"], [3, 1, 1, 2, 1])["ok"]
    assert not api.geo_open_submit("region-guria", ["", "", "", "", ""])["ok"]
    assert app.db.scalar("SELECT COUNT(*) FROM geo_tasks WHERE task = 'open'") == 1
    assert api.geo_open_history("region-guria")["data"][0]["score"] == 6
    reg = api.geo_regions()["data"]["regions"]
    assert len(reg) == 11 and next(x for x in reg if x["id"] == "region-guria")["best"] == 6
    assert not api.geo_open_ai(a["attempt_id"])["ok"]                                            # no API key


def test_open_ai_review(api, app):
    api.create_profile("ნიკუშა", 10)
    rev = app.geo_open.reviewer
    rev.store.save("sk-ant-test-key-0123456789abcdef")
    reply = json.dumps({"items": [{"n": "31.1", "points": 1, "comment_ka": "სწორია."}, {"n": "31.2", "points": 0, "comment_ka": "არ არის."}],
                        "summary_ka": "კარგია."})
    rev.transport = lambda url, headers, body, timeout: (200, json.dumps({"content": [{"type": "text", "text": reply}], "model": "m"}).encode())
    a = api.geo_open_submit("hazard-sahel", ["გაუდაბნოება", ""])["data"]
    r = api.geo_open_ai(a["attempt_id"])["data"]
    assert r["ai"]["points"] == 1 and r["ai"]["items"][1]["comment_ka"] == "არ არის."


# ====================================================================== g8: exam and progress
def test_exam_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    o = api.geo_exam_overview()["data"]
    assert o["available"] and o["max_points"] == 59 and o["minutes"] == 160 and len(o["open_types"]) == 10
    x = api.geo_exam_start()["data"]
    assert len(x["closed"]) == 27 and [t["type"] for t in x["open"]] == list(gopen.POINTS)
    topics = [app.geography.tests[c["id"]].topic for c in x["closed"] if ":q" in c["id"]]
    assert sorted(topics) == sorted(app.geography.cards)                                        # one question per topic
    assert sum(1 for c in x["closed"] if c["id"].startswith("calc:")) == 4 and sum(1 for c in x["closed"] if c["figure"]) == 3
    assert api.geo_exam_start()["data"]["id"] == x["id"]                                         # one open exam at a time
    right = {}
    for c in x["closed"][:10]:
        e = app.geo_exam._bank(c["id"])
        right[c["id"]] = c["options"].index(e.answer)
    region = next(t for t in x["open"] if t["type"] == "37")
    st = {"closed": right, "open": {"37": ["ა", "", "", "", ""], "35": ["1, 3, 5"] + [""] * 3}}
    assert api.geo_exam_save(x["id"], st)["ok"]
    y = api.geo_exam_finish(x["id"])["data"]
    res = y["result"]
    assert y["finished"] and res["closed"] == 10 and set(res["open_attempts"]) == {"37", "35"} and len(res["missing"]) == 8
    assert res["total"] == res["closed"] + res["open"] and not res["final"]
    for typ, aid in res["open_attempts"].items():
        a = api.geo_open_attempt(aid)["data"]
        api.geo_open_assess(aid, [0] * len(a["questions"]))
    z = api.geo_exam_get(x["id"])["data"]["result"]
    assert z["final"] and z["total"] == 10 and region["id"] in res["open_tasks"].values()
    assert not api.geo_exam_save(x["id"], st)["ok"] and not api.geo_exam_abandon(x["id"])["ok"]
    p = api.geo_progress()["data"]
    assert len(p["topics"]) == 20 and len(p["skills"]) == 13 and p["exams"][0]["total"] == 10
    assert api.geo_overview()["data"]["exam_sim"]["last"]["total"] == 10


def test_expired_exam_is_finished_on_next_start(api, app):
    from datetime import timedelta
    api.create_profile("ნიკუშა", 10)
    x = api.geo_exam_start()["data"]
    with app.db.transaction() as tx:
        tx.execute("UPDATE geo_exams SET deadline_at = ? WHERE id = ?", ((app.clock.now() - timedelta(minutes=1)).isoformat(timespec="seconds"), x["id"]))
    y = api.geo_exam_start()["data"]
    assert y["id"] != x["id"] and api.geo_exam_get(x["id"])["data"]["finished"]
    assert api.geo_exam_abandon(y["id"])["ok"] and not api.geo_exam_get(y["id"])["ok"]
