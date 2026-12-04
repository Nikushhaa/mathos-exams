"""Content validation — the safety net that keeps the library correct as it grows.

Checks
------
* required fields and Georgian text present
* every reference resolves (topics ↔ formulas ↔ related ↔ prerequisites ↔ categories)
* prerequisite graph has no cycles
* LaTeX strings are structurally sound (balanced braces, no stray ``$``)
* every worked example's ``check`` expressions evaluate to the stated value
  (the example answer is re-computed independently with SymPy)
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from mathos.content.models import ContentLibrary, Formula
from mathos.core.errors import AnswerParseError
from mathos.mathcore.answers import parse_expression, parse_rational, values_equal

import sympy as sp

REQUIRED_FORMULA_FIELDS = ("id", "name_ka", "category", "topics", "latex", "symbols",
                           "when_to_use_ka", "why_it_works_ka", "examples",
                           "common_mistakes", "related", "review")
EXAMPLE_LEVELS = ("simple", "medium", "hard")
_GEORGIAN = re.compile(r"[ა-ჿ]")
_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        lines = [f"{len(self.errors)} error(s), {len(self.warnings)} warning(s)"]
        lines += [f"  ERROR   {e}" for e in self.errors]
        lines += [f"  warning {w}" for w in self.warnings]
        return "\n".join(lines)


def latex_problems(latex: str) -> list[str]:
    problems = []
    depth = 0
    escaped = False
    for ch in latex:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                problems.append("unbalanced '}'")
                break
    if depth > 0:
        problems.append("unclosed '{'")
    if "$" in latex:
        problems.append("contains '$' (write LaTeX without math delimiters)")
    if latex.count("\\left") != latex.count("\\right"):
        problems.append("\\left/\\right mismatch")
    return problems


def _evaluate(text: str) -> sp.Expr:
    rational = parse_rational(text)
    if rational is not None:
        return sp.Rational(rational.numerator, rational.denominator)
    return parse_expression(text)


def _numerically_equal(a: sp.Expr, b: sp.Expr) -> bool:
    """Fallback for values SymPy does not simplify symbolically (e.g. log(8)/log(2) vs 3)."""
    try:
        diff = complex(sp.N(a - b, 40))
        scale = max(1.0, abs(complex(sp.N(b, 40))))
    except (TypeError, ValueError):
        return False
    return abs(diff) < 1e-25 * scale


class ContentValidator:
    """``deep=True`` also re-computes every worked example and verifies every formula
    (SymPy, a few seconds). The app runs the fast structural pass at start-up; the
    deep pass runs in ``python -m mathos --validate``, the test suite and the build."""

    def __init__(self, library: ContentLibrary, load_problems: list[str] | None = None, *, deep: bool = True) -> None:
        self.lib = library
        self.deep = deep
        self.report = ValidationReport(errors=list(load_problems or []))

    def validate(self) -> ValidationReport:
        self._check_curriculum()
        self._check_prerequisite_cycles()
        for formula in self.lib.formulas.values():
            self._check_formula(formula)
        return self.report

    # ------------------------------------------------------------- curriculum
    def _check_curriculum(self) -> None:
        err = self.report.errors.append
        for cat in self.lib.categories.values():
            if not _ID.match(cat.id):
                err(f"category '{cat.id}': id must be kebab-case")
            if not _GEORGIAN.search(cat.name_ka):
                err(f"category '{cat.id}': name_ka must be Georgian")
        for topic in self.lib.topics.values():
            where = f"topic '{topic.id}'"
            if not _ID.match(topic.id):
                err(f"{where}: id must be kebab-case")
            if not _GEORGIAN.search(topic.name_ka):
                err(f"{where}: name_ka must be Georgian")
            if not topic.summary_ka:
                self.report.warnings.append(f"{where}: missing summary_ka")
            if not 0 <= topic.exam_weight <= 3:
                err(f"{where}: exam_weight must be 0–3")
            for pre in topic.prerequisites:
                if pre not in self.lib.topics:
                    err(f"{where}: unknown prerequisite '{pre}'")
                if pre == topic.id:
                    err(f"{where}: is its own prerequisite")
            for f_id in topic.formulas:
                if f_id not in self.lib.formulas:
                    err(f"{where}: unknown formula '{f_id}'")

    def _check_prerequisite_cycles(self) -> None:
        WHITE, GREY, BLACK = 0, 1, 2
        color = {t: WHITE for t in self.lib.topics}

        def visit(node: str, path: list[str]) -> None:
            color[node] = GREY
            for nxt in self.lib.topics[node].prerequisites:
                if nxt not in color:
                    continue
                if color[nxt] == GREY:
                    cycle = path[path.index(nxt):] + [nxt] if nxt in path else [node, nxt]
                    self.report.errors.append("prerequisite cycle: " + " → ".join(cycle))
                elif color[nxt] == WHITE:
                    visit(nxt, path + [nxt])
            color[node] = BLACK

        for topic_id in self.lib.topics:
            if color[topic_id] == WHITE:
                visit(topic_id, [topic_id])

    # ---------------------------------------------------------------- formulas
    def _check_formula(self, f: Formula) -> None:
        where = f"formula '{f.id}' ({f.source_file})"
        err = self.report.errors.append
        raw = f.raw
        for key in REQUIRED_FORMULA_FIELDS:
            if key not in raw or raw[key] in (None, "", []):
                if key == "related":
                    continue  # an empty related list is allowed
                err(f"{where}: missing '{key}'")
        if not _ID.match(f.id):
            err(f"{where}: id must be kebab-case")
        if f.category_id not in self.lib.categories:
            err(f"{where}: unknown category '{f.category_id}'")
        for t in f.topics:
            if t not in self.lib.topics:
                err(f"{where}: unknown topic '{t}'")
        for r in f.related:
            if r not in self.lib.formulas:
                err(f"{where}: unknown related formula '{r}'")
            if r == f.id:
                err(f"{where}: relates to itself")
        for problem in latex_problems(f.latex):
            err(f"{where}: latex {problem}")
        for i, sym in enumerate(raw.get("symbols", [])):
            if not sym.get("symbol_latex") or not _GEORGIAN.search(sym.get("meaning_ka", "")):
                err(f"{where}: symbol #{i} needs symbol_latex and Georgian meaning_ka")

        examples = raw.get("examples", {})
        for level in EXAMPLE_LEVELS:
            ex = examples.get(level)
            if not ex:
                err(f"{where}: missing {level} example")
                continue
            self._check_example(where, level, ex)

        for i, mistake in enumerate(raw.get("common_mistakes", [])):
            if not _GEORGIAN.search(mistake.get("explanation_ka", "")):
                err(f"{where}: common_mistakes #{i} needs Georgian explanation_ka")
            if mistake.get("wrong_latex"):
                for problem in latex_problems(mistake["wrong_latex"]):
                    err(f"{where}: common_mistakes #{i} latex {problem}")

        if self.deep:
            self._check_formula_identities(where, raw.get("formula_checks") or [])
        elif not raw.get("formula_checks"):
            err(f"{where}: no 'formula_checks' — the formula itself must be machine-verified")

        review = raw.get("review") or {}
        if not review.get("answer_latex") or not review.get("prompt_ka"):
            err(f"{where}: review needs prompt_ka and answer_latex")

    def _check_formula_identities(self, where: str, checks: list) -> None:
        """Verify the formula itself: lhs and rhs must agree at several random points.

        This is an independent derivation of the card's formula (e.g. the quadratic
        formula substituted back into ax²+bx+c), so a typo in the formula is caught.
        """
        if not checks:
            self.report.errors.append(f"{where}: no 'formula_checks' — the formula itself must be machine-verified")
            return
        rng = random.Random(f"{where}")
        for c in checks:
            names = tuple(c.get("vars", {}))
            try:
                lhs = parse_expression(c["lhs"], names)
                rhs = parse_expression(c["rhs"], names)
            except (KeyError, AnswerParseError) as exc:
                self.report.errors.append(f"{where}: formula_check not parseable ({exc})")
                continue
            evaluated = 0
            for _ in range(6):
                point = {sp.Symbol(n): sp.Rational(rng.randint(int(lo * 10), int(hi * 10)), 10)
                         for n, (lo, hi) in c["vars"].items()}
                try:
                    diff = complex((lhs - rhs).subs(point).evalf(30))
                except (TypeError, ValueError, ZeroDivisionError):
                    continue
                evaluated += 1
                if abs(diff) > 1e-9:
                    self.report.errors.append(
                        f"{where}: FORMULA CHECK FAILED {c['lhs']} ≠ {c['rhs']} at "
                        + ", ".join(f"{k}={v}" for k, v in point.items()))
                    break
            else:
                if evaluated < 3:
                    self.report.errors.append(f"{where}: formula_check {c['lhs']} could not be evaluated")

    def _check_example(self, where: str, level: str, ex: dict) -> None:
        err = self.report.errors.append
        tag = f"{where} [{level}]"
        for key in ("statement_ka", "steps", "answer_latex", "why_this_formula_ka"):
            if not ex.get(key):
                err(f"{tag}: missing '{key}'")
        for i, step in enumerate(ex.get("steps", [])):
            if not step.get("text_ka"):
                err(f"{tag}: step #{i + 1} has no text_ka")
            if step.get("latex"):
                for problem in latex_problems(step["latex"]):
                    err(f"{tag}: step #{i + 1} latex {problem}")
        for problem in latex_problems(ex.get("answer_latex", "")):
            err(f"{tag}: answer_latex {problem}")

        checks = ex.get("check") or []
        if not checks:
            err(f"{tag}: no 'check' — every worked example must be machine-verified")
        if not self.deep:
            return
        for c in checks:
            try:
                left, right = _evaluate(c["expr"]), _evaluate(c["equals"])
            except (KeyError, AnswerParseError) as exc:
                err(f"{tag}: check {c!r} not evaluable ({exc})")
                continue
            if not (values_equal(left, right) or _numerically_equal(left, right)):
                err(f"{tag}: CHECK FAILED {c['expr']} = {sp.nsimplify(left)} ≠ {c['equals']}")


def validate_library(library: ContentLibrary, load_problems: list[str] | None = None, *,
                     deep: bool = True) -> ValidationReport:
    return ContentValidator(library, load_problems, deep=deep).validate()
