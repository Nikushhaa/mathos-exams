"""Phase 11: the built-in calculator.

Uses the same safe parser as answer checking (no ``eval``): numbers, + − · / ^,
brackets, √, π, e, sin/cos/tg/ctg (degrees or radians), arcsin/arccos/arctg,
log/ln/lg, |x|, factorial. Returns the exact result (when SymPy can keep it
exact — √2, π/3, 3/4 …) and a decimal approximation with the Georgian comma.
"""

from __future__ import annotations

import re
from typing import Any

import sympy as sp

from mathos.core.errors import AnswerParseError
from mathos.mathcore.answers import normalize_text, parse_expression

MAX_LEN = 200
_DEG = sp.pi / 180
DEGREE_FUNCTIONS = {
    "sin": lambda x: sp.sin(x * _DEG), "cos": lambda x: sp.cos(x * _DEG),
    "tan": lambda x: sp.tan(x * _DEG), "tg": lambda x: sp.tan(x * _DEG),
    "cot": lambda x: sp.cot(x * _DEG), "ctg": lambda x: sp.cot(x * _DEG),
    "asin": lambda x: sp.asin(x) / _DEG, "arcsin": lambda x: sp.asin(x) / _DEG,
    "acos": lambda x: sp.acos(x) / _DEG, "arccos": lambda x: sp.acos(x) / _DEG,
    "atan": lambda x: sp.atan(x) / _DEG, "arctg": lambda x: sp.atan(x) / _DEG, "arctan": lambda x: sp.atan(x) / _DEG,
}
_FACTORIAL = re.compile(r"(\d+)\s*!")
_LOG_BASE = re.compile(r"log_?(\d+(?:[.,]\d+)?)\s*\(([^()]*)\)")


def _prepare(text: str) -> str:
    """Calculator-only notations: 5! and log_2(8) / log2(8)."""
    text = _FACTORIAL.sub(r"factorial(\1)", text)
    return _LOG_BASE.sub(r"(ln(\2)/ln(\1))", text)


def decimal_ka(value: sp.Expr, digits: int = 10) -> str:
    v = sp.N(value, digits + 5)
    if v.is_real is False or v.has(sp.I):
        raise AnswerParseError("complex", message_ka="შედეგი კომპლექსური რიცხვია — სასკოლო კურსში ასეთი გამოსახულება არ განიხილება.")
    f = float(v)
    if f != f or f in (float("inf"), float("-inf")):
        raise AnswerParseError("undefined", message_ka="გამოსახულებას მნიშვნელობა არ აქვს (მაგ. ნულზე გაყოფა).")
    if abs(f) >= 1e15 or (0 < abs(f) < 1e-9):
        text = f"{f:.{digits}g}"
    else:
        text = f"{f:.{digits}f}".rstrip("0").rstrip(".")
        if text in ("-0", ""):
            text = "0"
    return text.replace(".", ",")


def calculate(expression: Any, angle_mode: str = "deg") -> dict[str, Any]:
    text = str(expression or "").strip()
    if not text:
        raise AnswerParseError("empty", message_ka="ჩაწერე გამოსახულება.")
    if len(text) > MAX_LEN:
        raise AnswerParseError("too long", message_ka="გამოსახულება ძალიან გრძელია.")
    if angle_mode not in ("deg", "rad"):
        angle_mode = "deg"
    prepared = _prepare(normalize_text(text))
    expr = parse_expression(prepared, variables=(), functions=DEGREE_FUNCTIONS if angle_mode == "deg" else None)
    if expr.free_symbols:
        raise AnswerParseError("symbols", message_ka="კალკულატორი მხოლოდ რიცხვით გამოსახულებებს ითვლის.")
    if expr.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
        raise AnswerParseError("undefined", message_ka="გამოსახულებას მნიშვნელობა არ აქვს (მაგ. ნულზე გაყოფა).")
    exact = sp.nsimplify(sp.simplify(expr)) if expr.is_number else expr
    approx = decimal_ka(exact)
    exact_latex = sp.latex(exact)
    unevaluated = exact.has(sp.sin, sp.cos, sp.tan, sp.cot, sp.log, sp.asin, sp.acos, sp.atan, sp.exp)
    is_exact_interesting = not (exact.is_Integer or exact.is_Float or unevaluated)
    return {
        "input": text, "angle_mode": angle_mode,
        "exact_latex": exact_latex if is_exact_interesting and len(exact_latex) < 120 else None,
        "decimal": approx,
    }
