"""Generators: numbers and computation (arithmetic, fractions, decimals, percentages,
proportions, ratios, powers, roots, divisibility)."""

from __future__ import annotations

import math
from fractions import Fraction
from functools import reduce

import sympy as sp

from mathos.generators.base import Generator, H, St, check, dec, dtxt, ltx, nonzero, num_spec, pick, same, signed, first_hint
from mathos.generators.registry import register
from mathos.mathcore.answers import AnswerSpec, fraction_latex


def fr(n: int, d: int = 1) -> Fraction:
    return Fraction(n, d)


def mixed(x: Fraction) -> str:
    return fraction_latex(x, mixed=True)


# =========================================================== order of operations
@register
class ArithmeticOrder(Generator):
    id = "arith-order"
    topic_id = "arithmetic"
    title_ka = "მოქმედებათა რიგი"
    skills = ("order-of-operations", "negative-numbers")

    def build(self, rng, d):
        if d == 1:
            a, b, c = rng.randint(2, 20), rng.randint(2, 9), rng.randint(2, 9)
            py, latex = f"{a} + {b}*{c}", rf"{a} + {b}\cdot {c}"
            steps = [St("ჯერ ვასრულებთ გამრავლებას (ის შეკრებაზე ადრე სრულდება):", rf"{b}\cdot {c} = {b*c}"),
                     St("შემდეგ შეკრება:", rf"{a} + {b*c} = {a + b*c}")]
        elif d == 2:
            a, b, c, e = rng.randint(2, 15), rng.randint(2, 9), rng.randint(2, 9), rng.randint(1, 20)
            py, latex = f"{a} - {b}*{c} + {e}", rf"{a} - {b}\cdot {c} + {e}"
            steps = [St("ჯერ გამრავლება:", rf"{b}\cdot {c} = {b*c}"),
                     St("შემდეგ მარცხნიდან მარჯვნივ გამოკლება და შეკრება:", rf"{a} - {b*c} = {a - b*c},\quad {a - b*c} + {e} = {a - b*c + e}")]
        elif d == 3:
            a, b, c = rng.randint(-9, 12), rng.randint(2, 15), rng.randint(2, 7)
            e = rng.randint(2, 6)
            q = rng.randint(1, 9)
            dd = e * q
            py, latex = f"({a} - {b})*{c} - {dd}/{e}", rf"({a} - {b})\cdot {c} - {dd} : {e}"
            steps = [St("ჯერ ფრჩხილები:", rf"{a} - {b} = {a - b}"),
                     St("შემდეგ გამრავლება და გაყოფა (მარცხნიდან მარჯვნივ):", rf"({a - b})\cdot {c} = {(a - b) * c},\quad {dd} : {e} = {q}"),
                     St("ბოლოს გამოკლება:", rf"{(a - b) * c} - {q} = {(a - b) * c - q}")]
        elif d == 4:
            a, b, c = nonzero(rng, -9, 9), rng.randint(-9, 9), rng.randint(-9, 9)
            e, f, g = rng.randint(-9, 9), rng.randint(-9, 9), nonzero(rng, -5, 5)
            py = f"{a}*({b} - ({c})) - ({e} + ({f}))*({g})"
            latex = rf"{a}\cdot\left({b} - ({c})\right) - \left({e} + ({f})\right)\cdot({g})"
            p1, p2 = b - c, e + f
            steps = [St("ჯერ ფრჩხილები (უარყოფითი რიცხვის გამოკლება = მიმატება):", rf"{b} - ({c}) = {p1},\qquad {e} + ({f}) = {p2}"),
                     St("გამრავლებები (ნიშნების წესით: მინუსი მინუსზე — პლუსი):", rf"{a}\cdot {p1} = {a*p1},\qquad {p2}\cdot({g}) = {p2*g}"),
                     St("გამოკლება:", rf"{a*p1} - ({p2*g}) = {a*p1 - p2*g}")]
        else:
            a = rng.randint(2, 9)
            b, e = rng.randint(2, 9), rng.randint(2, 6)
            # b*(c - k) must be divisible by e
            while True:
                c, k = rng.randint(-10, 15), rng.randint(1, 4)
                inner = c - k * k
                if inner != 0 and (b * inner) % e == 0:
                    break
            sign = pick(rng, [1, -1]) if d == 6 else 1
            base = sign * a
            py = f"({base})**2 - {b}*({c} - {k}**2)/{e}"
            latex = rf"({base})^2 - {b}\cdot\left({c} - {k}^2\right) : {e}"
            inner_v, prod = c - k * k, b * (c - k * k)
            steps = [St("ხარისხები პირველ რიგში:", rf"({base})^2 = {base*base},\qquad {k}^2 = {k*k}"),
                     St("ფრჩხილები:", rf"{c} - {k*k} = {inner_v}"),
                     St("გამრავლება და გაყოფა მარცხნიდან მარჯვნივ:", rf"{b}\cdot({inner_v}) = {prod},\qquad {prod} : {e} = {prod // e}"),
                     St("გამოკლება:", rf"{base*base} - ({prod // e}) = {base*base - prod // e}")]
        value = sp.sympify(py)
        check(value.is_Integer, "non-integer result")
        ans = int(value)
        return self.make(
            prompt_ka="გამოთვალე:", prompt_latex=latex, answer=num_spec(ans), answer_latex=str(ans),
            answer_format="integer", data={"py": py, "answer": ans},
            hints=[H("გაიხსენე მოქმედებათა რიგი: ფრჩხილები → ხარისხი → გამრავლება/გაყოფა → შეკრება/გამოკლება."),
                   H("გამრავლება და გაყოფა სრულდება შეკრებამდე და გამოკლებამდე, თანაბარი რანგის მოქმედებები — მარცხნიდან მარჯვნივ."),
                   first_hint(steps)],
            steps=steps + [St("პასუხი:", str(ans))])

    def verify(self, p):
        same(sp.sympify(p.data["py"]), p.data["answer"])


# ================================================================ fractions
def _lcm(a: int, b: int) -> int:
    return a * b // math.gcd(a, b)


@register
class FractionAddSub(Generator):
    id = "fraction-add-sub"
    topic_id = "fractions"
    title_ka = "წილადების შეკრება და გამოკლება"
    skills = ("common-denominator", "simplify-fraction")
    formula_refs = ("fraction-addition",)

    def build(self, rng, d):
        if d == 1:
            n = rng.randint(3, 12)
            a, b = rng.randint(1, n - 1), rng.randint(1, n - 1)
            terms = [(1, fr(a, n)), (1, fr(b, n))]
            shown = [rf"\frac{{{a}}}{{{n}}}", rf"\frac{{{b}}}{{{n}}}"]
        elif d == 2:
            b = rng.randint(2, 6)
            k = rng.randint(2, 4)
            a, c = rng.randint(1, b - 1) if b > 2 else 1, rng.randint(1, b * k - 1)
            sgn = pick(rng, [1, -1])
            terms = [(1, fr(a, b)), (sgn, fr(c, b * k))]
            shown = [rf"\frac{{{a}}}{{{b}}}", rf"\frac{{{c}}}{{{b*k}}}"]
        elif d == 3:
            b, dd = rng.sample([2, 3, 4, 5, 6, 7, 8, 9], 2)
            a, c = rng.randint(1, b - 1) if b > 1 else 1, rng.randint(1, dd - 1)
            sgn = pick(rng, [1, -1])
            terms = [(1, fr(a, b)), (sgn, fr(c, dd))]
            shown = [rf"\frac{{{a}}}{{{b}}}", rf"\frac{{{c}}}{{{dd}}}"]
        elif d in (4, 6):
            b, dd = rng.sample([2, 3, 4, 5, 6, 8], 2)
            w1, w2 = rng.randint(1, 4), rng.randint(1, 3)
            a, c = rng.randint(1, b - 1), rng.randint(1, dd - 1)
            sgn = 1 if d == 4 else -1
            if d == 6:
                w2 += w1  # make the result negative: 2 1/3 − 4 3/4
            x, y = w1 + fr(a, b), w2 + fr(c, dd)
            terms = [(1, x), (sgn, y)]
            shown = [mixed(x), mixed(y)]
        else:  # d == 5: three fractions
            dens = rng.sample([2, 3, 4, 5, 6, 8, 9, 10, 12], 3)
            nums = [rng.randint(1, q - 1) for q in dens]
            signs = [1, pick(rng, [1, -1]), pick(rng, [1, -1])]
            terms = [(s, fr(n, q)) for s, n, q in zip(signs, nums, dens)]
            shown = [rf"\frac{{{n}}}{{{q}}}" for n, q in zip(nums, dens)]

        total = sum(s * f for s, f in terms)
        lcd = reduce(_lcm, [f.denominator for _, f in terms])
        expr_latex = shown[0] + "".join(f" {'+' if s > 0 else '-'} {t}" for (s, _), t in zip(terms[1:], shown[1:]))
        scaled = [(s, f * lcd) for s, f in terms]  # numerators over lcd
        steps = []
        if any(isinstance(t, str) and "tfrac" in t for t in shown):
            steps.append(St("შერეული რიცხვები გადავიყვანოთ არაწესიერ წილადებად:",
                            r",\quad ".join(rf"{t} = {fraction_latex(f)}" for (_, f), t in zip(terms, shown))))
        dens_txt = ", ".join(str(f.denominator) for _, f in terms)
        steps.append(St(f"საერთო მნიშვნელი — {dens_txt}-ის უმცირესი საერთო ჯერადი:", rf"\text{{უსჯ}} = {lcd}"))
        conv = r",\quad ".join(rf"{fraction_latex(f)} = \frac{{{int(n)}}}{{{lcd}}}" for (_, f), (_, n) in zip(terms, scaled)
                               if f.denominator != lcd)
        if conv:
            steps.append(St("გადავიყვანოთ საერთო მნიშვნელზე (მრიცხველიც და მნიშვნელიც ერთსა და იმავე რიცხვზე მრავლდება):", conv))
        num_expr = str(int(scaled[0][1])) + "".join(f" {'+' if s > 0 else '-'} {int(n)}" for s, n in scaled[1:])
        num_total = sum(s * n for s, n in scaled)
        steps.append(St("მნიშვნელი იგივე რჩება, მრიცხველებს ვკრებთ/ვაკლებთ:", rf"\frac{{{num_expr}}}{{{lcd}}} = \frac{{{int(num_total)}}}{{{lcd}}}"))
        if fr(int(num_total), lcd) != fr(int(num_total), lcd).limit_denominator(10**9) or math.gcd(int(num_total), lcd) != 1:
            g = math.gcd(int(num_total), lcd)
            steps.append(St(f"შევკვეცოთ {g}-ზე:", rf"\frac{{{int(num_total)}}}{{{lcd}}} = {fraction_latex(total)}"))
        if abs(total) > 1 and total.denominator != 1:
            steps.append(St("მთელი ნაწილის გამოყოფა (სურვილისამებრ):", rf"{fraction_latex(total)} = {mixed(total)}"))
        steps.append(St("პასუხი:", fraction_latex(total)))
        return self.make(
            prompt_ka="გამოთვალე:", prompt_latex=expr_latex, answer=num_spec(total), answer_latex=fraction_latex(total),
            answer_format="fraction", data={"terms": [[s, f.numerator, f.denominator] for s, f in terms]},
            hints=[H("წილადების შეკრება-გამოკლება შეიძლება მხოლოდ ერთნაირი მნიშვნელით."),
                   H("იპოვე მნიშვნელების უმცირესი საერთო ჯერადი და ყველა წილადი მასზე გადაიყვანე.", r"\frac{a}{b} \pm \frac{c}{d} = \frac{ad \pm cb}{bd}"),
                   H("საერთო მნიშვნელია:", str(lcd))],
            steps=steps)

    def verify(self, p):
        total = sum(sp.Rational(s * n, q) for s, n, q in p.data["terms"])
        same(total, sp.sympify(p.answer.value))


@register
class FractionMulDiv(Generator):
    id = "fraction-mul-div"
    topic_id = "fractions"
    title_ka = "წილადების გამრავლება და გაყოფა"
    skills = ("fraction-multiply", "fraction-divide")
    formula_refs = ("fraction-multiplication",)

    def _rand_frac(self, rng, lo=2, hi=9):
        q = rng.randint(lo, hi)
        return fr(rng.randint(1, q * 2), q)

    def build(self, rng, d):
        ops = []
        if d == 1:
            ops = [("·", self._rand_frac(rng)), ("·", self._rand_frac(rng))]
        elif d == 2:
            ops = [("·", self._rand_frac(rng)), (":", self._rand_frac(rng))]
        elif d == 3:
            # designed cancellation: a/b · b/c
            b = rng.randint(3, 12)
            ops = [("·", fr(rng.randint(1, 9), b)), ("·", fr(b, rng.randint(2, 9)))]
        elif d == 4:
            ops = [("·", rng.randint(1, 3) + self._rand_frac(rng, 2, 5) % 1 or fr(1, 2)),
                   (":", rng.randint(1, 3) + fr(1, rng.randint(2, 5)))]
        elif d == 5:
            ops = [("·", self._rand_frac(rng)), ("·", self._rand_frac(rng)), (":", self._rand_frac(rng))]
        else:
            ops = [("·", -(rng.randint(1, 2) + fr(1, rng.randint(2, 4)))), (":", fr(rng.randint(1, 5), rng.randint(6, 9))),
                   ("·", -fr(rng.randint(1, 4), rng.randint(5, 9)))]
        ops = [(o, f) for o, f in ops if f != 0]
        if len(ops) < 2:
            raise ValueError("degenerate")
        shown = [mixed(f) if abs(f) > 1 and f.denominator != 1 and d in (4, 6) else fraction_latex(f) for _, f in ops]
        shown = [f"\\left({s}\\right)" if f < 0 else s for (_, f), s in zip(ops, shown)]
        sym = {"·": r"\cdot", ":": ":"}
        expr = shown[0] + "".join(f" {sym.get(o, ':')} {s}" for (o, _), s in zip(ops[1:], shown[1:]))
        result = ops[0][1]
        for o, f in ops[1:]:
            result = result * f if o == "·" else result / f
        steps = []
        if d in (4, 6):
            steps.append(St("შერეული რიცხვები გადავიყვანოთ არაწესიერ წილადებად:",
                            r",\quad ".join(fraction_latex(f) for _, f in ops)))
        mult = [fraction_latex(ops[0][1])] + [fraction_latex(f if o == "·" else 1 / f) for o, f in ops[1:]]
        if any(o == ":" for o, _ in ops):
            steps.append(St("გაყოფა შევცვალოთ გამყოფის შებრუნებულ წილადზე გამრავლებით:", r" \cdot ".join(
                f"\\left({m}\\right)" if m.startswith("-") else m for m in mult)))
        num = 1
        den = 1
        for o, f in ops:
            g = f if o == "·" else 1 / f
            num *= g.numerator
            den *= g.denominator
        steps.append(St("ვამრავლებთ მრიცხველებს მრიცხველებზე და მნიშვნელებს მნიშვნელებზე:", rf"\frac{{{num}}}{{{den}}}"))
        if math.gcd(abs(num), den) != 1:
            steps.append(St("შევკვეცოთ:", rf"\frac{{{num}}}{{{den}}} = {fraction_latex(result)}"))
        steps.append(St("პასუხი:", fraction_latex(result)))
        return self.make(
            prompt_ka="გამოთვალე:", prompt_latex=expr, answer=num_spec(result), answer_latex=fraction_latex(result),
            answer_format="fraction", data={"ops": [[o, f.numerator, f.denominator] for o, f in ops]},
            hints=[H("წილადების გამრავლებისას საერთო მნიშვნელი არ გვჭირდება."),
                   H("გამრავლება: მრიცხველი მრიცხველზე, მნიშვნელი მნიშვნელზე. გაყოფა: შებრუნებულზე გამრავლება.",
                     r"\frac{a}{b}\cdot\frac{c}{d} = \frac{ac}{bd},\qquad \frac{a}{b} : \frac{c}{d} = \frac{a}{b}\cdot\frac{d}{c}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        r = None
        for o, n, q in p.data["ops"]:
            v = sp.Rational(n, q)
            r = v if r is None else (r * v if o == "·" else r / v)
        same(r, sp.sympify(p.answer.value))


# ================================================================== decimals
def D(text: str) -> Fraction:
    return Fraction(text)


@register
class DecimalOps(Generator):
    id = "decimal-ops"
    topic_id = "decimals"
    title_ka = "მოქმედებები ათწილადებით"
    skills = ("decimal-arithmetic",)

    def build(self, rng, d):
        def r(places, lo, hi):
            return Fraction(rng.randint(lo * 10**places, hi * 10**places), 10**places)

        if d == 1:
            a, b = r(1, 0, 20), r(1, 0, 20)
            ops, res = [("+", a), ("+", b)], a + b
        elif d == 2:
            a, b = r(2, 1, 20), r(2, 0, 10)
            ops, res = [("+", a), ("-", b)], a - b
        elif d == 3:
            a, b = r(1, 0, 9), r(1, 0, 9)
            ops, res = [("+", a), ("·", b)], a * b
        elif d == 4:
            q, b = r(1, 1, 12), r(1, 1, 5)
            a = q * b
            ops, res = [("+", a), (":", b)], q
        elif d == 5:
            a, b, c = r(1, 1, 10), r(1, 1, 10), r(1, 1, 4)
            ops, res = [("(", a), ("+", b), (")·", c)], (a + b) * c
        else:
            den = pick(rng, [2, 4, 5, 8, 20, 25])
            f = fr(rng.randint(1, den - 1), den)
            b = r(2, 0, 5)
            ops, res = [("frac", f), ("+", b)], f + b
        if any(v == 0 for _, v in ops):
            raise ValueError("zero operand")

        def ds(v: Fraction) -> str:
            return dec(float(v)) if v.denominator != 1 else str(v.numerator)

        if d in (1, 2, 3, 4):
            sym = {"+": "+", "-": "-", "·": r"\cdot", ":": ":"}[ops[1][0]]
            latex = f"{ds(ops[0][1])} {sym} {ds(ops[1][1])}"
            how = {"+": "ვწერთ ერთმანეთის ქვეშ — მძიმე მძიმის ქვეშ — და ვკრებთ როგორც მთელ რიცხვებს.",
                   "-": "ვწერთ მძიმე მძიმის ქვეშ (საჭიროებისას ბოლოს ნულს ვუწერთ) და ვაკლებთ.",
                   "·": "ვამრავლებთ მძიმეების უგულებელყოფით, შემდეგ მძიმით გამოვყოფთ იმდენ ციფრს, რამდენიც ორივე მამრავლში ერთად იყო მძიმის შემდეგ.",
                   ":": "გამყოფი მთელ რიცხვად ვაქციოთ: ორივე რიცხვში მძიმე ერთნაირად გადავწიოთ მარჯვნივ, შემდეგ ვყოფთ."}[ops[1][0]]
            if ops[1][0] == ":":
                k = 10
                steps = [St("გამყოფი მთელ რიცხვად ვაქციოთ: ორივე რიცხვი გავამრავლოთ 10-ზე (მძიმე ერთი ციფრით მარჯვნივ) — განაყოფი არ შეიცვლება:",
                            f"{ds(ops[0][1])} : {ds(ops[1][1])} = {ds(ops[0][1] * k)} : {ds(ops[1][1] * k)}"),
                         St("ახლა ვყოფთ:", f"{ds(ops[0][1] * k)} : {ds(ops[1][1] * k)} = {ds(res)}")]
            else:
                steps = [St(how, f"{latex} = {ds(res)}")]
        elif d == 5:
            a, b, c = ops[0][1], ops[1][1], ops[2][1]
            latex = rf"({ds(a)} + {ds(b)})\cdot {ds(c)}"
            steps = [St("ჯერ ფრჩხილები:", f"{ds(a)} + {ds(b)} = {ds(a + b)}"),
                     St("შემდეგ გამრავლება:", rf"{ds(a + b)}\cdot {ds(c)} = {ds(res)}")]
        else:
            f, b = ops[0][1], ops[1][1]
            latex = rf"{fraction_latex(f)} + {ds(b)}"
            steps = [St("წილადი გადავიყვანოთ ათწილადად (მრიცხველი გავყოთ მნიშვნელზე):", rf"{fraction_latex(f)} = {ds(f)}"),
                     St("შევკრიბოთ:", f"{ds(f)} + {ds(b)} = {ds(res)}")]
        steps.append(St("პასუხი:", ds(res)))
        value_text = str(float(res)) if res.denominator != 1 else str(res.numerator)
        return self.make(
            prompt_ka="გამოთვალე:", prompt_latex=latex, answer=AnswerSpec("number", value_text), answer_latex=ds(res),
            answer_format="number", data={"ops": [[o, v.numerator, v.denominator] for o, v in ops], "d": d},
            hints=[H("ათწილადებით მოქმედებები მთელი რიცხვების მსგავსია — მთავარია მძიმის ადგილი."),
                   H("შეკრება-გამოკლებისას მძიმე მძიმის ქვეშ; გამრავლებისას მძიმის შემდეგ ციფრები ითვლება; გაყოფისას გამყოფი მთელ რიცხვად ვაქციოთ."),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        ops = [(o, sp.Rational(n, q)) for o, n, q in p.data["ops"]]
        d = p.data["d"]
        if d in (1, 2, 3, 4):
            a, (o, b) = ops[0][1], ops[1]
            r = {"+": a + b, "-": a - b, "·": a * b, ":": a / b}[o]
        elif d == 5:
            r = (ops[0][1] + ops[1][1]) * ops[2][1]
        else:
            r = ops[0][1] + ops[1][1]
        same(r, sp.nsimplify(p.answer.value, rational=True))


# =============================================================== percentages
@register
class PercentProblems(Generator):
    id = "percent-problems"
    topic_id = "percentages"
    title_ka = "პროცენტები"
    skills = ("percent-of-number", "number-from-percent", "percent-change")
    formula_refs = ("percent-of-number", "percent-change")

    def build(self, rng, d):
        if d == 1:
            p = pick(rng, [10, 20, 25, 50])
            A = rng.randint(1, 20) * (100 // math.gcd(100, p))
            ans = fr(A * p, 100)
            prompt, latex = f"იპოვე {A}-ის {p}%.", None
            steps = [St(f"პროცენტი — მეასედი ნაწილი: {p}% = {p}/100. რიცხვი გავამრავლოთ ამ წილადზე:", rf"{A}\cdot\frac{{{p}}}{{100}}"), St("გამოვთვალოთ:", ltx(ans))]
            data = {"type": "of", "A": A, "p": p}
        elif d == 2:
            p = rng.randint(3, 95)
            A = rng.randint(1, 30) * (100 // math.gcd(100, p))
            ans = fr(A * p, 100)
            prompt, latex = f"იპოვე {A}-ის {p}%.", None
            steps = [St(f"პროცენტი — მეასედი ნაწილი: {p}% = {p}/100. რიცხვი გავამრავლოთ ამ წილადზე:", rf"{A}\cdot\frac{{{p}}}{{100}} = {ltx(ans)}")]
            data = {"type": "of", "A": A, "p": p}
        elif d == 3:
            p = pick(rng, [4, 5, 8, 10, 12, 15, 20, 25, 30, 40, 60, 75])
            X = rng.randint(2, 40) * (100 // math.gcd(100, p))
            B = fr(X * p, 100)
            ans = fr(X)
            prompt, latex = f"რიცხვის {p}% არის {ltx(B)}. იპოვე რიცხვი.", None
            steps = [St("უცნობი რიცხვი იყოს x. ვადგენთ განტოლებას:", rf"x\cdot\frac{{{p}}}{{100}} = {ltx(B)}"),
                     St(f"ორივე მხარე გავყოთ {p}/100-ზე:", rf"x = {ltx(B)}\cdot\frac{{100}}{{{p}}} = {X}")]
            data = {"type": "whole", "B": [B.numerator, B.denominator], "p": p}
        elif d == 4:
            old = rng.randint(2, 40) * 5
            p = pick(rng, [-40, -30, -25, -20, -15, -10, -5, 5, 10, 15, 20, 25, 30, 40, 50, 60])
            new = fr(old * (100 + p), 100)
            if new.denominator != 1:
                raise ValueError("non-integer")
            ans = fr(p)
            word = "გაიზარდა" if p > 0 else "შემცირდა"
            prompt = f"ფასი {old} ლარიდან {new} ლარამდე {word}. რამდენი პროცენტით {word}? (კლებისას ჩაწერე უარყოფითი რიცხვი)"
            latex = None
            steps = [St("ცვლილება:", rf"{new} - {old} = {new - old}"),
                     St("ცვლილება საწყის ფასთან შედარებით, პროცენტებში:", rf"\frac{{{new - old}}}{{{old}}}\cdot 100\% = {p}\%")]
            data = {"type": "change", "old": old, "new": int(new)}
        elif d == 5:
            A = rng.randint(1, 20) * 100
            p, q = pick(rng, [10, 20, 25, 50]), pick(rng, [10, 20, 25, 40])
            ans = fr(A) * fr(100 + p, 100) * fr(100 - q, 100)
            prompt = f"საქონელი {A} ლარი ღირდა. ფასი ჯერ {p}%-ით გაიზარდა, შემდეგ {q}%-ით შემცირდა. რა ღირს ახლა?"
            latex = None
            step1 = fr(A) * fr(100 + p, 100)
            steps = [St(f"{p}%-ით ზრდა — გამრავლება {dtxt((100 + p) / 100)}-ზე:", rf"{A}\cdot {dec((100 + p) / 100)} = {ltx(step1)}"),
                     St(f"{q}%-ით კლება — გამრავლება {dtxt((100 - q) / 100)}-ზე (პროცენტი ახალი ფასიდან ითვლება!):",
                        rf"{ltx(step1)}\cdot {dec((100 - q) / 100)} = {ltx(ans)}")]
            data = {"type": "chain", "A": A, "p": p, "q": q}
        else:
            orig = rng.randint(2, 50) * 4
            p = pick(rng, [10, 20, 25, 50, -10, -20, -25])
            B = fr(orig * (100 + p), 100)
            if B.denominator != 1:
                raise ValueError("non-integer")
            ans = fr(orig)
            word = f"{abs(p)}%-ით {'გაზრდის' if p > 0 else 'შემცირების'}"
            prompt = f"ფასის {word} შემდეგ საქონელი {B} ლარი ღირს. რა იყო საწყისი ფასი?"
            latex = None
            k = fr(100 + p, 100)
            steps = [St("საწყისი ფასი x. ცვლილების შემდეგ ფასი არის x გამრავლებული კოეფიციენტზე:", rf"x\cdot {dec(float(k))} = {B}"),
                     St(f"გავყოთ {dtxt(float(k))}-ზე:", rf"x = \frac{{{B}}}{{{dec(float(k))}}} = {orig}"),
                     St(f"შემოწმება: {orig}-ის {abs(p)}% ✓", rf"{orig}\cdot\frac{{{abs(p)}}}{{100}} = {ltx(fr(orig * abs(p), 100))}")]
            data = {"type": "original", "B": int(B), "p": p}
        steps.append(St("პასუხი:", ltx(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=ltx(ans), answer_format="number", data=data,
            hints=[H("პროცენტი მეასედი ნაწილია: p% = p/100."),
                   H("რიცხვის p% = რიცხვი · p/100; p%-ით ზრდა = გამრავლება (1 + p/100)-ზე; კლება — (1 − p/100)-ზე."),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        t = d["type"]
        R = sp.Rational
        if t == "of":
            v = R(d["A"] * d["p"], 100)
        elif t == "whole":
            x = sp.Symbol("x")
            v = sp.solve(sp.Eq(x * R(d["p"], 100), R(*d["B"])), x)[0]
        elif t == "change":
            v = R(d["new"] - d["old"], d["old"]) * 100
        elif t == "chain":
            v = d["A"] * (1 + R(d["p"], 100)) * (1 - R(d["q"], 100))
        else:
            x = sp.Symbol("x")
            v = sp.solve(sp.Eq(x + x * R(d["p"], 100), d["B"]), x)[0]
        same(v, sp.sympify(p.answer.value))


# ====================================================== proportions & ratios
@register
class ProportionSolve(Generator):
    id = "proportion-solve"
    topic_id = "proportions"
    title_ka = "პროპორცია"
    skills = ("cross-multiplication", "direct-proportion", "inverse-proportion")
    formula_refs = ("proportion",)

    def build(self, rng, d):
        x = sp.Symbol("x")
        if d in (1, 2):
            k = rng.randint(2, 9)
            a, xv = rng.randint(2, 9), rng.randint(1, 15)
            b, c = a * k, xv * k     # x/a = c/b  ⇔ x = a·c/b
            if d == 1:
                eq_l, eq = rf"\frac{{x}}{{{a}}} = \frac{{{c}}}{{{b}}}", sp.Eq(x / a, sp.Rational(c, b))
                cross = rf"x\cdot {b} = {a}\cdot {c}"
            else:
                eq_l, eq = rf"\frac{{{a}}}{{x}} = \frac{{{b}}}{{{c}}}", sp.Eq(sp.Integer(a) / x, sp.Rational(b, c))
                cross = rf"{a}\cdot {c} = x\cdot {b}"
            ans = fr(xv)
            prompt = "იპოვე x:"
            steps = [St("კიდურა წევრების ნამრავლი = შუა წევრების ნამრავლს:", cross),
                     St(f"გავყოთ {b}-ზე:", rf"x = \frac{{{a * c}}}{{{b}}} = {xv}")]
            data = {"eq": str(eq.lhs - eq.rhs)}
        elif d == 3:
            unit = rng.randint(2, 9)
            q1, q2 = rng.randint(2, 6), rng.randint(3, 12)
            if q1 == q2:
                q2 += 1
            p1 = q1 * unit
            ans = fr(q2 * unit)
            prompt = f"{q1} რვეული {p1} ლარი ღირს. რა ღირს {q2} ასეთი რვეული?"
            eq_l = None
            steps = [St("რაოდენობა და ფასი პირდაპირპროპორციულია:", rf"\frac{{{q1}}}{{{p1}}} = \frac{{{q2}}}{{x}}"),
                     St("ჯვარედინი გამრავლება:", rf"{q1}x = {p1}\cdot {q2} \;\Rightarrow\; x = {q2 * unit}")]
            data = {"eq": f"{q1}/{p1} - {q2}/x"}
        elif d == 4:
            work = pick(rng, [24, 36, 48, 60, 72, 120])
            divs = [n for n in range(2, 13) if work % n == 0]
            w1, w2 = rng.sample(divs, 2)
            ans = fr(work // w2)
            prompt = f"{w1} მუშა სამუშაოს {work // w1} დღეში ასრულებს. რამდენ დღეში შეასრულებს იმავე სამუშაოს {w2} მუშა?"
            eq_l = None
            steps = [St("მუშები და დღეები უკუპროპორციულია — ნამრავლი (კაც-დღეები) მუდმივია:", rf"{w1}\cdot {work // w1} = {w2}\cdot x"),
                     St(f"გავყოთ {w2}-ზე:", rf"x = \frac{{{work}}}{{{w2}}} = {work // w2}")]
            data = {"eq": f"{w1}*{work // w1} - {w2}*x"}
        else:
            xv = rng.randint(-8, 12)
            a = rng.randint(1, 9)
            b, c = rng.randint(2, 9), rng.randint(2, 9)
            if d == 5:
                # (x + a)/b = c/e with integer x
                e = rng.randint(2, 9)
                num = (xv + a) * e
                if num % b != 0 or num == 0:
                    raise ValueError("retry")
                cc = num // b
                eq_l = rf"\frac{{x {signed(a)}}}{{{b}}} = \frac{{{cc}}}{{{e}}}"
                steps = [St("ჯვარედინი გამრავლება:", rf"{e}(x {signed(a)}) = {b}\cdot {cc}"),
                         St("გავხსნათ ფრჩხილები:", rf"{e}x {signed(e * a)} = {b * cc}"),
                         St("ამოვხსნათ:", rf"{e}x = {b * cc - e * a} \;\Rightarrow\; x = {xv}")]
                data = {"eq": f"(x + {a})/{b} - {cc}/{e}"}
            else:
                # (x + a)/(x - b) = c/e, x ≠ b
                e = rng.randint(1, 6)
                cc = rng.randint(1, 9)
                # e(x+a) = cc(x-b) → (e-cc)x = -cc*b - e*a
                if e == cc:
                    raise ValueError("retry")
                num = -cc * b - e * a
                if num % (e - cc) != 0:
                    raise ValueError("retry")
                xv = num // (e - cc)
                if xv == b:
                    raise ValueError("retry")
                eq_l = rf"\frac{{x {signed(a)}}}{{x - {b}}} = \frac{{{cc}}}{{{e}}}"
                steps = [St(f"დასაშვები მნიშვნელობები: x ≠ {b}. ჯვარედინი გამრავლება:", rf"{e}(x {signed(a)}) = {cc}(x - {b})"),
                         St("გავხსნათ ფრჩხილები:", rf"{e}x {signed(e * a)} = {cc}x - {cc * b}"),
                         St("ერთ მხარეს x-ები:", rf"{e - cc}x = {num} \;\Rightarrow\; x = {xv}"),
                         St(f"შემოწმება: x = {xv} ≠ {b} — მნიშვნელი ნული არ ხდება, ამიტომ ფესვი დასაშვებია ✓")]
                data = {"eq": f"(x + {a})/(x - {b}) - {cc}/{e}"}
            ans = fr(xv)
            prompt = "იპოვე x:"
        steps.append(St("პასუხი:", f"x = {ltx(ans)}"))
        return self.make(
            prompt_ka=prompt, prompt_latex=eq_l, answer=num_spec(ans), answer_latex=f"x = {ltx(ans)}", answer_format="number",
            data=data,
            hints=[H("პროპორციაში კიდურა წევრების ნამრავლი შუა წევრების ნამრავლის ტოლია."),
                   H("ჯვარედინი გამრავლება:", r"\frac{a}{b} = \frac{c}{d} \Rightarrow ad = bc"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        x = sp.Symbol("x")
        sol = sp.solve(sp.sympify(p.data["eq"], locals={"x": x}), x)
        check(len(sol) == 1, f"expected one solution, got {sol}")
        same(sol[0], sp.sympify(p.answer.value))


@register
class RatioDivide(Generator):
    id = "ratio-divide"
    topic_id = "ratios"
    title_ka = "შეფარდებით დაყოფა"
    skills = ("ratio-parts",)
    formula_refs = ("ratio-division",)

    def build(self, rng, d):
        if d <= 2:
            m, n = rng.sample(range(1, 8), 2)
            unit = rng.randint(2, 15)
            S = (m + n) * unit
            ask_big = rng.random() < 0.5
            ans = fr(max(m, n) * unit if ask_big else min(m, n) * unit)
            prompt = f"{S} გაყავი {m} : {n} შეფარდებით. იპოვე {'დიდი' if ask_big else 'პატარა'} ნაწილი."
            steps = [St("სულ წილები:", f"{m} + {n} = {m + n}"), St("ერთი წილი:", rf"{S} : {m + n} = {unit}"),
                     St("ნაწილები:", rf"{m}\cdot {unit} = {m * unit},\quad {n}\cdot {unit} = {n * unit}")]
            data = {"parts": [m, n], "S": S, "pick": "max" if ask_big else "min"}
        elif d in (3, 4):
            parts = rng.sample(range(1, 8), 3)
            if d == 4:
                S, unit = 180, None
                if 180 % sum(parts):
                    raise ValueError("retry")
                unit = 180 // sum(parts)
                prompt = f"სამკუთხედის კუთხეები ისე შეეფარდება, როგორც {parts[0]} : {parts[1]} : {parts[2]}. იპოვე უდიდესი კუთხე (გრადუსებში)."
                pick_ = "max"
                ans = fr(max(parts) * unit)
            else:
                unit = rng.randint(2, 12)
                S = sum(parts) * unit
                prompt = f"{S} გაყავი სამ ნაწილად {parts[0]} : {parts[1]} : {parts[2]} შეფარდებით. იპოვე მეორე ნაწილი."
                pick_ = "second"
                ans = fr(parts[1] * unit)
            steps = [St("სულ წილები:", f"{parts[0]} + {parts[1]} + {parts[2]} = {sum(parts)}"),
                     St("ერთი წილი:", rf"{S} : {sum(parts)} = {unit}"),
                     St("ნაწილები:", r",\quad ".join(f"{q}\\cdot {unit} = {q * unit}" for q in parts))]
            data = {"parts": parts, "S": S, "pick": pick_}
        else:
            m, n = rng.sample(range(1, 9), 2)
            if m < n:
                m, n = n, m
            unit = rng.randint(2, 12)
            if d == 5:
                diff = (m - n) * unit
                prompt = f"ორი რიცხვი ისე შეეფარდება, როგორც {m} : {n}, მათი სხვაობა კი {diff}-ია. იპოვე ამ რიცხვების ჯამი."
                ans = fr((m + n) * unit)
                steps = [St("ერთი წილი x: რიცხვებია {m}x და {n}x. სხვაობა:".format(m=m, n=n), rf"{m}x - {n}x = {diff} \;\Rightarrow\; x = {unit}"),
                         St("ჯამი:", rf"{m}\cdot {unit} + {n}\cdot {unit} = {(m + n) * unit}")]
                data = {"type": "diff", "m": m, "n": n, "diff": diff}
            else:
                k = rng.randint(1, 6)
                parts = [m, n, k]
                given = n * unit
                prompt = f"თანხა სამ ადამიანს შორის {m} : {n} : {k} შეფარდებით გაიყო. მეორემ მიიღო {given} ლარი. რამდენი იყო მთლიანი თანხა?"
                ans = fr((m + n + k) * unit)
                steps = [St("ერთი წილი:", rf"{given} : {n} = {unit}"),
                         St("მთლიანი თანხა — ყველა წილი:", rf"({m} + {n} + {k})\cdot {unit} = {(m + n + k) * unit}")]
                data = {"type": "total", "parts": parts, "given": given}
        steps.append(St("პასუხი:", ltx(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=None, answer=num_spec(ans), answer_latex=ltx(ans), answer_format="integer", data=data,
            hints=[H("შეფარდება m : n ნიშნავს, რომ მთელი შედგება m + n ტოლი „წილისგან“."),
                   H("ჯერ იპოვე ერთი წილის ზომა: მთელი გაყავი წილების ჯამზე.", r"S_1 = S\cdot\frac{m}{m+n}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        if "pick" in d:
            parts, S = d["parts"], d["S"]
            vals = [sp.Rational(S * q, sum(parts)) for q in parts]
            v = {"max": max(vals), "min": min(vals), "second": vals[1]}[d["pick"]]
        elif d["type"] == "diff":
            x = sp.Symbol("x")
            u = sp.solve(d["m"] * x - d["n"] * x - d["diff"], x)[0]
            v = (d["m"] + d["n"]) * u
        else:
            v = sp.Rational(d["given"], d["parts"][1]) * sum(d["parts"])
        same(v, sp.sympify(p.answer.value))


# ======================================================== powers and roots
@register
class PowersEval(Generator):
    id = "powers-eval"
    topic_id = "powers"
    title_ka = "ხარისხის თვისებები"
    skills = ("power-product", "power-quotient", "negative-exponent")
    formula_refs = ("power-properties",)

    def build(self, rng, d):
        if d == 1:
            a, n = rng.randint(2, 6), rng.randint(2, 4)
            py, latex = f"{a}**{n}", f"{a}^{{{n}}}"
            steps = [St(f"{a}^{n} ნიშნავს {a}-ის {n}-ჯერ გამრავლებას:", r"\cdot ".join([str(a)] * n) + f" = {a ** n}")]
        elif d == 2:
            a = rng.randint(2, 5)
            m, n, k = rng.randint(2, 6), rng.randint(1, 5), rng.randint(1, 6)
            e = m + n - k
            if not 0 <= e <= 6:
                raise ValueError("retry")
            py, latex = f"{a}**{m}*{a}**{n}/{a}**{k}", rf"\frac{{{a}^{{{m}}}\cdot {a}^{{{n}}}}}{{{a}^{{{k}}}}}"
            steps = [St("ნამრავლში მაჩვენებლები იკრიბება, გაყოფისას — აკლდება:", rf"{a}^{{{m}+{n}-{k}}} = {a}^{{{e}}}"),
                     St("გამოვთვალოთ:", rf"{a}^{{{e}}} = {a ** e}")]
        elif d == 3:
            a, n = rng.randint(2, 5), rng.randint(1, 3)
            b = rng.randint(1, 4)
            py, latex = f"{a}**(-{n}) + {b}**0", rf"{a}^{{-{n}}} + {b}^0"
            steps = [St("უარყოფითი მაჩვენებელი — შებრუნებული რიცხვი:", rf"{a}^{{-{n}}} = \frac{{1}}{{{a ** n}}}"),
                     St("ნულოვანი ხარისხი 1-ია:", rf"{b}^0 = 1"),
                     St("შევკრიბოთ:", rf"\frac{{1}}{{{a ** n}}} + 1 = {ltx(fr(1, a ** n) + 1)}")]
        elif d == 4:
            x, y = rng.randint(1, 4), rng.randint(1, 3)
            z = rng.randint(0, 2 * x + 3 * y)
            e = 2 * x + 3 * y - z
            if e > 8:
                raise ValueError("retry")
            py, latex = f"4**{x}*8**{y}/2**{z}", rf"\frac{{4^{{{x}}}\cdot 8^{{{y}}}}}{{2^{{{z}}}}}"
            steps = [St("ყველაფერი 2 ფუძეზე: 4 = 2², 8 = 2³:", rf"4^{{{x}}} = 2^{{{2 * x}}},\quad 8^{{{y}}} = 2^{{{3 * y}}}"),
                     St("მაჩვენებლები:", rf"2^{{{2 * x} + {3 * y} - {z}}} = 2^{{{e}}}"),
                     St("გამოვთვალოთ:", rf"2^{{{e}}} = {2 ** e}")]
        elif d == 5:
            p, q = rng.sample([2, 3, 4, 5], 2)
            n = rng.randint(1, 3)
            py, latex = f"({p}/{q})**(-{n})", rf"\left(\frac{{{p}}}{{{q}}}\right)^{{-{n}}}"
            steps = [St("უარყოფითი მაჩვენებელი წილადს „აბრუნებს“:", rf"\left(\frac{{{p}}}{{{q}}}\right)^{{-{n}}} = \left(\frac{{{q}}}{{{p}}}\right)^{{{n}}}"),
                     St("ავიყვანოთ ხარისხში:", rf"\frac{{{q ** n}}}{{{p ** n}}}" + (f" = {ltx(fr(q ** n, p ** n))}" if math.gcd(q ** n, p ** n) > 1 else ""))]
        else:
            a, b, c = rng.randint(2, 9), rng.randint(2, 4), rng.randint(2, 3)
            k = rng.randint(1, 2)
            py = f"{a}**0 + {b}**(-2) + (1/{c})**(-{k + 1})"
            latex = rf"{a}^0 + {b}^{{-2}} + \left(\frac{{1}}{{{c}}}\right)^{{-{k + 1}}}"
            steps = [St("თითოეული წევრი:", rf"{a}^0 = 1,\quad {b}^{{-2}} = \frac{{1}}{{{b * b}}},\quad \left(\frac{{1}}{{{c}}}\right)^{{-{k + 1}}} = {c}^{{{k + 1}}} = {c ** (k + 1)}"),
                     St("შევკრიბოთ:", rf"1 + \frac{{1}}{{{b * b}}} + {c ** (k + 1)} = {ltx(1 + fr(1, b * b) + c ** (k + 1))}")]
        value = sp.nsimplify(sp.sympify(py), rational=True)
        ans = Fraction(int(value.p), int(value.q))
        steps.append(St("პასუხი:", ltx(ans)))
        return self.make(
            prompt_ka="გამოთვალე:", prompt_latex=latex, answer=num_spec(ans), answer_latex=ltx(ans), answer_format="number",
            data={"py": py},
            hints=[H("გამოიყენე ხარისხის თვისებები; განსხვავებული ფუძეები ჯერ ერთ ფუძეზე მიიყვანე."),
                   H("ძირითადი თვისებები:", r"a^m a^n = a^{m+n},\ \ \frac{a^m}{a^n} = a^{m-n},\ \ a^0 = 1,\ \ a^{-n} = \frac{1}{a^n}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        same(sp.sympify(p.data["py"]), sp.sympify(p.answer.value))


@register
class RootsSimplify(Generator):
    id = "roots-simplify"
    topic_id = "roots"
    title_ka = "ფესვები"
    skills = ("root-simplify", "root-product", "rationalize")
    formula_refs = ("root-properties",)

    def build(self, rng, d):
        free = [2, 3, 5, 6, 7]
        if d == 1:
            n = rng.randint(2, 20)
            py, latex, ans = f"sqrt({n * n})", rf"\sqrt{{{n * n}}}", sp.Integer(n)
            steps = [St(f"ვეძებთ არაუარყოფით რიცხვს, რომლის კვადრატი {n * n}-ია:", rf"{n}^2 = {n * n} \;\Rightarrow\; \sqrt{{{n * n}}} = {n}")]
            fmt = "integer"
        elif d == 2:
            a, b = rng.randint(2, 7), pick(rng, free)
            py, latex = f"sqrt({a * a * b})", rf"\sqrt{{{a * a * b}}}"
            ans = a * sp.sqrt(b)
            steps = [St("დავშალოთ ისე, რომ ერთი მამრავლი სრული კვადრატი იყოს:", rf"\sqrt{{{a * a * b}}} = \sqrt{{{a * a}\cdot {b}}}"),
                     St("სრული კვადრატის ფესვი გამოვიტანოთ:", rf"\sqrt{{{a * a}}}\cdot\sqrt{{{b}}} = {a}\sqrt{{{b}}}")]
            fmt = "root"
        elif d == 3:
            b = pick(rng, free)
            k1, k2 = rng.randint(1, 4), rng.randint(1, 4)
            x, y = b * k1 * k1, b * k2 * k2
            py, latex = f"sqrt({x})*sqrt({y})", rf"\sqrt{{{x}}}\cdot\sqrt{{{y}}}"
            ans = sp.Integer(b * k1 * k2)
            steps = [St("ფესვების ნამრავლი — ნამრავლის ფესვი:", rf"\sqrt{{{x}\cdot {y}}} = \sqrt{{{x * y}}}"),
                     St(f"{x * y} სრული კვადრატია: {x * y} = {b * k1 * k2}²:", rf"\sqrt{{{x * y}}} = {b * k1 * k2}")]
            fmt = "integer"
        elif d == 4:
            b = pick(rng, [2, 3, 5])
            k1, k2 = rng.sample([1, 2, 3, 4, 5], 2)
            sgn = pick(rng, [1, -1])
            x, y = b * k1 * k1, b * k2 * k2
            py = f"sqrt({x}) {'+' if sgn > 0 else '-'} sqrt({y})"
            latex = rf"\sqrt{{{x}}} {'+' if sgn > 0 else '-'} \sqrt{{{y}}}"
            ans = (k1 + sgn * k2) * sp.sqrt(b)
            steps = [St("გავამარტივოთ თითოეული ფესვი:", rf"\sqrt{{{x}}} = {k1 if k1 > 1 else ''}\sqrt{{{b}}},\quad \sqrt{{{y}}} = {k2 if k2 > 1 else ''}\sqrt{{{b}}}"),
                     St("მსგავსი წევრები (ერთნაირი ფესვი) ვკრებთ კოეფიციენტებით:", rf"({k1} {'+' if sgn > 0 else '-'} {k2})\sqrt{{{b}}} = {sp.latex(ans)}")]
            fmt = "root"
        elif d == 5:
            a, b = rng.sample([2, 3, 5, 6, 7], 2)
            py, latex = f"(sqrt({a}) + sqrt({b}))**2", rf"\left(\sqrt{{{a}}} + \sqrt{{{b}}}\right)^2"
            ans = a + b + 2 * sp.sqrt(a * b)
            steps = [St("ჯამის კვადრატის ფორმულით:", rf"(\sqrt{{{a}}})^2 + 2\sqrt{{{a}}}\sqrt{{{b}}} + (\sqrt{{{b}}})^2"),
                     St("გავამარტივოთ:", rf"{a} + 2\sqrt{{{a * b}}} + {b} = {sp.latex(ans)}")]
            fmt = "root"
        else:
            b = pick(rng, [2, 3, 5, 6, 7])
            a = rng.randint(1, 4) * b if rng.random() < 0.5 else rng.randint(2, 9)
            py, latex = f"{a}/sqrt({b})", rf"\frac{{{a}}}{{\sqrt{{{b}}}}}"
            ans = sp.nsimplify(sp.Integer(a) / sp.sqrt(b))
            steps = [St(f"მნიშვნელი ირაციონალურობისგან გავათავისუფლოთ: მრიცხველი და მნიშვნელი გავამრავლოთ √{b}-ზე:",
                        rf"\frac{{{a}\sqrt{{{b}}}}}{{\sqrt{{{b}}}\cdot\sqrt{{{b}}}}} = \frac{{{a}\sqrt{{{b}}}}}{{{b}}}"),
                     St("შევკვეცოთ (თუ შესაძლებელია):", sp.latex(ans))]
            fmt = "root"
        steps.append(St("პასუხი:", sp.latex(ans)))
        return self.make(
            prompt_ka="გაამარტივე:" if d != 1 else "გამოთვალე:", prompt_latex=latex, answer=num_spec(ans), answer_latex=sp.latex(ans),
            answer_format=fmt, data={"py": py},
            hints=[H("ფესვიდან გამოდის სრული კვადრატის მამრავლი: √(a²b) = a√b."),
                   H("ძირითადი თვისებები:", r"\sqrt{ab} = \sqrt{a}\sqrt{b},\quad (\sqrt{a})^2 = a"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        same(sp.sympify(p.data["py"]), sp.sympify(p.answer.value))


# =============================================================== divisibility
@register
class GcdLcm(Generator):
    id = "gcd-lcm"
    topic_id = "divisibility"
    title_ka = "უსგ და უსჯ"
    skills = ("gcd", "lcm", "prime-factorization")
    formula_refs = ("gcd-lcm",)

    @staticmethod
    def _factor_latex(n: int) -> str:
        f = sp.factorint(n)
        return r"\cdot ".join(f"{p}^{{{e}}}" if e > 1 else str(p) for p, e in sorted(f.items()))

    def build(self, rng, d):
        if d in (1, 3, 6):
            g = rng.randint(2, 6) if d == 1 else rng.randint(4, 18)
            m, n = rng.sample([1, 2, 3, 4, 5, 7, 8, 9, 11], 2)
            if math.gcd(m, n) != 1:
                raise ValueError("retry")
            a, b = g * m, g * n
            ans = math.gcd(a, b)
            if d == 6:
                prompt = (f"მასწავლებელს აქვს {a} რვეული და {b} კალამი. სურს შეადგინოს რაც შეიძლება მეტი ერთნაირი ნაკრები "
                          f"ისე, რომ ყველაფერი გამოიყენოს. რამდენი ნაკრები გამოვა?")
            else:
                prompt = f"იპოვე უსგ({a}, {b})."
            kind = "gcd"
            nums = [a, b]
        elif d in (2, 5):
            a, b = rng.sample([4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 24], 2)
            ans = a * b // math.gcd(a, b)
            if d == 5:
                prompt = (f"ორი ავტობუსი გაჩერებიდან ერთდროულად გავიდა. პირველი ბრუნდება ყოველ {a} წუთში, მეორე — ყოველ {b} წუთში. "
                          f"მინიმუმ რამდენი წუთის შემდეგ შეხვდებიან ისინი ისევ ამ გაჩერებაზე?")
            else:
                prompt = f"იპოვე უსჯ({a}, {b})."
            kind = "lcm"
            nums = [a, b]
        else:
            nums = rng.sample([2, 3, 4, 5, 6, 8, 9, 10, 12, 15], 3)
            ans = reduce(lambda x, y: x * y // math.gcd(x, y), nums)
            prompt = f"იპოვე უსჯ({nums[0]}, {nums[1]}, {nums[2]})."
            kind = "lcm"
        facts = r",\quad ".join(f"{n} = {self._factor_latex(n)}" for n in nums)
        rule = ("საერთო მარტივი მამრავლები, თითო — უმცირესი ხარისხით" if kind == "gcd"
                else "ყველა მარტივი მამრავლი, თითო — უდიდესი ხარისხით")
        steps = [St("დავშალოთ მარტივ მამრავლებად:", facts),
                 St(f"{'უსგ' if kind == 'gcd' else 'უსჯ'} = {rule}:", rf"{self._factor_latex(ans) if ans > 1 else '1'} = {ans}"),
                 St("პასუხი:", str(ans))]
        return self.make(
            prompt_ka=prompt, prompt_latex=None, answer=num_spec(ans), answer_latex=str(ans), answer_format="integer",
            data={"kind": kind, "nums": nums},
            hints=[H("„ყველაზე მეტი ტოლი ჯგუფი“ — უსგ; „როდის დაემთხვევა ისევ“ / საერთო მნიშვნელი — უსჯ." if d >= 5
                     else ("უსგ — უდიდესი რიცხვი, რომელზეც ორივე იყოფა." if kind == "gcd" else "უსჯ — უმცირესი რიცხვი, რომელიც ყველაზე იყოფა.")),
                   H("დაშალე მარტივ მამრავლებად; უსგ(a, b) · უსჯ(a, b) = a · b."),
                   H("მარტივი მამრავლები:", facts)],
            steps=steps)

    def verify(self, p):
        nums = p.data["nums"]
        v = sp.gcd_list(nums) if p.data["kind"] == "gcd" else sp.ilcm(*nums)
        same(v, sp.sympify(p.answer.value))
