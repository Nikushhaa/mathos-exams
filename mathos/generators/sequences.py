"""Generators: arithmetic and geometric progressions."""

from __future__ import annotations

from fractions import Fraction

import sympy as sp

from mathos.generators.base import Generator, H, St, check, ltx, nonzero, num_spec, pick, same, first_hint
from mathos.generators.registry import register


@register
class ArithmeticProgression(Generator):
    id = "arithmetic-progression"
    topic_id = "arithmetic-progression"
    title_ka = "არითმეტიკული პროგრესია"
    skills = ("ap-nth-term", "ap-sum", "ap-system")
    formula_refs = ("arithmetic-progression-nth-term", "arithmetic-progression-sum")

    def build(self, rng, d):
        a1 = rng.randint(-15, 20)
        dd = nonzero(rng, -6, 7)
        term = lambda n: a1 + (n - 1) * dd  # noqa: E731
        if d == 1:
            a2, a3 = term(2), term(3)
            prompt = f"არითმეტიკული პროგრესიის პირველი წევრებია: {a1}; {a2}; {a3}; … იპოვე სხვაობა d."
            ans = dd
            steps = [St("სხვაობა — მომდევნო და წინა წევრის სხვაობა:", rf"d = a_2 - a_1 = {a2} - ({a1}) = {dd}"),
                     St("შემოწმება", rf"a_3 - a_2 = {a3} - ({a2}) = {dd}\ ✓")]
            data = {"kind": "d", "a1": a1, "a2": a2}
        elif d == 2:
            n = rng.randint(6, 20)
            prompt = f"არითმეტიკულ პროგრესიაში a₁ = {a1}, d = {dd}. იპოვე a{_sub(n)}."
            ans = term(n)
            steps = [St("n-ური წევრის ფორმულა:", r"a_n = a_1 + (n - 1)d"),
                     St("ჩავსვათ:", rf"a_{{{n}}} = {a1} + ({n} - 1)\cdot({dd}) = {a1} + {(n - 1) * dd} = {ans}")]
            data = {"kind": "term", "a1": a1, "d": dd, "n": n}
        elif d == 3:
            n = rng.randint(8, 25)
            ans = n * (2 * a1 + (n - 1) * dd) // 2
            if n * (2 * a1 + (n - 1) * dd) % 2:
                raise ValueError("retry")
            prompt = f"არითმეტიკულ პროგრესიაში a₁ = {a1}, d = {dd}. იპოვე პირველი {n} წევრის ჯამი."
            steps = [St("ჯამის ფორმულა:", r"S_n = \frac{2a_1 + (n - 1)d}{2}\cdot n"),
                     St("ჩავსვათ:", rf"S_{{{n}}} = \frac{{2\cdot({a1}) + {n - 1}\cdot({dd})}}{{2}}\cdot {n} = \frac{{{2 * a1 + (n - 1) * dd}}}{{2}}\cdot {n} = {ans}")]
            data = {"kind": "sum", "a1": a1, "d": dd, "n": n}
        elif d == 4:
            m, k = sorted(rng.sample(range(2, 12), 2))
            n = rng.randint(12, 30)
            am, ak = term(m), term(k)
            prompt = f"არითმეტიკულ პროგრესიაში a{_sub(m)} = {am}, a{_sub(k)} = {ak}. იპოვე a{_sub(n)}."
            ans = term(n)
            steps = [St("ორი წევრის სხვაობა შეიცავს რამდენიმე d-ს:", rf"a_{{{k}}} - a_{{{m}}} = ({k} - {m})d \Rightarrow {ak - am} = {k - m}d \Rightarrow d = {dd}"),
                     St("პირველი წევრი:", rf"a_1 = a_{{{m}}} - ({m} - 1)d = {am} - {m - 1}\cdot({dd}) = {a1}"),
                     St("საძიებელი წევრი:", rf"a_{{{n}}} = {a1} + {n - 1}\cdot({dd}) = {ans}")]
            data = {"kind": "two", "m": m, "am": am, "k": k, "ak": ak, "n": n}
        elif d == 5:
            # sum of all two-digit (or 3-digit) numbers divisible by q
            q = pick(rng, [3, 4, 6, 7, 9, 11, 13])
            lo, hi = pick(rng, [(10, 99), (100, 999)])
            first = ((lo + q - 1) // q) * q
            last = (hi // q) * q
            cnt = (last - first) // q + 1
            ans = (first + last) * cnt // 2
            digits = "ორნიშნა" if hi == 99 else "სამნიშნა"
            prompt = f"იპოვე ყველა {digits} რიცხვის ჯამი, რომლებიც {q}-ზე იყოფა."
            steps = [St("ეს რიცხვები არითმეტიკულ პროგრესიას ქმნის, d = " + str(q) + ":", rf"a_1 = {first},\quad a_n = {last}"),
                     St("წევრების რაოდენობა:", rf"n = \frac{{{last} - {first}}}{{{q}}} + 1 = {cnt}"),
                     St("ჯამი:", rf"S_n = \frac{{a_1 + a_n}}{{2}}\cdot n = \frac{{{first} + {last}}}{{2}}\cdot {cnt} = {ans}")]
            data = {"kind": "divisible", "q": q, "lo": lo, "hi": hi}
        else:
            n = rng.randint(5, 14)
            s = n * (2 * a1 + (n - 1) * dd)
            if s % 2:
                raise ValueError("retry")
            s //= 2
            an = term(n)
            prompt = f"არითმეტიკულ პროგრესიაში a₁ = {a1}, a{_sub(n)} = {an}. იპოვე პროგრესიის სხვაობა d."
            ans = dd
            steps = [St("n-ური წევრის ფორმულით:", rf"{an} = {a1} + ({n} - 1)d \Rightarrow {an - a1} = {n - 1}d"),
                     St("სხვაობა:", rf"d = \frac{{{an - a1}}}{{{n - 1}}} = {dd}"),
                     St("(დამატებით: ასე გამოითვლება ჯამიც)", rf"S_{{{n}}} = \frac{{{a1} + {an}}}{{2}}\cdot {n} = {s}")]
            data = {"kind": "d-from-ends", "a1": a1, "an": an, "n": n}
        steps.append(St("პასუხი:", str(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=None, answer=num_spec(ans), answer_latex=str(ans), answer_format="integer", data=data,
            hints=[H("არითმეტიკულ პროგრესიაში ყოველი წევრი წინას d-ით აღემატება."),
                   H("ფორმულები:", r"a_n = a_1 + (n - 1)d,\qquad S_n = \frac{a_1 + a_n}{2}\cdot n"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        k = d["kind"]
        A, D = sp.symbols("A D")
        if k == "d":
            v = d["a2"] - d["a1"]
        elif k == "term":
            v = sum([d["d"]] * (d["n"] - 1), d["a1"])
        elif k == "sum":
            v = sum(d["a1"] + i * d["d"] for i in range(d["n"]))
        elif k == "two":
            sol = sp.solve([A + (d["m"] - 1) * D - d["am"], A + (d["k"] - 1) * D - d["ak"]], [A, D])
            v = sol[A] + (d["n"] - 1) * sol[D]
        elif k == "divisible":
            v = sum(t for t in range(d["lo"], d["hi"] + 1) if t % d["q"] == 0)
        else:
            v = sp.Rational(d["an"] - d["a1"], d["n"] - 1)
        same(v, sp.sympify(p.answer.value))


def _sub(n: int) -> str:
    return "".join("₀₁₂₃₄₅₆₇₈₉"[int(c)] for c in str(n))


@register
class GeometricProgression(Generator):
    id = "geometric-progression"
    topic_id = "geometric-progression"
    title_ka = "გეომეტრიული პროგრესია"
    skills = ("gp-nth-term", "gp-sum", "gp-infinite-sum")
    formula_refs = ("geometric-progression-nth-term", "geometric-progression-sum", "infinite-geometric-series")

    def build(self, rng, d):
        b1 = nonzero(rng, -6, 8)
        q = pick(rng, [2, 3, -2, -3]) if d not in (5, 6) else None
        if d == 1:
            prompt = f"გეომეტრიული პროგრესიის წევრებია: {b1}; {b1 * q}; {b1 * q * q}; … იპოვე მნიშვნელი q."
            ans = sp.Integer(q)
            steps = [St("მნიშვნელი — მომდევნო წევრის შეფარდება წინასთან:", rf"q = \frac{{b_2}}{{b_1}} = \frac{{{b1 * q}}}{{{b1}}} = {q}")]
            data = {"kind": "q", "b1": b1, "b2": b1 * q}
        elif d == 2:
            n = rng.randint(4, 7)
            ans = sp.Integer(b1 * q ** (n - 1))
            prompt = f"გეომეტრიულ პროგრესიაში b₁ = {b1}, q = {q}. იპოვე b{_sub(n)}."
            steps = [St("n-ური წევრის ფორმულა:", r"b_n = b_1\cdot q^{n-1}"),
                     St("ჩავსვათ:", rf"b_{{{n}}} = {b1}\cdot ({q})^{{{n - 1}}} = {b1}\cdot {q ** (n - 1)} = {ans}")]
            data = {"kind": "term", "b1": b1, "q": q, "n": n}
        elif d == 3:
            n = rng.randint(4, 7)
            ans = sp.Integer(b1 * (q ** n - 1) // (q - 1))
            prompt = f"გეომეტრიულ პროგრესიაში b₁ = {b1}, q = {q}. იპოვე პირველი {n} წევრის ჯამი."
            steps = [St("ჯამის ფორმულა (q ≠ 1):", r"S_n = \frac{b_1(q^n - 1)}{q - 1}"),
                     St("ჩავსვათ:", rf"S_{{{n}}} = \frac{{{b1}\cdot(({q})^{{{n}}} - 1)}}{{{q} - 1}} = \frac{{{b1}\cdot {q ** n - 1}}}{{{q - 1}}} = {ans}")]
            data = {"kind": "sum", "b1": b1, "q": q, "n": n}
        elif d == 4:
            q = abs(q)
            b1 = abs(b1)
            m = rng.randint(1, 2)
            k = m + 2
            bm, bk = b1 * q ** (m - 1), b1 * q ** (k - 1)
            n = k + rng.randint(1, 2)
            ans = sp.Integer(b1 * q ** (n - 1))
            prompt = (f"დადებითწევრებიან გეომეტრიულ პროგრესიაში b{_sub(m)} = {bm}, b{_sub(k)} = {bk}. იპოვე b{_sub(n)}.")
            steps = [St("ორი წევრის შეფარდება:", rf"\frac{{b_{{{k}}}}}{{b_{{{m}}}}} = q^{{{k - m}}} = \frac{{{bk}}}{{{bm}}} = {q * q}"),
                     St("წევრები დადებითია, ამიტომ q > 0:", rf"q = \sqrt{{{q * q}}} = {q}"),
                     St("საძიებელი წევრი:", rf"b_{{{n}}} = b_{{{k}}}\cdot q^{{{n - k}}} = {bk}\cdot {q ** (n - k)} = {ans}")]
            data = {"kind": "two", "m": m, "bm": bm, "k": k, "bk": bk, "n": n}
        else:
            qf = pick(rng, [Fraction(1, 2), Fraction(1, 3), Fraction(-1, 2), Fraction(2, 3), Fraction(1, 4), Fraction(-1, 3), Fraction(3, 4)])
            b1 = rng.randint(2, 30)
            S = Fraction(b1) / (1 - qf)
            if d == 5:
                prompt = f"იპოვე უსასრულოდ კლებადი გეომეტრიული პროგრესიის ჯამი, თუ b₁ = {b1}, q = {qf.numerator}/{qf.denominator}."
                ans = S
                steps = [St("|q| < 1, ამიტომ ჯამი არსებობს:", r"S = \frac{b_1}{1 - q}"),
                         St("ჩავსვათ:", rf"S = \frac{{{b1}}}{{1 - \left({ltx(qf)}\right)}} = \frac{{{b1}}}{{{ltx(1 - qf)}}} = {ltx(S)}")]
                data = {"kind": "inf", "b1": b1, "q": str(qf)}
            else:
                if S.denominator != 1:
                    raise ValueError("retry")
                prompt = f"უსასრულოდ კლებადი გეომეტრიული პროგრესიის ჯამია {S}, მნიშვნელი q = {qf.numerator}/{qf.denominator}. იპოვე მისი მეორე წევრი."
                ans = Fraction(b1) * qf
                steps = [St("ჯამის ფორმულიდან გამოვსახოთ b₁:", rf"b_1 = S(1 - q) = {S}\cdot {ltx(1 - qf)} = {b1}"),
                         St("მეორე წევრი:", rf"b_2 = b_1 q = {b1}\cdot \left({ltx(qf)}\right) = {ltx(ans)}")]
                data = {"kind": "inf-b2", "S": int(S), "q": str(qf)}
        steps.append(St("პასუხი:", ltx(ans) if isinstance(ans, Fraction) else sp.latex(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=None, answer=num_spec(ans), answer_latex=ltx(ans) if isinstance(ans, Fraction) else sp.latex(ans),
            answer_format="number", data=data,
            hints=[H("გეომეტრიულ პროგრესიაში ყოველი წევრი წინას q-ზე გამრავლებით მიიღება."),
                   H("ფორმულები:", r"b_n = b_1 q^{n-1},\quad S_n = \frac{b_1(q^n - 1)}{q - 1},\quad S = \frac{b_1}{1 - q}\ (|q| < 1)"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "q":
            v = sp.Rational(d["b2"], d["b1"])
        elif k == "term":
            v = d["b1"]
            for _ in range(d["n"] - 1):
                v *= d["q"]
        elif k == "sum":
            v = sum(d["b1"] * d["q"] ** i for i in range(d["n"]))
        elif k == "two":
            B, Q = sp.symbols("B Q", positive=True)
            sol = sp.solve([B * Q ** (d["m"] - 1) - d["bm"], B * Q ** (d["k"] - 1) - d["bk"]], [B, Q], dict=True)
            check(len(sol) == 1, "unique positive solution")
            v = sol[0][B] * sol[0][Q] ** (d["n"] - 1)
        elif k == "inf":
            n = sp.Symbol("n", integer=True, nonnegative=True)
            v = sp.summation(d["b1"] * sp.Rational(d["q"]) ** n, (n, 0, sp.oo))
        else:
            B = sp.Symbol("B")
            b1 = sp.solve(B / (1 - sp.Rational(d["q"])) - d["S"], B)[0]
            v = b1 * sp.Rational(d["q"])
        same(v, sp.sympify(p.answer.value))
