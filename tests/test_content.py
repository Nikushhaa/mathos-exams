import json
import shutil

import pytest

from mathos.content import ContentLoader, SearchIndex, validate_library
from mathos.content.validator import latex_problems

from conftest import ROOT


@pytest.fixture(scope="module")
def library():
    loader = ContentLoader(ROOT / "content")
    lib = loader.load()
    return lib, loader.problems


def test_shipped_content_is_valid(library):
    lib, problems = library
    report = validate_library(lib, problems)
    assert report.ok, report.summary()


def test_curriculum_covers_required_spec_topics(library):
    lib, _ = library
    required = {
        "fractions", "ratios", "proportions", "percentages", "powers", "roots", "factoring",
        "linear-equations", "quadratic-equations", "systems-of-equations", "inequalities",
        "systems-of-inequalities", "absolute-value", "arithmetic-progression", "geometric-progression",
        "linear-function", "quadratic-function", "function-graphs", "exponential", "logarithms",
        "angles", "parallel-lines", "triangles", "pythagorean-theorem", "similar-triangles",
        "congruent-triangles", "triangle-elements", "perimeter-area", "trapezoid", "circle",
        "arcs-sectors", "chords-tangents", "prisms", "cylinders", "pyramids", "cones", "spheres",
        "degrees-radians", "trig-values", "trig-identities", "trig-equations", "trig-inequalities",
        "law-of-sines", "law-of-cosines", "trig-graphs", "distance-midpoint", "slope-line-equation",
        "circle-equation", "probability", "combinatorics", "statistics",
    }
    assert required <= set(lib.topics), required - set(lib.topics)


def test_every_formula_has_three_verified_examples(library):
    lib, _ = library
    for f in lib.formulas.values():
        for level in ("simple", "medium", "hard"):
            assert f.raw["examples"][level]["check"], f"{f.id}/{level}"


def _copy_content(tmp_path):
    dst = tmp_path / "content"
    shutil.copytree(ROOT / "content", dst)
    return dst


def test_validator_catches_wrong_example_answer(tmp_path):
    content = _copy_content(tmp_path)
    path = content / "formulas" / "geometry" / "triangle-area.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["examples"]["simple"]["check"] = [{"expr": "1/2*8*5", "equals": "40"}]  # deliberately wrong
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    loader = ContentLoader(content)
    report = validate_library(loader.load(), loader.problems)
    assert any("CHECK FAILED" in e for e in report.errors)


def test_validator_catches_broken_references_and_cycles(tmp_path):
    content = _copy_content(tmp_path)
    cur_path = content / "curriculum.json"
    cur = json.loads(cur_path.read_text(encoding="utf-8"))
    topics = cur["categories"][0]["topics"]
    topics[0]["prerequisites"] = ["fractions"]          # arithmetic → fractions → divisibility → arithmetic
    topics[1]["formulas"] = ["does-not-exist"]
    cur_path.write_text(json.dumps(cur, ensure_ascii=False), encoding="utf-8")
    loader = ContentLoader(content)
    report = validate_library(loader.load(), loader.problems)
    assert any("cycle" in e for e in report.errors)
    assert any("does-not-exist" in e for e in report.errors)


def test_validator_catches_duplicate_ids_and_bad_json(tmp_path):
    content = _copy_content(tmp_path)
    src = content / "formulas" / "geometry" / "triangle-area.json"
    shutil.copy(src, content / "formulas" / "algebra" / "triangle-area.json")
    (content / "formulas" / "algebra" / "broken.json").write_text("{not json", encoding="utf-8")
    loader = ContentLoader(content)
    report = validate_library(loader.load(), loader.problems)
    assert any("duplicate formula id" in e for e in report.errors)
    assert any("invalid JSON" in e for e in report.errors)


@pytest.mark.parametrize("latex, ok", [
    (r"\frac{1}{2}", True), (r"\frac{1}{2", False), (r"a}", False), ("$x$", False), (r"\{a\}", True),
])
def test_latex_problems(latex, ok):
    assert (latex_problems(latex) == []) is ok


@pytest.mark.parametrize("query, expected_first", [
    ("პითაგორას თეორემა", "pythagorean-theorem"),
    ("სამკუთხედის ფართობი", "triangle-area"),
    ("კვადრატული განტოლება", "quadratic-formula"),
    ("sin 30", "trig-values"),
    ("a^2+b^2", "pythagorean-theorem"),
    ("a²+b²=c²", "pythagorean-theorem"),
    ("დისკრიმინანტი", "quadratic-equations"),
    ("პროცენტი", "percent-of-number"),
])
def test_search_examples_from_spec(library, query, expected_first):
    lib, _ = library
    results = SearchIndex(lib).search(query)
    assert results and results[0]["id"] == expected_first, [r["id"] for r in results[:5]]


def test_search_handles_georgian_case_endings(library):
    lib, _ = library
    ids = [r["id"] for r in SearchIndex(lib).search("ჰიპოტენუზის")]
    assert "pythagorean-theorem" in ids


def test_search_empty_and_nonsense(library):
    lib, _ = library
    index = SearchIndex(lib)
    assert index.search("") == []
    assert index.search("zzzzqqq") == []


@pytest.mark.parametrize("formula_file, lhs, rhs", [
    ("algebra/quadratic-formula.json",
     "a*((-b + sqrt(b^2 - 4*a*c))/(a))^2 + b*((-b + sqrt(b^2 - 4*a*c))/(a)) + c", "0"),   # forgot the 2 in 2a
    ("numbers/fraction-addition.json", "a/b + c/d", "(a + c)/(b + d)"),                # the classic misconception
    ("trigonometry/trig-pythagorean-identity.json", "sin(x) + cos(x)", "1"),
])
def test_validator_catches_wrong_formula(tmp_path, formula_file, lhs, rhs):
    content = _copy_content(tmp_path)
    path = content / "formulas" / formula_file
    data = json.loads(path.read_text(encoding="utf-8"))
    data["formula_checks"][0]["lhs"], data["formula_checks"][0]["rhs"] = lhs, rhs
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    loader = ContentLoader(content)
    report = validate_library(loader.load(), loader.problems)
    assert any("FORMULA CHECK FAILED" in e for e in report.errors), report.summary()


def test_every_formula_has_identity_checks(library):
    lib, _ = library
    for f in lib.formulas.values():
        assert f.raw.get("formula_checks"), f.id
