"""Phase 6: misconception diagnosis and the national-exam write-up."""

import re

import pytest
import sympy as sp

from mathos.generators import all_generators, get
from mathos.generators.explain import candidates, diagnose, writeup

GEN_IDS = sorted(all_generators())
GEORGIAN = re.compile(r"[ა-ჿ]")


@pytest.mark.parametrize("gid", GEN_IDS)
def test_writeup_complete_for_every_problem(gid):
    g = get(gid)
    for d in range(1, 7):
        for seed in range(4):
            p = g.generate(seed, d)
            w = writeup(p)
            assert w["given"] and all(x["text_ka"] or x["latex"] for x in w["given"]), (gid, d, seed)
            assert w["find_ka"].strip(), (gid, d)
            assert w["solution"], (gid, d)
            assert not any(s["text_ka"].startswith("პასუხი") for s in w["solution"])
            assert w["answer_latex"] == p.answer_latex
            assert w["formula"] is not None


@pytest.mark.parametrize("gid", GEN_IDS)
def test_correct_answer_is_never_diagnosed(gid):
    g = get(gid)
    for d in range(1, 7):
        p = g.generate(1, d)
        assert diagnose(p, p.answer.value) is None


@pytest.mark.parametrize("gid", GEN_IDS)
def test_specific_misconceptions_are_recognised_and_wrong(gid):
    g = get(gid)
    for d in range(1, 7):
        for seed in range(6):
            p = g.generate(seed, d)
            if p.answer.kind != "number":
                continue
            correct = sp.sympify(p.answer.value)
            for value, diag in candidates(p):
                if abs(complex(sp.N(value - correct))) < 1e-9:
                    continue                      # coincides with the right answer → never offered
                got = diagnose(p, str(sp.nsimplify(value)))
                assert got is not None and got.id == diag.id, (gid, d, seed, value, got)
                assert GEORGIAN.search(diag.explanation_ka)


def test_sign_error_detected_for_numeric_answers():
    hits = 0
    for gid in GEN_IDS:
        for d in (2, 4):
            p = get(gid).generate(5, d)
            if p.answer.kind != "number":
                continue
            ans = sp.sympify(p.answer.value)
            if ans == 0:
                continue
            got = diagnose(p, str(-ans))
            assert got is not None, (gid, d, ans)
            hits += 1
    assert hits > 50


def test_generic_patterns():
    p = get("circle-measures").generate(3, 2)                 # S = πR²
    ans = sp.sympify(p.answer.value)
    assert diagnose(p, str(ans / sp.pi)).id == "pi-missing"
    p = get("triangle-area").generate(2, 1)                  # ½ a h
    ans = sp.sympify(p.answer.value)
    assert diagnose(p, str(2 * ans)).id == "double"
    p = get("pythagoras").generate(4, 3)                     # irrational hypotenuse
    ans = sp.sympify(p.answer.value)
    assert diagnose(p, str(ans ** 2)).id == "root-not-taken"
    p = get("parallel-lines").generate(1, 3)                 # co-interior
    ans = sp.sympify(p.answer.value)
    assert diagnose(p, str(180 - ans)).id == "supplementary"


def test_set_and_tuple_patterns():
    p = get("quadratic-equation").generate(2, 2)
    roots = p.answer.value.split(";")
    assert diagnose(p, roots[0]).id == "lost-root"
    assert diagnose(p, f"{roots[0]}; {roots[1]}; 100").id == "extra-root"
    neg = "; ".join(str(-sp.sympify(r)) for r in roots)
    if set(map(sp.sympify, neg.split(";"))) != set(map(sp.sympify, roots)):
        assert diagnose(p, neg).id == "roots-sign"
    p = get("linear-system").generate(3, 2)
    x, y = p.answer.value.split(";")
    if sp.sympify(x) != sp.sympify(y):
        assert diagnose(p, f"{y}; {x}").id == "tuple-swapped"


def test_specific_examples():
    p = get("motion-problem").generate(1, 5)                 # average speed
    v1, v2 = p.data["v1"], p.data["v2"]
    assert diagnose(p, str(sp.Rational(v1 + v2, 2))).id == "avg-speed-mean"
    p = get("work-problem").generate(1, 2)
    a, b = p.data["a"], p.data["b"]
    assert diagnose(p, str(a + b)).id == "work-add-times"
    p = get("gcd-lcm").generate(1, 1)
    other = sp.ilcm(*p.data["nums"]) if p.data["kind"] == "gcd" else sp.gcd_list(p.data["nums"])
    assert diagnose(p, str(other)).id == "gcd-lcm-swap"


def test_unreadable_or_random_answers_get_no_false_diagnosis():
    p = get("linear-equation").generate(7, 3)
    assert diagnose(p, "abc") is None
    assert diagnose(p, "") is None
