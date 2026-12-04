from fractions import Fraction

import pytest

from mathos.mathcore.answers import AnswerSpec, check_answer, fraction_latex, parse_expression, parse_rational
from mathos.core.errors import AnswerParseError


@pytest.mark.parametrize("text, expected", [
    ("5", Fraction(5)), ("-7", Fraction(-7)), ("+3", Fraction(3)),
    ("0.5", Fraction(1, 2)), ("0,5", Fraction(1, 2)), (".25", Fraction(1, 4)), ("-1,25", Fraction(-5, 4)),
    ("3/4", Fraction(3, 4)), ("-3/4", Fraction(-3, 4)), ("6 / 8", Fraction(3, 4)), ("3/-4", Fraction(-3, 4)),
    ("1 1/4", Fraction(5, 4)), ("-2 1/2", Fraction(-5, 2)),
    ("50%", Fraction(1, 2)), ("12,5%", Fraction(1, 8)),
    ("−3", Fraction(-3)),  # unicode minus
    ("x", None), ("√2", None), ("", None),
])
def test_parse_rational(text, expected):
    assert parse_rational(text) == expected


def test_zero_denominator_rejected():
    with pytest.raises(AnswerParseError):
        parse_rational("1/0")


@pytest.mark.parametrize("expected, given", [
    ("1/2", "0.5"), ("1/2", "0,5"), ("1/2", "2/4"), ("1/2", "50/100"), ("1/2", "50%"),
    ("5/4", "1 1/4"), ("5/4", "1.25"), ("-3", "−3"),
    ("2*sqrt(3)", "2√3"), ("2*sqrt(3)", "√12"), ("2*sqrt(3)", "sqrt(12)"),
    ("sqrt(2)/2", "1/√2"), ("3", "√(4+5)"), ("pi/6", "π/6"), ("9*pi", "9π"),
    ("1/2", "sin(pi/6)"), ("2^10", "1024"),
])
def test_equivalent_numbers_accepted(expected, given):
    result = check_answer(AnswerSpec("number", expected), given)
    assert result.understood and result.correct, (expected, given, result)


@pytest.mark.parametrize("expected, given", [
    ("5/4", "4/6"),        # classic misconception: add tops and bottoms
    ("1/3", "0.33"),       # rounded without tolerance
    ("2*sqrt(3)", "3.46"),
    ("12", "-12"),
])
def test_wrong_numbers_rejected(expected, given):
    result = check_answer(AnswerSpec("number", expected), given)
    assert result.understood and not result.correct


def test_tolerance_allows_rounding():
    spec = AnswerSpec("number", "1/3", tolerance=0.005)
    assert check_answer(spec, "0.33").correct
    assert not check_answer(spec, "0.32").correct


@pytest.mark.parametrize("expected, given", [
    ("x^2+2x+1", "(x+1)^2"), ("2xy", "2yx"), ("x^2-y^2", "(x-y)(x+y)"),
    ("3(x+2)", "3x+6"), ("a^2*a^3", "a^5"),
])
def test_equivalent_expressions(expected, given):
    assert check_answer(AnswerSpec("expression", expected), given).correct


def test_expression_not_equivalent():
    assert not check_answer(AnswerSpec("expression", "(x+1)^2"), "x^2+1").correct


def test_sets_are_order_insensitive_and_count_checked():
    spec = AnswerSpec("set", "2; 3")
    assert check_answer(spec, "3; 2").correct
    assert check_answer(spec, "3, 2").correct
    assert check_answer(spec, "2 და 3").correct
    assert not check_answer(spec, "2").correct
    assert not check_answer(spec, "2; 2").correct
    assert check_answer(AnswerSpec("set", "1/2; -2"), "-2; 0,5").correct  # decimal comma inside set


def test_choice_accepts_georgian_letters():
    spec = AnswerSpec("choice", "b")
    assert check_answer(spec, "B").correct
    assert check_answer(spec, "ბ").correct
    assert not check_answer(spec, "ა").correct


@pytest.mark.parametrize("bad", ["import os", "__import__('os')", "x.__class__", "lambda: 1", "1;2", "eval(1)", "2 ++"])
def test_malicious_or_garbage_input_never_executes(bad):
    result = check_answer(AnswerSpec("number", "1"), bad)
    assert not result.correct


def test_number_answer_must_not_contain_variables():
    result = check_answer(AnswerSpec("number", "6"), "x")
    assert not result.correct and result.message_ka


def test_empty_answer_is_not_counted():
    result = check_answer(AnswerSpec("number", "6"), "  ")
    assert not result.understood


def test_parse_expression_implicit_multiplication():
    import sympy as sp
    x = sp.Symbol("x")
    assert sp.simplify(parse_expression("2x(x+1)") - (2 * x * (x + 1))) == 0


@pytest.mark.parametrize("value, mixed, latex", [
    (Fraction(5, 4), False, r"\frac{5}{4}"),
    (Fraction(5, 4), True, r"1\tfrac{1}{4}"),
    (Fraction(-3, 4), False, r"-\frac{3}{4}"),
    (Fraction(6, 3), False, "2"),
])
def test_fraction_latex(value, mixed, latex):
    assert fraction_latex(value, mixed=mixed) == latex
