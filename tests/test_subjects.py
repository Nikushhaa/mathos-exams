"""Phase 13: several subjects in one app; Georgian language & literature — official 2026 program."""

import json

import pytest

from conftest import ROOT
from mathos.core.config import SUBJECT_IDS, Settings
from mathos.subjects import load_georgian, load_subjects
from mathos.subjects.georgian import PHASES


@pytest.fixture(scope="module")
def ka():
    lib = load_georgian(ROOT / "content")
    assert lib.problems == []
    return lib


# ----------------------------------------------------------------- registry
def test_subject_registry_is_valid():
    reg = load_subjects(ROOT / "content" / "subjects.json")
    assert reg.problems == []
    assert [s.id for s in reg.subjects] == ["math", "georgian", "history", "geography", "physics", "english"]
    assert reg.available_ids() == ["math", "georgian", "history", "geography", "physics", "english"]
    assert tuple(reg.available_ids()) == SUBJECT_IDS          # settings accept exactly the subjects that can be opened
    assert all(s.home is None for s in reg.subjects if s.status == "planned")


def test_registry_reports_broken_files(tmp_path):
    bad = tmp_path / "subjects.json"
    bad.write_text(json.dumps({"subjects": [{"id": "georgian", "status": "weird"}, {"id": "x", "status": "ready"}]}),
                   encoding="utf-8")
    problems = load_subjects(bad).problems
    assert any("unknown status" in p for p in problems)
    assert any("no home route" in p for p in problems)
    assert any("'math' subject is required" in p for p in problems)
    bad.write_text("{", encoding="utf-8")
    assert load_subjects(bad).problems


def test_settings_subject_is_validated():
    assert Settings.from_dict({"subject": "georgian"}).subject == "georgian"
    assert Settings.from_dict({"subject": "history"}).subject == "history"
    assert Settings.from_dict({"subject": "geography"}).subject == "geography"
    assert Settings.from_dict({"subject": "physics"}).subject == "physics"
    for value in ("chemistry", "", None, 5, ["math"]):
        assert Settings.from_dict({"subject": value}).subject == "math"
    s = Settings.from_dict({"ask_subject_on_start": 0})
    assert s.ask_subject_on_start is False
    assert Settings().ask_subject_on_start is True              # by default the chooser is shown on start


# ----------------------------------------------------------------- Georgian program
def test_program_matches_the_official_2026_list(ka):
    """Spot checks against the NAEC 2026 program (naec.ge) — authors in order, works and notes."""
    names = [a["name_ka"] for a in ka.authors.values()]
    assert len(names) == 27 and len(ka.works) == 66
    assert names[:4] == ["იაკობ ხუცესი", "იოვანე საბანისძე", "გიორგი მერჩულე", "შოთა რუსთველი"]
    assert names[-1] == "გურამ დოჩანაშვილი"
    by_title = {w["title_ka"]: w for w in ka.works.values()}
    for title in ("შუშანიკის წამება", "აბო თბილელის წამება", "გრიგოლ ხანძთელის ცხოვრება"):
        assert by_title[title]["program_note_ka"] == "სასკოლო შემოკლებული ვარიანტი"
        assert by_title[title]["kind"] == "hagiography"
    v = by_title["ვეფხისტყაოსანი"]
    assert v["parts_ka"] == ["„დასაწყისიდან“ „ტარიელის თათბირამდე“", "„დასასრული“"]
    assert "ნათაძისა" in v["program_note_ka"]
    assert by_title["აჩრდილი"]["program_note_ka"] == "VII თავი"
    assert by_title["ყვარყვარე თუთაბერი"]["program_note_ka"] == "I და IV მოქმედებები"
    assert len(ka.authors["davit-guramishvili"]["works"][0]["parts_ka"]) == 10
    assert len(ka.authors["sulkhan-saba-orbeliani"]["works"][0]["parts_ka"]) == 7
    # works that were dropped in 2025 and are back in the 2026 program
    for title in ("ბედნიერი ერი", "სულიკო", "ბახტრიონი", "მშობლიური ეფემერა", "კოსმოპოლიტიზმი და პატრიოტიზმი"):
        assert title in by_title
    counts = {}
    for w in ka.works.values():
        counts[w["kind"]] = counts.get(w["kind"], 0) + 1
    assert counts == {"hagiography": 3, "poem": 9, "prose": 1, "collection": 1, "lyric": 36, "story": 11,
                      "article": 2, "novel": 2, "play": 1}


def test_language_sections_and_terms(ka):
    sections = ka.language()
    assert [s["name_ka"] for s in sections] == ["ლექსიკოლოგია", "სტილისტიკა", "მორფოლოგია", "სინტაქსი", "პუნქტუაცია"]
    assert sections[-1]["items_ka"] == ["სასვენი ნიშნები", "სასვენ ნიშანთა ხმარების წესები"]
    terms = [t for g in ka.program["literature_terms"] for t in g["terms_ka"]]
    assert len(terms) == 67 and len(set(terms)) == 67
    for t in ("მეტაფორა", "ეპითეტი", "ჰიპერბოლა", "ტაეპი", "მუხამბაზი", "ტრიოლეტი", "მხატვრული სახე"):
        assert t in terms
    assert ka.program["periods_ka"] == ["სასულიერო მწერლობა", "კლასიკური ხანის მწერლობა", "აღორძინების ხანის მწერლობა",
                                        "რომანტიზმი", "რეალიზმი", "მოდერნიზმი", "პოსტმოდერნიზმი"]


def test_exam_format_matches_the_2026_test(ka):
    f = ka.exam_format
    assert (f["total_points"], f["minutes"]) == (60, 180)
    assert [(p["id"], p["points"], p["tasks"]) for p in f["parts"]] == [
        ("editing", 16, [1]), ("reading", 10, list(range(2, 12))), ("essay", 34, [12])]
    essay = f["parts"][2]
    assert any("150 სიტყვას" in r for r in essay["rules_ka"])
    assert all(s["url"].startswith("https://") for s in f["sources"])


def test_validator_catches_broken_georgian_content(tmp_path):
    folder = tmp_path / "georgian"
    folder.mkdir()
    program = json.loads((ROOT / "content" / "georgian" / "program.json").read_text(encoding="utf-8"))
    program["authors"][1]["works"].append(dict(program["authors"][0]["works"][0]))     # duplicate work id
    program["authors"][2]["works"][0]["kind"] = "sonnet-ish"
    fmt = json.loads((ROOT / "content" / "georgian" / "exam_format.json").read_text(encoding="utf-8"))
    fmt["parts"][0]["points"] = 15
    (folder / "program.json").write_text(json.dumps(program, ensure_ascii=False), encoding="utf-8")
    (folder / "exam_format.json").write_text(json.dumps(fmt, ensure_ascii=False), encoding="utf-8")
    problems = load_georgian(tmp_path).problems
    assert any("duplicate id" in p for p in problems)
    assert any("unknown kind" in p for p in problems)
    assert any("add up to 59" in p for p in problems)


def test_georgian_search(ka):
    top = lambda q: [r["title"] for r in ka.search(q)][:3]  # noqa: E731
    assert top("შუშანიკი") == ["შუშანიკის წამება"]
    hits = ka.search("მერანი")
    assert [h["route"] for h in hits[:2]] == ["/ka/work/merani", "/ka/reading/merani"]   # the work, then its reading set
    assert top("ვეფხისტყაოსანი")[0] == "ვეფხისტყაოსანი"
    assert "ილია ჭავჭავაძე" in top("ილია")
    assert top("მეტაფორა") == ["მეტაფორა"]
    assert top("სინტაქსი")[0] == "სინტაქსი"
    assert ka.search("") == [] and ka.search("zzzz") == []
    for r in ka.search("ვაჟა"):
        assert r["route"].startswith("/ka/")


def test_roadmap_has_one_next_phase():
    statuses = [p["status"] for p in PHASES]
    assert statuses.count("next") <= 1 and statuses[0] == "done"
    if "next" not in statuses:                                   # all stages shipped
        assert set(statuses) == {"done"}


# ----------------------------------------------------------------- API
def test_subject_api(api, app):
    data = api.list_subjects()["data"]
    assert data["current"] == "math" and data["ask_on_start"] is True
    assert api.select_subject("georgian")["ok"]
    assert app.settings.subject == "georgian"
    assert json.loads(app.paths.settings_file.read_text(encoding="utf-8"))["subject"] == "georgian"
    import dataclasses
    app.subjects.subjects = [dataclasses.replace(x, status="planned", home=None) if x.id == "physics" else x for x in app.subjects.subjects]
    r = api.select_subject("physics")                          # a subject that is not ready yet cannot be opened
    assert not r["ok"] and r["error"]["code"] == "bad_request" and "ფიზიკა" in r["error"]["message_ka"]
    assert api.select_subject("nope")["error"]["code"] == "not_found"
    assert app.settings.subject == "georgian"
    info = api.app_info()["data"]
    assert info["subject"] == "georgian" and info["ask_subject_on_start"] is True
    assert app.validation.ok


def test_search_follows_the_open_subject(api):
    assert api.search("მერანი")["data"] == []                 # mathematics is open
    api.select_subject("georgian")
    assert api.search("მერანი")["data"][0]["route"] == "/ka/work/merani"
    api.select_subject("math")
    assert api.search("პითაგორას თეორემა")["data"]


def test_georgian_endpoints(api):
    o = api.ka_overview()["data"]
    assert o["counts"] == {"language_sections": 5, "language_items": 39, "terms": 67, "periods": 7,
                           "authors": 27, "works": 66}
    assert o["exam"]["total_points"] == 60
    w = api.ka_work("achrdili")["data"]
    assert w["author"]["name_ka"] == "ილია ჭავჭავაძე" and w["kind_ka"] == "პოემა"
    assert {x["id"] for x in w["other_works"]} >= {"otaraant-qvrivi", "bednieri-eri"}
    assert api.ka_author("paolo-iashvili")["data"]["works"][0]["title_ka"] == "პოეზია"
    assert api.ka_work("nope")["error"]["code"] == "not_found"
    assert api.ka_author(None)["error"]["code"] == "not_found"
    assert len(api.ka_language()["data"]) == 5
    assert len(api.ka_literature()["data"]["authors"]) == 27
    assert api.ka_exam_format()["data"]["parts"][2]["points"] == 34


def test_subject_choice_survives_restart_and_export(app, tmp_home):
    from mathos.api import Api
    from mathos.app import Application
    from mathos.core.paths import AppPaths

    api = Api(app)
    api.create_profile("ნინო", 10)
    api.select_subject("georgian")
    api.save_settings({"ask_subject_on_start": False})
    exported = json.dumps(app.backups.export_data(), ensure_ascii=False)
    app.close()
    again = Application.build(AppPaths(resources=ROOT, user_data=tmp_home))
    assert (again.settings.subject, again.settings.ask_subject_on_start) == ("georgian", False)
    api2 = Api(again)
    api2.select_subject("math")
    assert api2.import_progress(exported)["ok"]
    assert again.settings_store.load().subject == "georgian"
    again.close()
