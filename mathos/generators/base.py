"""Exercise-generator framework (ARCHITECTURE.md §7).

Every generator:

1. **builds backwards** — chooses the answer first and constructs the problem
   around it, so numbers are clean and the problem always has a solution;
2. writes a **step-by-step Georgian solution** and **three progressive hints**;
3. has an **independent ``verify``** — a second computation (usually SymPy:
   substitution into the equation, ``solve``, coordinates…) that must agree
   with the stored answer. A problem that fails verification is discarded; if
   20 attempts in a row fail, the generator is broken and raises.

``(generator_id, seed, difficulty)`` fully determines a problem, so mistakes
and exam reports can re-create exactly what the student saw.
"""

from __future__ import annotations

import random
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, ClassVar

import sympy as sp

from mathos.mathcore.answers import AnswerSpec, check_answer, fraction_latex

DIFFICULTY_NAMES_KA = {
    1: "ძალიან მარტივი", 2: "მარტივი", 3: "საშუალო",
    4: "რთული", 5: "ძალიან რთული", 6: "ეროვნული გამოცდის გამოწვევა",
}

ANSWER_HINTS_KA = {
    "integer": "ჩაწერე მთელი რიცხვი.",
    "number": "ჩაწერე რიცხვი: მთელი, წილადი (3/4) ან ათწილადი (0,75).",
    "fraction": "ჩაწერე წილადი, მაგ. 5/4, 1 1/4 ან 1,25.",
    "root": "ფესვი ჩაწერე ასე: 2√3 ან 2sqrt(3).",
    "pi": "π ჩაწერე ასე: 9π ან 9pi.",
    "set": "ჩაწერე ყველა მნიშვნელობა, გამოყავი წერტილ-მძიმით: 2; 3",
    "tuple": "ჩაწერე მნიშვნელობები რიგით, წერტილ-მძიმით: x; y",
    "expression": "ჩაწერე გამოსახულება, მაგ. x^2 + 6x + 9.",
    "degrees": "ჩაწერე გრადუსების რიცხვი (° ნიშნის გარეშე).",
    "choice": "აირჩიე ერთ-ერთი ვარიანტი.",
}


class VerificationError(AssertionError):
    """The independent check disagreed with the generated answer."""


class GeneratorBroken(RuntimeError):
    """A generator failed verification too many times in a row — a bug."""


@dataclass
class Step:
    text_ka: str
    latex: str | None = None
    title_ka: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"text_ka": self.text_ka, "latex": self.latex, "title_ka": self.title_ka}


@dataclass
class Problem:
    generator_id: str
    seed: int
    difficulty: int
    topic_id: str
    skills: list[str]
    prompt_ka: str
    prompt_latex: str | None
    answer: AnswerSpec
    answer_latex: str
    answer_format: str                       # key of ANSWER_HINTS_KA
    hints: list[Step]
    steps: list[Step]
    formula_refs: list[str] = field(default_factory=list)
    choices: list[dict[str, str]] = field(default_factory=list)   # [{"id": "a", "latex": ...}]
    data: dict[str, Any] = field(default_factory=dict)            # parameters for verify/re-creation

    def public(self) -> dict[str, Any]:
        """What the student sees before answering (no answer, no solution)."""
        return {
            "generator_id": self.generator_id, "seed": self.seed, "difficulty": self.difficulty,
            "difficulty_ka": DIFFICULTY_NAMES_KA[self.difficulty], "topic_id": self.topic_id,
            "prompt_ka": self.prompt_ka, "prompt_latex": self.prompt_latex,
            "answer_kind": self.answer.kind, "answer_format_ka": ANSWER_HINTS_KA[self.answer_format],
            "choices": self.choices, "hint_count": len(self.hints),
        }

    def solution(self) -> dict[str, Any]:
        return {"answer_latex": self.answer_latex, "steps": [s.to_dict() for s in self.steps],
                "formula_refs": self.formula_refs}

    def snapshot(self) -> dict[str, Any]:
        return {**self.public(), **self.solution(), "answer": {"kind": self.answer.kind, "value": self.answer.value},
                "hints": [h.to_dict() for h in self.hints]}


class Generator(ABC):
    id: ClassVar[str]
    topic_id: ClassVar[str]
    title_ka: ClassVar[str]
    skills: ClassVar[tuple[str, ...]] = ()
    formula_refs: ClassVar[tuple[str, ...]] = ()
    max_attempts: ClassVar[int] = 60

    # ------------------------------------------------------------------ API
    def generate(self, seed: int, difficulty: int) -> Problem:
        difficulty = max(1, min(6, int(difficulty)))
        rng = random.Random(f"{self.id}:{seed}:{difficulty}")
        last_error: Exception | None = None
        for _ in range(self.max_attempts):
            try:
                # ValueError from build() means "these random parameters don't fit — draw again".
                problem = self.build(rng, difficulty)
                problem.generator_id, problem.seed, problem.difficulty = self.id, seed, difficulty
                problem.topic_id = problem.topic_id or self.topic_id
                problem.skills = problem.skills or list(self.skills) or [self.id]
                problem.formula_refs = problem.formula_refs or list(self.formula_refs)
                self._tidy(problem)
                self._self_check(problem)
                self.verify(problem)
                return problem
            except (VerificationError, ZeroDivisionError, ValueError, TypeError) as exc:
                last_error = exc
                continue
        raise GeneratorBroken(f"{self.id} d{difficulty} seed {seed}: {last_error}")

    @abstractmethod
    def build(self, rng: random.Random, difficulty: int) -> Problem:
        """Construct a problem (answer first)."""

    @abstractmethod
    def verify(self, problem: Problem) -> None:
        """Independently recompute the answer from ``problem.data``; raise VerificationError on mismatch."""

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _self_check(p: Problem) -> None:
        if not p.prompt_ka or not p.steps or len(p.hints) != 3:
            raise VerificationError("problem must have a prompt, steps and exactly 3 hints")
        if p.answer.kind == "choice":
            if p.answer.value not in {c["id"] for c in p.choices}:
                raise VerificationError("correct choice missing")
        elif not check_answer(p.answer, p.answer.value).correct:
            raise VerificationError(f"canonical answer {p.answer.value!r} does not check against itself")

    def finish(self, *, prompt_ka: str, ans: Any, steps: list[Step], data: dict[str, Any], hint1: str,
               hint2: str, hint2_latex: str | None = None, prompt_latex: str | None = None,
               answer_format: str | None = None, unit_latex: str = "", answer: AnswerSpec | None = None,
               answer_latex: str | None = None) -> Problem:
        """Common tail: appends the answer step and the standard 3-hint ladder
        (idea → formula → first step of the solution)."""
        ans_ltx = answer_latex or (ltx(ans) + unit_latex)
        fmt = answer_format or _auto_format(ans)
        steps = [*steps, Step("პასუხი:", ans_ltx)]
        return self.make(prompt_ka=prompt_ka, prompt_latex=prompt_latex, answer=answer or num_spec(ans),
                         answer_latex=ans_ltx, answer_format=fmt, data=data, steps=steps,
                         hints=[Step(hint1), Step(hint2, hint2_latex), first_hint(steps)])

    @staticmethod
    def _tidy(p: Problem) -> None:
        """Cosmetic LaTeX clean-up for every problem: ``1x`` → ``x``, ``-1x`` → ``-x``."""
        def fix(text: str | None) -> str | None:
            return _UNIT_COEF.sub("", text) if text else text
        p.prompt_latex = fix(p.prompt_latex)
        p.answer_latex = fix(p.answer_latex) or p.answer_latex
        for s in [*p.steps, *p.hints]:
            s.latex = fix(s.latex)

    def make(self, *, prompt_ka: str, prompt_latex: str | None, answer: AnswerSpec, answer_latex: str,
             answer_format: str, hints: list[Step], steps: list[Step], data: dict[str, Any],
             choices: list[dict[str, str]] | None = None, topic_id: str | None = None,
             skills: list[str] | None = None, formula_refs: list[str] | None = None) -> Problem:
        return Problem(generator_id=self.id, seed=0, difficulty=1, topic_id=topic_id or self.topic_id,
                       skills=skills or [], prompt_ka=prompt_ka, prompt_latex=prompt_latex, answer=answer,
                       answer_latex=answer_latex, answer_format=answer_format, hints=hints, steps=steps,
                       formula_refs=formula_refs or [], choices=choices or [], data=data)


# ---------------------------------------------------------------- utilities

# a coefficient "1" directly before a single-letter variable (not part of a longer number)
_UNIT_COEF = re.compile(r"(?<![\d.,{}\\A-Za-z_^])1(?=[a-z](?![A-Za-z{]))")


def _auto_format(value: Any) -> str:
    if isinstance(value, int):
        return "integer"
    if isinstance(value, Fraction):
        return "integer" if value.denominator == 1 else "number"
    expr = sp.sympify(value)
    if expr.has(sp.pi):
        return "pi"
    if any(isinstance(a, sp.Pow) and a.exp == sp.Rational(1, 2) for a in sp.preorder_traversal(expr)):
        return "root"
    return "integer" if expr.is_Integer else "number"


def check(condition: bool, message: str = "verification failed") -> None:
    if not condition:
        raise VerificationError(message)


def same(a: Any, b: Any, message: str = "values differ") -> None:
    """Exact equality of two numbers/SymPy expressions (simplified)."""
    ea, eb = sp.nsimplify(a, rational=True) if isinstance(a, float) else sp.sympify(a), \
        sp.nsimplify(b, rational=True) if isinstance(b, float) else sp.sympify(b)
    if sp.simplify(ea - eb) != 0:
        raise VerificationError(f"{message}: {ea} ≠ {eb}")


def close(a: Any, b: Any, message: str = "values differ", tol: float = 1e-9) -> None:
    """Numeric agreement (for checks whose exact simplification is slow, e.g. trigonometry)."""
    va, vb = complex(sp.N(sp.sympify(a), 30)), complex(sp.N(sp.sympify(b), 30))
    if abs(va - vb) > tol * max(1.0, abs(vb)):
        raise VerificationError(f"{message}: {va} ≠ {vb}")


def num_spec(value: Any) -> AnswerSpec:
    """AnswerSpec for an exact number (int, Fraction or SymPy expression)."""
    return AnswerSpec("number", to_text(value))


def to_text(value: Any) -> str:
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}" if value.denominator != 1 else str(value.numerator)
    if isinstance(value, int):
        return str(value)
    return str(sp.nsimplify(value))


def ltx(value: Any) -> str:
    """LaTeX for a number: Fractions as \\frac, decimals with Georgian comma."""
    if isinstance(value, Fraction):
        return fraction_latex(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return dec(value)
    expr = sp.sympify(value)
    if expr.is_Rational and not expr.is_Integer:
        return fraction_latex(Fraction(int(expr.p), int(expr.q)))
    return sp.latex(expr)


def dec(value: float | Fraction | str) -> str:
    """Decimal in Georgian notation for LaTeX: 0,75 → 0{,}75."""
    text = str(value) if not isinstance(value, Fraction) else str(float(value))
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", "{,}")


def dtxt(value: float | Fraction | str) -> str:
    """Decimal for plain Georgian text (not LaTeX): 1.25 → 1,25."""
    return dec(value).replace("{,}", ",")


def signed(n: int | Fraction, first: bool = False) -> str:
    """'+ 3' / '- 3' for building expressions (first term keeps a bare minus)."""
    if first:
        return ltx(n)
    return f"+ {ltx(n)}" if n >= 0 else f"- {ltx(-n)}"


def first_hint(steps: list[Step]) -> Step:
    """Third hint: the first step of the solution, with its explanation."""
    first = steps[0]
    return Step("პირველი ნაბიჯი: " + first.text_ka.rstrip(":") + (":" if first.latex else ""), first.latex)


def H(text_ka: str, latex: str | None = None) -> Step:
    return Step(text_ka, latex)


def St(text_ka: str, latex: str | None = None, title_ka: str | None = None) -> Step:
    return Step(text_ka, latex, title_ka)


def pick(rng: random.Random, options: list) -> Any:
    return options[rng.randrange(len(options))]


def nonzero(rng: random.Random, lo: int, hi: int) -> int:
    while True:
        v = rng.randint(lo, hi)
        if v != 0:
            return v
