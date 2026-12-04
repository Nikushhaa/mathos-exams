"""Phase 5: every generator, every difficulty, many seeds.

For each generated problem we check the contract (ARCHITECTURE.md §7):
the canonical answer passes its own checker, ``verify`` (an independent SymPy /
enumeration / coordinate computation) agrees, the problem is deterministic for
its seed, it has a Georgian prompt, Georgian solution steps and exactly three
hints, its LaTeX braces balance, and its topic / formula references exist.
"""

import re

import pytest

from conftest import ROOT
from mathos.content import ContentLoader
from mathos.generators import all_generators, get
from mathos.mathcore.answers import check_answer

SEEDS = range(12)
GEN_IDS = sorted(all_generators())
GEORGIAN = re.compile(r"[ა-ჿ]")


@pytest.fixture(scope="module")
def library():
    return ContentLoader(ROOT / "content").load()


def braces_ok(text):
    if text is None:
        return True
    depth = 0
    escaped = False
    for ch in text:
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
                return False
    return depth == 0


def test_enough_generators_across_all_sections(library):
    gens = all_generators()
    assert len(gens) >= 45
    covered = {library.topics[g.topic_id].category_id for g in gens.values()}
    assert covered == set(library.categories), "every curriculum section has practice"


@pytest.mark.parametrize("gid", GEN_IDS)
def test_generator_metadata(gid, library):
    g = get(gid)
    assert g.topic_id in library.topics, f"{gid}: unknown topic {g.topic_id}"
    for ref in g.formula_refs:
        assert ref in library.formulas, f"{gid}: unknown formula {ref}"
    assert GEORGIAN.search(g.title_ka)


@pytest.mark.parametrize("gid", GEN_IDS)
@pytest.mark.parametrize("difficulty", range(1, 7))
def test_generator_contract(gid, difficulty, library):
    g = get(gid)
    prompts = set()
    for seed in SEEDS:
        p = g.generate(seed, difficulty)            # raises GeneratorBroken if verify keeps failing
        assert p.difficulty == difficulty and p.seed == seed and p.generator_id == gid
        g.verify(p)                                 # independent recomputation agrees
        if p.answer.kind != "choice":
            assert check_answer(p.answer, p.answer.value).correct
        again = g.generate(seed, difficulty)
        assert (again.prompt_ka, again.prompt_latex, again.answer.value) == (p.prompt_ka, p.prompt_latex, p.answer.value)
        assert GEORGIAN.search(p.prompt_ka)
        assert len(p.hints) == 3 and all(GEORGIAN.search(h.text_ka) for h in p.hints)
        assert p.steps and all(GEORGIAN.search(s.text_ka) for s in p.steps)
        assert p.steps[-1].text_ka.startswith("პასუხი")
        for text in [p.prompt_latex, p.answer_latex, *[s.latex for s in p.steps], *[h.latex for h in p.hints]]:
            assert braces_ok(text), f"{gid} d{difficulty} s{seed}: unbalanced braces in {text!r}"
        for text in [p.prompt_ka, *[s.text_ka for s in p.steps], *[h.text_ka for h in p.hints]]:
            assert "{,}" not in text and "\\frac" not in text, f"LaTeX leaked into plain text: {text!r}"
        for text in [p.prompt_latex, p.answer_latex, *[s.latex for s in p.steps], *[h.latex for h in p.hints]]:
            if text:
                outside = re.sub(r"\\text\{[^{}]*(\{[^{}]*\}[^{}]*)*\}", "", text)
                assert not GEORGIAN.search(outside), f"Georgian outside \\text{{}} in LaTeX: {text!r}"
        for ref in p.formula_refs:
            assert ref in library.formulas
        public = p.public()
        assert "answer" not in public and "steps" not in public
        prompts.add((p.prompt_ka, p.prompt_latex))
    assert len(prompts) >= 2, f"{gid} d{difficulty}: no variety across seeds"


def test_wrong_answers_are_rejected():
    """A nearby wrong number must not be accepted (guards against over-lenient checking)."""
    for gid in GEN_IDS:
        p = get(gid).generate(3, 3)
        if p.answer.kind != "number":
            continue
        import sympy as sp
        wrong = str(sp.nsimplify(sp.sympify(p.answer.value) + 1))
        assert not check_answer(p.answer, wrong).correct, gid


def test_equivalent_answer_forms_accepted():
    p = get("fraction-add-sub").generate(1, 2)
    from fractions import Fraction
    import sympy as sp
    v = sp.Rational(sp.sympify(p.answer.value))
    assert check_answer(p.answer, str(float(v)).replace(".", ",")).correct or Fraction(int(v.p), int(v.q)).denominator not in (2, 4, 5, 8, 10)
