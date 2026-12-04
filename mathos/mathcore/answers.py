"""Answer parsing and mathematical equivalence.

Goal: a student's answer is judged by its *value*, not its spelling.

    1/2  ≡  0.5  ≡  0,5  ≡  2/4  ≡  50/100
    5/4  ≡  1 1/4  ≡  1.25
    2√3  ≡  2*sqrt(3)  ≡  sqrt(12)
    {2, 3} for roots: "2; 3" ≡ "3, 2"

Design rules
------------
* Rational numbers are parsed into ``fractions.Fraction`` — exact, no float error.
* Anything else (roots, π, variables) goes through a *whitelisted tokenizer* and
  then SymPy. Unknown identifiers or characters are rejected before SymPy sees
  the text, so student input can never execute code.
* Separators inside list answers: ``;`` or a comma followed by a space.
  A comma *without* a space is the Georgian decimal comma (``0,5``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Literal

import sympy as sp

from mathos.core.errors import AnswerParseError

AnswerKind = Literal["number", "expression", "set", "tuple", "choice"]

# --------------------------------------------------------------------------- normalisation

_UNICODE_MAP = str.maketrans(
    {
        "−": "-", "–": "-", "—": "-",
        "×": "*", "·": "*", "⋅": "*",
        "÷": "/", "⁄": "/", "∕": "/",
        "²": "^2", "³": "^3",
        "π": "pi",
        "√": "√",
    }
)


def normalize_text(text: str) -> str:
    text = text.strip().translate(_UNICODE_MAP)
    text = re.sub(r"\s+", " ", text)
    return text


# --------------------------------------------------------------------------- rationals

_INT = r"[+-]?\d+"
_DEC = r"[+-]?(?:\d+[.,]\d+|\d+[.,]|[.,]\d+)"
_FRAC = r"[+-]?\d+\s*/\s*[+-]?\d+"
_MIXED = r"([+-]?)(\d+)\s+(\d+)\s*/\s*(\d+)"


def parse_rational(text: str) -> Fraction | None:
    """Parse integer, decimal (dot or comma), fraction, mixed number or percent.

    Returns ``None`` if the text is not a plain rational literal.
    Raises :class:`AnswerParseError` for a zero denominator.
    """
    s = normalize_text(text)
    if not s:
        return None
    percent = s.endswith("%")
    if percent:
        s = s[:-1].strip()

    value: Fraction | None = None
    if re.fullmatch(_INT, s):
        value = Fraction(int(s))
    elif re.fullmatch(_DEC, s):
        value = Fraction(s.replace(",", "."))
    elif re.fullmatch(_FRAC, s):
        num, den = (int(part) for part in s.replace(" ", "").split("/"))
        if den == 0:
            raise AnswerParseError("zero denominator", message_ka="მნიშვნელი არ შეიძლება იყოს 0.")
        value = Fraction(num, den)
    else:
        mixed = re.fullmatch(_MIXED, s)
        if mixed:
            sign, whole, num, den = mixed.groups()
            if int(den) == 0:
                raise AnswerParseError("zero denominator", message_ka="მნიშვნელი არ შეიძლება იყოს 0.")
            value = Fraction(int(whole)) + Fraction(int(num), int(den))
            if sign == "-":
                value = -value

    if value is None:
        return None
    return value / 100 if percent else value


# --------------------------------------------------------------------------- safe expressions

_FUNCTIONS = {
    "sqrt": sp.sqrt,
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "tg": sp.tan,
    "cot": sp.cot, "ctg": sp.cot,
    "log": sp.log, "ln": sp.log, "lg": lambda x: sp.log(x, 10),
    "abs": sp.Abs,
    "factorial": sp.factorial,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "arcsin": sp.asin, "arccos": sp.acos, "arctg": sp.atan, "arctan": sp.atan,
    "exp": sp.exp,
}
_CONSTANTS = {"pi": sp.pi}
_DEFAULT_VARIABLES = ("x", "y", "z", "a", "b", "c", "n", "m", "k", "t")

_TOKEN = re.compile(
    r"\s*(?:(?P<num>\d+(?:[.,]\d+)?|[.,]\d+)|(?P<name>[A-Za-z]+)|(?P<root>√)|(?P<op>\*\*|[-+*/^()]))"
)


def _tokenize(text: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    text = text.rstrip()
    while pos < len(text):
        match = _TOKEN.match(text, pos)
        if not match or match.end() == pos:
            raise AnswerParseError(
                f"unexpected character at {pos}: {text[pos]!r}",
                message_ka=f"პასუხში გაუგებარი სიმბოლოა: «{text[pos]}»",
            )
        kind = match.lastgroup or ""
        tokens.append((kind, match.group(kind)))
        pos = match.end()
    return tokens


def parse_expression(text: str, variables: tuple[str, ...] = _DEFAULT_VARIABLES,
                     functions: dict[str, Any] | None = None) -> sp.Expr:
    """Parse a student's algebraic/numeric expression safely into SymPy.

    Supports implicit multiplication (``2x``, ``2√3``, ``3(x+1)``, ``2pi``),
    ``^`` for powers, ``√`` (binding to the next number, name or bracket).
    """
    s = normalize_text(text)
    if not s:
        raise AnswerParseError("empty", message_ka="პასუხი ცარიელია.")

    symbols = {name: sp.Symbol(name) for name in variables}
    funcs = {**_FUNCTIONS, **(functions or {})}
    allowed = set(funcs) | set(_CONSTANTS) | set(symbols)

    out: list[str] = []
    prev: str | None = None  # kind of previous emitted token: 'value' | 'op' | 'func' | 'open'
    tokens = _tokenize(s)
    i = 0
    while i < len(tokens):
        kind, tok = tokens[i]
        if (kind == "name" and len(tok) > 1 and tok not in allowed and tok.lower() not in allowed
                and all(ch in symbols for ch in tok)):
            # "xy" / "ab" → product of single-letter variables
            tokens[i : i + 1] = [("name", ch) for ch in tok]
            continue
        starts_value = kind in ("num", "name", "root") or tok == "("
        if starts_value and prev == "value":
            out.append("*")  # implicit multiplication
        if kind == "num":
            out.append(tok.replace(",", "."))
            prev = "value"
        elif kind == "name":
            name = tok.lower() if tok.lower() in funcs or tok.lower() in _CONSTANTS else tok
            if name not in allowed:
                raise AnswerParseError(
                    f"unknown identifier {tok!r}", message_ka=f"უცნობი აღნიშვნა: «{tok}»"
                )
            if name in funcs:
                out.append(name)
                prev = "func"
                # allow "sin30" / "sqrt 2" without brackets: wrap the next atom
                if i + 1 < len(tokens) and tokens[i + 1][1] != "(":
                    atom, i = _take_atom(tokens, i + 1)
                    out.append(f"({atom})")
                    prev = "value"
                    continue
            else:
                out.append(name)
                prev = "value"
        elif kind == "root":
            atom, i = _take_atom(tokens, i + 1)
            out.append(f"sqrt({atom})")
            prev = "value"
            continue
        else:  # operator
            if tok == "(":
                out.append("(")
                prev = "open"
            elif tok == ")":
                out.append(")")
                prev = "value"
            else:
                out.append("**" if tok in ("^", "**") else tok)
                prev = "op"
        i += 1

    expr_text = "".join(out)
    namespace = {**funcs, **_CONSTANTS, **symbols, "Integer": sp.Integer, "Float": sp.Float,
                 "Rational": sp.Rational, "Symbol": sp.Symbol}
    try:
        expr = sp.sympify(expr_text, locals=namespace, rational=True, evaluate=True)
    except (sp.SympifyError, SyntaxError, TypeError, ZeroDivisionError) as exc:
        raise AnswerParseError(str(exc), message_ka="პასუხი ვერ წავიკითხე. შეამოწმე ჩანაწერი.") from exc
    if expr.has(sp.zoo, sp.nan):
        raise AnswerParseError("undefined value", message_ka="გამოსახულებას აზრი არ აქვს (მაგ. 0-ზე გაყოფა).")
    return expr


def _take_atom(tokens: list[tuple[str, str]], i: int) -> tuple[str, int]:
    """Return the source text of the atom starting at ``tokens[i]`` and the next index."""
    if i >= len(tokens):
        raise AnswerParseError("dangling operator", message_ka="ჩანაწერი დაუსრულებელია.")
    kind, tok = tokens[i]
    if tok == "(":
        depth, j = 0, i
        while j < len(tokens):
            if tokens[j][1] == "(":
                depth += 1
            elif tokens[j][1] == ")":
                depth -= 1
                if depth == 0:
                    inner = "".join(t for _, t in tokens[i + 1 : j])
                    return f"({_to_python(inner)})", j + 1
            j += 1
        raise AnswerParseError("unbalanced", message_ka="ფრჩხილები დაუბალანსებელია.")
    if kind in ("num", "name"):
        return (tok.replace(",", ".") if kind == "num" else tok), i + 1
    raise AnswerParseError("bad root/function argument", message_ka="ფესვის ან ფუნქციის არგუმენტი გაუგებარია.")


def _to_python(inner: str) -> str:
    # The inner text is re-parsed by the same tokenizer for safety.
    return str(parse_expression(inner)) if inner.strip() else ""


# --------------------------------------------------------------------------- checking

@dataclass(frozen=True)
class AnswerSpec:
    """The expected answer of a problem, as stored in content/generators."""

    kind: AnswerKind
    value: str                      # canonical text, e.g. "5/4", "2*sqrt(3)", "2; 3", "b"
    tolerance: float | None = None  # absolute tolerance for decimal approximations
    variables: tuple[str, ...] = _DEFAULT_VARIABLES
    choices: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class CheckResult:
    correct: bool
    understood: bool               # False → we could not parse the input (not counted as wrong)
    message_ka: str | None = None
    normalized: str | None = None  # how we read the student's answer (shown back as feedback)


_CHOICE_ALIASES = {"ა": "a", "ბ": "b", "გ": "c", "დ": "d", "ე": "e"}


def _to_sympy(text: str, variables: tuple[str, ...]) -> sp.Expr:
    rational = parse_rational(text)
    if rational is not None:
        return sp.Rational(rational.numerator, rational.denominator)
    return parse_expression(text, variables)


def values_equal(a: sp.Expr, b: sp.Expr, tolerance: float | None = None) -> bool:
    diff = sp.simplify(a - b)
    if diff == 0:
        return True
    if diff.free_symbols:
        # Fallback: compare numerically at several random-ish points.
        syms = sorted(diff.free_symbols, key=str)
        points = [1.37, -2.11, 0.53, 3.7]
        try:
            return all(abs(complex(diff.subs({s: p + k for k, s in enumerate(syms)}).evalf())) < 1e-9
                       for p in points)
        except (TypeError, ValueError):
            return False
    if tolerance is not None:
        try:
            return abs(float(diff.evalf())) <= tolerance
        except (TypeError, ValueError):
            return False
    return False


_ASSIGNMENT = re.compile(r"^\s*[A-Za-z\u10D0-\u10FF][A-Za-z0-9_\u10D0-\u10FF]*\s*=\s*(.+)$")


def strip_assignment(text: str) -> str:
    """'x = 6' → '6', 'x1=2' → '2' (students often write the variable name)."""
    match = _ASSIGNMENT.match(text)
    return match.group(1) if match else text


def split_list(text: str) -> list[str]:
    s = normalize_text(text).strip("{}[]() ")
    parts = re.split(r";|,\s+|\s+და\s+", s)
    return [strip_assignment(p).strip() for p in parts if p.strip()]


def check_answer(spec: AnswerSpec, user_text: str) -> CheckResult:
    if user_text is None or not str(user_text).strip():
        return CheckResult(False, False, "ჩაწერე პასუხი.")
    text = str(user_text)
    try:
        if spec.kind == "choice":
            given = normalize_text(text).lower()
            given = _CHOICE_ALIASES.get(given, given)
            return CheckResult(given == spec.value.lower(), True, normalized=given)

        if spec.kind == "tuple":
            expected = [_to_sympy(p, spec.variables) for p in split_list(spec.value)]
            given = [_to_sympy(p, spec.variables) for p in split_list(text)]
            shown = "; ".join(map(str, given))
            if len(given) != len(expected):
                return CheckResult(False, True, f"მოსალოდნელია {len(expected)} მნიშვნელობა (რიგით), შენ ჩაწერე {len(given)}.",
                                   normalized=shown)
            ok = all(values_equal(g, e, spec.tolerance) for g, e in zip(given, expected))
            return CheckResult(ok, True, normalized=shown)

        if spec.kind == "set":
            expected = [_to_sympy(p, spec.variables) for p in split_list(spec.value)]
            given = [_to_sympy(p, spec.variables) for p in split_list(text)]
            if len(given) != len(expected):
                return CheckResult(False, True, f"მოსალოდნელია {len(expected)} მნიშვნელობა, შენ ჩაწერე {len(given)}.",
                                   normalized="; ".join(map(str, given)))
            remaining = list(expected)
            for g in given:
                match = next((e for e in remaining if values_equal(g, e, spec.tolerance)), None)
                if match is None:
                    return CheckResult(False, True, normalized="; ".join(map(str, given)))
                remaining.remove(match)
            return CheckResult(True, True, normalized="; ".join(map(str, given)))

        expected = _to_sympy(spec.value, spec.variables)
        given = _to_sympy(strip_assignment(normalize_text(text)), spec.variables)
        if spec.kind == "number" and given.free_symbols:
            return CheckResult(False, True, "პასუხი რიცხვი უნდა იყოს.", normalized=str(given))
        return CheckResult(values_equal(given, expected, spec.tolerance), True, normalized=str(given))
    except AnswerParseError as exc:
        return CheckResult(False, False, exc.message_ka)


# --------------------------------------------------------------------------- display helpers

def preview_latex(text: str, kind: AnswerKind = "number") -> str | None:
    """How MathOS reads the student's input, as LaTeX (shown live under the answer box)."""
    if not text or not str(text).strip():
        return None
    try:
        if kind == "choice":
            return None
        parts = split_list(text) if kind in ("set", "tuple") else [strip_assignment(normalize_text(text))]
        rendered = []
        for part in parts:
            rational = parse_rational(part)
            if rational is not None:
                rendered.append(fraction_latex(rational))
            else:
                rendered.append(sp.latex(parse_expression(part)))
        return r";\; ".join(rendered)
    except AnswerParseError:
        return None

def fraction_latex(value: Fraction, *, mixed: bool = False) -> str:
    """LaTeX for a rational: ``\\frac{5}{4}`` or, with ``mixed``, ``1\\tfrac{1}{4}``."""
    if value.denominator == 1:
        return str(value.numerator)
    sign = "-" if value < 0 else ""
    num, den = abs(value.numerator), value.denominator
    if mixed and num > den:
        whole, rest = divmod(num, den)
        return f"{sign}{whole}\\tfrac{{{rest}}}{{{den}}}"
    return f"{sign}\\frac{{{num}}}{{{den}}}"
