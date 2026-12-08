"""Phases 34–36 (physics f1–f8): the subject, the program, the test format, topic cards, drill, matching tasks 36–37,
closed questions with five options, calculation problems, questions with a figure, problems 38–41 and the exam."""

import json
import re
import shutil

import pytest

from conftest import ROOT
from mathos.subjects import load_physics
from mathos.subjects.physics import PHASES, _short

PH = ROOT / "content" / "physics"


@pytest.fixture(scope="module")
def ph():
    lib = load_physics(ROOT / "content")
    assert lib.problems == [], lib.problems
    return lib


def test_program_mirrors_the_official_document(ph):
    p = ph.program
    assert p["year"] == 2026 and p["source"]["url"].startswith("https://naec.ge/")
    assert [s["name_ka"] for s in p["skills"]] == ["ცოდნა, გაგება და გამოყენება", "მონაცემების წაკითხვა და ორგანიზება",
                                                    "მონაცემების ანალიზი და შეფასება", "პრობლემის გადაჭრა"]
    topics = {t["id"]: t for t in p["topics"]}
    assert [t["name_ka"] for t in p["topics"]] == [
        "კინემატიკა", "ნიუტონის კანონები და ბუნების ძალები", "მუდმივობის კანონები მექანიკაში", "სტატიკა", "ჰიდრო და აეროსტატიკა",
        "მექანიკური რხევები და ტალღები", "გეომეტრიული ოპტიკა", "სითბური მოვლენები", "ელექტრული მოვლენები", "მაგნიტური მოვლენები"]
    assert topics["kinematics"]["items_ka"][0] == "მექანიკური მოძრაობა" and topics["kinematics"]["items_ka"][-1] == "ცენტრისკენული აჩქარება"
    assert "მექანიზმების მ.ქ.კ." in topics["statics"]["items_ka"]
    assert "სინათლის ბუნებრივი და ხელოვნური წყაროები" in topics["optics"]["items_ka"]
    assert "თერმოდინამიკის I კანონი, მისი გამოყენება იზოპროცესებში" in topics["thermal"]["items_ka"]
    assert topics["magnetic"]["items_ka"][-1] == "რხევით კონტურში რხევების პერიოდის ფორმულა"
    items = [i for t in p["topics"] for i in t["items_ka"]]
    assert len(items) == 189 and all(not i.endswith(".") or i.endswith("მ.ქ.კ.") for i in items)
    assert not any(i.startswith(("მისი ", "მათი ")) for i in items)
    assert not any(re.search(r"\s{2,}", i) for i in items)


def test_exam_format(ph):
    f = ph.exam_format
    assert (f["total_points"], f["minutes"], f["items"]) == (63, 180, 41)
    assert [(t["id"], t["items"], t["points"]) for t in f["tasks"]] == [("closed", 35, 35), ("matching", 2, 10), ("problems", 4, 18)]
    assert [p["points"] for p in f["tasks"][2]["parts"]] == [3, 5, 5, 5]
    assert "16 ქულა" in f["pass_ka"] and "25%" in f["pass_ka"]
    assert len(f["sources"]) == 3 and all(s["url"].startswith("https://") for s in f["sources"])


def test_phases():
    assert [p["id"] for p in PHASES] == [f"f{i}" for i in range(1, 9)]
    assert [p["status"] for p in PHASES] == ["done"] * 8


def test_validator(tmp_path):
    shutil.copytree(PH, tmp_path / "physics")
    f = json.loads((tmp_path / "physics" / "exam_format.json").read_text(encoding="utf-8"))
    f["tasks"][0]["points"] = 30
    f["tasks"][2]["parts"][0]["points"] = 4
    (tmp_path / "physics" / "exam_format.json").write_text(json.dumps(f, ensure_ascii=False), encoding="utf-8")
    p = json.loads((tmp_path / "physics" / "program.json").read_text(encoding="utf-8"))
    p["topics"][1]["id"] = p["topics"][0]["id"]
    p["skills"] = []
    (tmp_path / "physics" / "program.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    problems = load_physics(tmp_path).problems
    assert any("add up to total_points" in x for x in problems)
    assert any("parts of task 'problems'" in x for x in problems)
    assert any("needs a unique id" in x for x in problems)
    assert any("list of skills" in x for x in problems)
    assert load_physics(tmp_path / "missing").problems == ["physics/program.json: file not found", "physics/exam_format.json: file not found"]


def test_short_titles():
    long = "ნიუტონის მეორე კანონის გამოყენება დახრილ სიბრტყეზე მოძრავი სხეულისათვის, გადაბმული სხეულებისათვის, წრეწირზე მოძრავი სხეულისათვის"
    assert _short(long).endswith(" …") and len(_short(long)) < len(long)


def test_api_and_search(api):
    o = api.ph_overview()["data"]
    assert o["exam"]["total_points"] == 63 and {k: o["counts"][k] for k in ("topics", "items", "cards")} == {"topics": 10, "items": 189, "cards": 10}
    assert api.ph_program()["data"]["year"] == 2026 and api.ph_exam_format()["data"]["minutes"] == 180
    assert api.select_subject("physics")["data"]["home"] == "/ph"
    hits = api.search("კინემატიკა")["data"]
    assert hits and all(h["route"].startswith("/ph/") for h in hits) and any(h["kind"] == "ph_topic" for h in hits)
    assert any(h["kind"] == "ph_item" for h in api.search("არქიმედეს კანონი")["data"])
    assert any(h["route"] == "/ph/exam-format" for h in api.search("შესაბამისობის პოვნა")["data"])


def test_every_search_kind_has_a_label():
    labels = json.loads((ROOT / "ui" / "i18n" / "ka.json").read_text(encoding="utf-8"))
    code = (ROOT / "mathos" / "subjects" / "physics.py").read_text(encoding="utf-8")
    kinds = set(re.findall(r'"kind": "(ph_[a-z_]+)"', code))
    assert kinds == {"ph_topic", "ph_item", "ph_task", "ph_term", "ph_formula", "ph_problem"}
    assert all(f"search.kind.{k}" in labels for k in kinds)


# ====================================================================== f2: cards and drill
from mathos.subjects.physics_gen import _value  # noqa: E402


def test_cards_cover_every_topic(ph):
    assert list(ph.cards) == [t["id"] for t in ph.topics()]
    for c in ph.cards.values():
        assert len(c["facts_ka"]) >= 5 and len(c["formulas"]) >= 6 and len(c["quantities"]) >= 3 and len(c["terms"]) >= 5, c["id"]
        for text in [c["overview_ka"], *c["facts_ka"]]:
            assert text.count("$") % 2 == 0
    assert sum(len(c["formulas"]) for c in ph.cards.values()) >= 90


def test_key_formulas_and_units(ph):
    tex = {f["what_ka"]: f["tex"] for c in ph.cards.values() for f in c["formulas"]}
    assert tex["ომის კანონი წრედის უბნისთვის"] == r"I = \dfrac{U}{R}"
    assert tex["თხელი ლინზის ფორმულა"] == r"\dfrac{1}{F} = \dfrac{1}{d} + \dfrac{1}{f}"
    assert tex["რხევით კონტურში რხევის პერიოდი (ტომსონის ფორმულა)"] == r"T = 2\pi\sqrt{L C}"
    assert tex["თერმოდინამიკის I კანონი"] == r"Q = \Delta U + A"
    units = {q["name_ka"]: q["unit_ka"] for c in ph.cards.values() for q in c["quantities"]}
    assert units["ძალა"].startswith("ნიუტონი") and units["მაგნიტური ინდუქცია"].startswith("ტესლა") and units["ელექტროტევადობა"].startswith("ფარადი")
    assert units["ინდუქტივობა"].startswith("ჰენრი") and units["წნევა"].startswith("პასკალი") and units["სიმძლავრე"].startswith("ვატი")


def test_drill_bank(ph):
    d = ph.drill
    assert len(d) >= 380 and {e.kind for e in d.values()} == {"terms", "formulas", "units", "constants"}
    for e in d.values():
        assert len({e.answer, *e.wrong}) == 4 and e.explain_ka.endswith("."), e.id
        assert all(x.count("$") % 2 == 0 for x in (e.q_ka, e.answer, *e.wrong, e.explain_ka)), e.id
    period = [e for e in d.values() if e.kind == "formulas" and e.q_ka.endswith(r"$T = \dfrac{t}{N} = \dfrac{1}{\nu}$?")]
    assert period and all("პერიოდი" not in w for e in period for w in e.wrong)          # the same formula in two topics
    unit_q = [e for e in d.values() if e.id.split(":")[1] == "u2q"]
    assert unit_q and all("ჯოული" not in e.q_ka and "ვოლტი" not in e.q_ka for e in unit_q)   # shared units are not asked backwards
    assert _value(r"e \approx 1{,}6\cdot 10^{-19}\ \text{კ}") == r"1{,}6\cdot 10^{-19}\ \text{კ}"
    assert all(not a.startswith("$e ") for e in d.values() if e.kind == "constants" for a in (e.answer, *e.wrong))


def test_card_validator(tmp_path):
    shutil.copytree(PH, tmp_path / "physics")
    d = json.loads((tmp_path / "physics" / "cards.json").read_text(encoding="utf-8"))
    d["cards"][0]["formulas"] = []
    d["cards"] = d["cards"][:-1]
    (tmp_path / "physics" / "cards.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    problems = load_physics(tmp_path).problems
    assert any("one card per program topic" in x for x in problems)
    assert any("card 'kinematics' needs" in x for x in problems)


def test_drill_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    o = api.ph_drill_overview()["data"]
    assert o["kind"] == "ph_drill" and len(o["topics"]) == 10 and o["groups"]["formulas"] > 150
    st = api.ph_drill_start({"scope": "topic", "id": "optics", "dir": "units", "count": 3})["data"]
    sid = st["session_id"]
    assert st["exercise"]["kind"] == "units" and st["exercise"]["topic"] == "optics"
    for _ in range(st["total"]):
        s = api.en_practice_state(sid)["data"]
        ex = app.ph_drill.bank[s["exercise"]["id"]]
        r = api.en_practice_answer(sid, s["exercise"]["options"].index(ex.answer))["data"]
        assert r["correct"] and r["topic_route"] == "/ph/cards/optics"
        api.en_practice_next(sid)
    assert app.db.scalar("SELECT COUNT(*) FROM ph_drill_attempts") == st["total"]
    assert api.ph_card("optics")["data"]["progress"]["known"] == st["total"]
    assert api.ph_overview()["data"]["practice"]["drill"]["known"] == st["total"]
    assert len(api.ph_cards()["data"]["cards"]) == 10 and not api.ph_card("nope")["ok"]
    api.select_subject("physics")
    assert any(h["kind"] == "ph_formula" and h["route"] == "/ph/cards/electric#formulas" for h in api.search("ომის კანონი")["data"])
    assert any(h["kind"] == "ph_term" for h in api.search("ინერცია")["data"])


def test_schema():
    from mathos.data.migrations import APP_VERSION_FOR_SCHEMA, LATEST_VERSION, USER_TABLES
    assert LATEST_VERSION == 17 and APP_VERSION_FOR_SCHEMA[16] == "1.23.0" and APP_VERSION_FOR_SCHEMA[17] == "1.24.0"
    assert {"ph_drill_attempts", "ph_test_attempts", "ph_calc_attempts", "ph_tasks", "ph_graph_attempts", "ph_exams"} <= set(USER_TABLES)


# ====================================================================== f3: matching 36–37
from mathos.services.ph_practice import score_columns  # noqa: E402
from mathos.subjects.physics_calc import CALC, build_calc, tex_numbers  # noqa: E402


def test_matching_content(ph):
    m = ph.matching
    assert len(m) == 20 and {t["kind"] for t in m.values()} == {"change", "units"} and ph.letters == ["ა", "ბ", "გ", "დ", "ე", "ვ"]
    sp = m["series-parallel"]
    assert [a[0] for a in sp["answer"]] == ["ა", "ე", "ე", "დ", "დ", "გ"]       # R/4, I×4, P×4, U×2, I each ×2, R same
    cap = m["capacitor-source"]
    assert [a[0] for a in cap["answer"]] == ["ბ", "ბ", "გ", "ბ", "ბ", "ა"]
    for t in m.values():
        if t["kind"] == "units":
            r = t["right"]
            assert not (any(x.startswith("ჰერცი") for x in r) and any(x.startswith("წმ⁻¹") for x in r))
            assert not (any(x.startswith("ჯოული") for x in r) and any(x.startswith("ნ·მ") for x in r))


def test_matching_scoring():
    ans = [["ა"], ["ბ"], ["გ"], ["დ"], ["ე"], ["ვ"]]
    assert score_columns(ans, ans) == (5, [True] * 6)
    assert score_columns(ans, [["ა"], ["ბ"], ["გ"], ["დ"], ["ე"], ["ა", "ვ"]])[0] == 4         # an extra mark spoils the column
    assert score_columns(ans, [[]] * 6)[0] == 0 and score_columns(ans, [["ა"]] + [[]] * 5)[0] == 0


def test_matching_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    lst = api.ph_matching_list()["data"]
    assert len(lst["items"]) == 20 and lst["done"] == 0
    t = api.ph_matching_get("gas-isothermal")["data"]
    assert len(t["left"]) == 6 and "answer" not in t and t["letters"][0] == "ა"
    ans = app.physics.matching["gas-isothermal"]["answer"]
    bad = [list(a) for a in ans]
    bad[1] = ["დ"]
    r = api.ph_matching_submit("gas-isothermal", bad, 1000)["data"]
    assert r["score"] == 4 and r["xp"] == 12 and not r["columns"][1]["correct"] and r["right_columns"] == 5
    assert api.ph_matching_submit("gas-isothermal", ans)["data"]["xp"] == 3
    assert not api.ph_matching_submit("gas-isothermal", [[]] * 6)["ok"]
    assert app.db.scalar("SELECT COUNT(*) FROM ph_tasks WHERE task = 'matching'") == 2
    assert api.ph_overview()["data"]["practice"]["matching"]["done"] == 1


# ====================================================================== f4: closed questions
def test_closed_questions(ph):
    assert len(ph.tests) >= 70
    for tid in ph.cards:
        assert sum(1 for e in ph.tests.values() if e.topic == tid) >= 7, tid
    for e in ph.tests.values():
        assert len(e.wrong) == 4 and len({e.answer, *e.wrong}) == 5 and e.explain_ka.count("$") % 2 == 0


# ====================================================================== f5: calculation problems
def test_calc_bank():
    a, b = build_calc(), build_calc()
    assert list(a) == list(b) and len(a) == sum(n for *_, n in CALC.values()) and len({e.q_ka for e in a.values()}) == len(a)
    for e in a.values():
        assert len(e.wrong) == 4 and len({e.answer, *e.wrong}) == 5, e.id
        assert all(t.count("$") % 2 == 0 for t in (e.q_ka, e.answer, *e.wrong, e.explain_ka)), e.id
        assert not re.search(r"\$[^$]*\d,\d[^$]*\$", e.explain_ka), e.id        # decimal commas inside math are {,}
    assert tex_numbers("$0,3\\cdot 20 000$ და 0,3") == "$0{,}3\\cdot 20\\,000$ და 0,3"


def test_calc_answers_are_right():
    import math
    for e in build_calc().values():
        g = e.id.split(":")[1]
        nums = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:,\d+)?", e.q_ka.replace("{,}", ","))]
        val = float(re.sub(r"[^\d,]", "", e.answer.split()[0].replace("{,}", ",").replace("\\pi", "").replace("$", "")).replace(",", "."))
        if g == "accel-distance":
            assert math.isclose(val, nums[0] * nums[1] ** 2 / 2, rel_tol=1e-3)
        elif g == "ohm":
            assert math.isclose(val, nums[1] / nums[0], rel_tol=1e-3)
        elif g == "lens":
            d, F = nums[0], nums[1]
            assert math.isclose(val, F * d / (d - F), rel_tol=1e-3)
        elif g == "heat":
            m, dt, c = nums[0], nums[1], nums[2]
            assert math.isclose(val, c * m * dt / 1000, rel_tol=1e-3)


@pytest.mark.parametrize("bank,table,kind", [("tests", "ph_test_attempts", "ph_tests"), ("calc", "ph_calc_attempts", "ph_calc"),
                                             ("graphs", "ph_graph_attempts", "ph_graphs")])
def test_practice_flow(api, app, bank, table, kind):
    api.create_profile("ნიკუშა", 10)
    o = api.ph_practice_overview(bank)["data"]
    assert o["kind"] == kind and len(o["topics"]) == 10
    st = api.ph_practice_start(bank, {"scope": "topic", "id": "electric", "count": 3})["data"]
    sid, svc = st["session_id"], getattr(app, kind)
    assert len(st["exercise"]["options"]) == 5
    for _ in range(st["total"]):
        s = api.en_practice_state(sid)["data"]
        ex = svc.bank[s["exercise"]["id"]]
        assert api.en_practice_answer(sid, s["exercise"]["options"].index(ex.answer))["data"]["correct"]
        api.en_practice_next(sid)
    assert app.db.scalar(f"SELECT COUNT(*) FROM {table}") == st["total"]
    assert api.ph_overview()["data"]["practice"][bank]["known"] == st["total"]
    assert not api.ph_practice_start("nope", {})["ok"]


# ====================================================================== f6: questions with a figure
from mathos.subjects.physics_graphs import GRAPHS, build_graphs  # noqa: E402


def test_graph_bank(ph):
    a, b = build_graphs(), build_graphs()
    assert list(a) == list(b) and len(a) == sum(n for *_, n in GRAPHS.values()) and len(a) >= 110
    assert {e.topic for e in a.values()} == set(ph.cards)
    for e in a.values():
        assert len({e.answer, *e.wrong}) == 5 and e.figure.startswith("<svg") and "<script" not in e.figure, e.id
        assert all(t.count("$") % 2 == 0 for t in (e.q_ka, e.answer, *e.wrong, e.explain_ka)), e.id
        assert re.search(r"[ა-ჿ]", e.explain_ka), e.id
    assert ph.graphs and all(e.kind == "graph" for e in ph.graphs.values())


def test_graph_answers_are_right():
    """Spot checks: the answer follows from the numbers drawn (lens formula, Ohm's law in the series circuit)."""
    import math
    for e in build_graphs().values():
        g = e.id.split(":")[1]
        expl = e.explain_ka.replace("{,}", ",")
        if g == "lens" and "F =" in expl:
            d, f = map(int, re.findall(r"\$d = (\d+)\$ სმ, \$f = (\d+)\$", expl)[0])
            assert math.isclose(float(e.answer.split()[0].replace(",", ".")), d * f / (d + f), rel_tol=1e-3)
        if g == "process":
            assert e.answer in e.explain_ka


# ====================================================================== f7: problems 38–41
from mathos.subjects import physics_problems as pp  # noqa: E402


def test_problems_content(ph):
    assert len(ph.tasks) >= 20
    assert sum(1 for t in ph.tasks.values() if t["points"] == 3) >= 6 and sum(1 for t in ph.tasks.values() if t["points"] == 5) >= 12
    assert {t["topic"] for t in ph.tasks.values()} == set(ph.cards)
    for t in ph.tasks.values():
        for q in t["questions"]:
            assert q["points"] == len(q["model_ka"]) and all("(1 ქულა)" in s for s in q["model_ka"]), (t["id"], q["n"])
            assert q.get("check"), (t["id"], q["n"])
        model = [q["model_ka"][-1] for q in t["questions"]]
        for q, last in zip(t["questions"], model):           # the value the estimate looks for is the one the model ends with
            vals = q["check"].get("values")
            if vals:
                plain = last.replace("{,}", ",").replace("\\,", " ").replace("\\cdot", "·").replace("^{", "^(").replace("}", ")")
                assert any(math_close(v, pp.numbers(plain)) for v in vals), (t["id"], q["n"], last)


def math_close(v, nums):
    return any(abs(x - v) <= max(abs(v) * 0.01, 1e-12) for x in nums)


def test_problem_estimate():
    assert pp.numbers("q = 2·10⁻⁴ კ; F=1,2*10^-4 ნ; Q = 285 600 ჯ; A = −32 ჯ") == [0.0002, 0.00012, 285600.0, -32.0]
    q = {"points": 2, "model_ka": ["a (1 ქულა)", "b (1 ქულა)"], "check": {"values": [0.84]}}
    assert pp.estimate_question(q, "m = Q/λ = 0,84 კგ")["points"] == 1
    assert pp.estimate_question(q, "m = 1 კგ")["points"] == 0 and pp.estimate_question(q, "")["points"] == 0
    q1 = {"points": 1, "model_ka": ["x (1 ქულა)"], "check": {"keys": ["3T0"]}}
    assert pp.estimate_question(q1, "T₂ = 3 T₀")["points"] == 1


def test_problem_validator(ph):
    data = json.loads((PH / "problems.json").read_text(encoding="utf-8"))
    bad = json.loads(json.dumps(data))
    bad["problems"][0]["questions"][0]["model_ka"].append("ზედმეტი ნაბიჯი (1 ქულა)")
    bad["problems"][1]["figure"] = "<svg><script>x</script></svg>"
    bad["problems"][2]["topic"] = "nope"
    tasks, problems = pp.check(bad, set(ph.cards))
    assert len(tasks) == len(data["problems"]) - 3 and len(problems) == 3


def test_problem_flow(api, app):
    api.create_profile("ნიკუშა", 10)
    lst = api.ph_problem_list()["data"]
    assert len(lst["items"]) == len(app.physics.tasks) and [g["points"] for g in lst["groups"]] == [3, 5]
    t = api.ph_problem_get("p-capacitors")["data"]
    assert len(t["questions"]) == 5 and "model_ka" not in json.dumps(t) and t["points"] == 5
    assert not api.ph_problem_submit("p-capacitors", ["", "", "", "", ""])["ok"]
    a = api.ph_problem_submit("p-capacitors", ["q = C₁U = 2·10⁻⁴ კ", "W = CU²/2 = 0,01 ჯ", "", "", ""], 5000)["data"]
    assert a["auto"] == 2 and not a["assessed"] and a["questions"][0]["model"]["items_ka"][0].endswith("(1 ქულა)")
    r = api.ph_problem_assess(a["attempt_id"], [1, 1, 0, 0, 0])["data"]
    assert r["assessed"] and r["score"] == 2 and r["xp_now"] == 6
    assert not api.ph_problem_assess(a["attempt_id"], [2, 0, 0, 0, 0])["ok"]
    assert api.ph_problem_list()["data"]["items"][[i["id"] for i in lst["items"]].index("p-capacitors")]["best"] == 2
    assert not api.ph_problem_ai(a["attempt_id"])["ok"]                         # no API key
    assert len(api.ph_problem_history("p-capacitors")["data"]) == 1
    assert api.ph_overview()["data"]["practice"]["problems"]["tried"] == 1


def test_ai_review_of_a_problem(app):
    from mathos.services.ai_review import AiKeyStore, AiReviewer
    calls = []

    def transport(url, headers, body, timeout):
        calls.append(json.loads(body))
        reply = {"items": [{"n": "1", "points": 1, "comment_ka": "სწორია."}, {"n": "2", "points": 2, "comment_ka": "x"}], "summary_ka": "კარგია."}
        return 200, json.dumps({"content": [{"type": "text", "text": json.dumps(reply, ensure_ascii=False)}]}).encode()
    store = AiKeyStore(app.paths.user_data / "ai.json")
    store.save("sk-ant-" + "x" * 30, None)
    app.ph_problems.reviewer = AiReviewer(store, transport)
    app.profile.create("ნიკუშა", 10)
    a = app.ph_problems.submit("p38-bullet", ["u = mv/(m+M) = 2 მ/წმ", "Q = 800 - 4 = 796 ჯ"])
    r = app.ph_problems.ai_review(a["attempt_id"])
    assert r["ai"]["points"] == 3 and "physics" in calls[0]["system"] and "(1 ქულა)" in calls[0]["messages"][0]["content"]


# ====================================================================== f8: the exam simulation
def test_exam_flow(api, app):
    from datetime import timedelta
    api.create_profile("ნიკუშა", 10)
    o = api.ph_exam_overview()["data"]
    assert o["available"] and o["max_points"] == 63 and o["pass"] == 16 and o["minutes"] == 180
    x = api.ph_exam_start()["data"]
    assert len(x["closed"]) == 35 and len(x["matching"]) == 2 and [p["n"] for p in x["problems"]] == ["38", "39", "40", "41"]
    assert [p["points"] for p in x["problems"]] == [3, 5, 5, 5] and len({p["topic"] for p in x["problems"]}) == 4
    assert all(len(q["options"]) == 5 for q in x["closed"]) and sum(1 for q in x["closed"] if q["figure"]) == 9
    assert x["matching"][0]["topic"] != x["matching"][1]["topic"] and "answer" not in json.dumps(x["matching"])
    assert api.ph_exam_start()["data"]["id"] == x["id"]                     # resumes the open one
    items = json.loads(app.db.query_one("SELECT items_json FROM ph_exams WHERE id = ?", (x["id"],))["items_json"])
    closed = {}
    for q in x["closed"][:20]:
        e = app.ph_exam._bank(q["id"])
        closed[q["id"]] = q["options"].index(e.answer)
    m36 = app.physics.matching[items["matching"]["36"]]["answer"]
    st = {"closed": closed, "matching": {"36": m36, "37": [[]] * 6}, "problems": {"38": ["ამოხსნა"] * len(x["problems"][0]["questions"])}, "flags": []}
    assert api.ph_exam_save(x["id"], st)["ok"] and not api.ph_exam_save(x["id"], "bad")["ok"]
    r = api.ph_exam_finish(x["id"])["data"]["result"]
    assert r["closed"] == 20 and r["matching"] == 5 and set(r["problem_attempts"]) == {"38"} and r["total"] >= 25 and r["passed"]
    assert set(r["missing"]) == {"39", "40", "41", "37"} and not r["final"]
    aid = r["problem_attempts"]["38"]
    api.ph_problem_assess(aid, [x["problems"][0]["questions"][i]["points"] for i in range(len(x["problems"][0]["questions"]))])
    assert api.ph_exam_get(x["id"])["data"]["result"]["total"] == 28 and api.ph_exam_get(x["id"])["data"]["result"]["final"]
    assert not api.ph_exam_abandon(x["id"])["ok"]
    y = api.ph_exam_start()["data"]                                           # a time-out while the app was closed
    with app.db.transaction() as tx:
        tx.execute("UPDATE ph_exams SET deadline_at = ? WHERE id = ?", ((app.clock.now() - timedelta(minutes=1)).isoformat(timespec="seconds"), y["id"]))
    z = api.ph_exam_start()["data"]
    assert z["id"] != y["id"] and api.ph_exam_get(y["id"])["data"]["finished"]
    assert api.ph_exam_abandon(z["id"])["ok"]
    p = api.ph_progress()["data"]
    assert len(p["topics"]) == 10 and {"drill", "tests", "calc", "graphs"} <= set(p["topics"][0]) and len(p["exams"]) == 2
    assert api.ph_overview()["data"]["exam_sim"]["available"]


def test_every_key_point_of_a_graph_is_on_the_grid():
    """Values must be readable: every vertex of a graph lies on a grid line (otherwise the student would have to guess)."""
    for e in build_graphs().values():
        svg = e.figure
        gx = [float(m) for m in re.findall(r'<line x1="([\d.]+)" y1="[\d.]+" x2="\1" y2="[\d.]+" stroke="#dde2e7"', svg)]
        gy = [float(m) for m in re.findall(r'<line x1="[\d.]+" y1="([\d.]+)" x2="[\d.]+" y2="\1" stroke="#dde2e7"', svg)]
        if not (gx and gy):
            continue
        for cx, cy in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="3"', svg):
            assert any(abs(float(cx) - x) < 0.6 for x in gx) or float(cx) < 60, (e.id, cx)
            assert any(abs(float(cy) - y) < 0.6 for y in gy), (e.id, cy)


def test_answers_appear_in_their_explanations():
    def nums(s):
        s = re.sub(r"(\d) (\d{3})", r"\1\2", s.replace("{,}", ",").replace("\\,", " ").replace("−", "-"))
        return [float(x.replace(",", ".")) for x in re.findall(r"-?\d+(?:,\d+)?", s)]
    for e in [*build_graphs().values(), *build_calc().values()]:
        a = nums(e.answer)
        if a:
            assert any(abs(a[0] - x) <= max(1e-9, abs(a[0]) * 1e-3) for x in nums(e.explain_ka)), e.id
