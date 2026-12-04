"""Generators: algebra (equations, short multiplication, factoring, systems, inequalities,
absolute value, logarithms, exponential equations)."""

from __future__ import annotations

import math
from fractions import Fraction

import sympy as sp

from mathos.generators.base import Generator, H, St, check, ltx, nonzero, num_spec, pick, same, signed, first_hint
from mathos.generators.registry import register
from mathos.mathcore.answers import AnswerSpec

x, y = sp.symbols("x y")


def L(expr) -> str:
    return sp.latex(sp.sympify(expr))


def coef_term(c: int, var: str = "x", first: bool = False) -> str:
    """LaTeX for c·var with sign handling: 1x → x, -1x → -x."""
    if c == 0:
        return "" if not first else "0"
    body = var if abs(c) == 1 else f"{abs(c)}{var}"
    if first:
        return body if c > 0 else f"-{body}"
    return f"+ {body}" if c > 0 else f"- {body}"


def poly_latex(*coefs: int, var: str = "x") -> str:
    """poly_latex(a, b, c) → 'ax^2 + bx + c' (highest degree first), skipping zeros."""
    n = len(coefs) - 1
    parts = []
    for i, c in enumerate(coefs):
        deg = n - i
        if c == 0:
            continue
        v = "" if deg == 0 else (var if deg == 1 else f"{var}^{{{deg}}}")
        first = not parts
        if deg == 0:
            parts.append(str(c) if first else (f"+ {c}" if c > 0 else f"- {-c}"))
        else:
            parts.append(coef_term(c, v, first))
    return " ".join(parts) if parts else "0"


def set_spec(values) -> AnswerSpec:
    return AnswerSpec("set", "; ".join(str(sp.nsimplify(v)) for v in values))


def root_latex(v) -> str:
    """Rational roots as numbers; irrational ones as one fraction: (−1 − √13)/2."""
    v = sp.sympify(v)
    return L(v) if v.is_Rational else sp.latex(sp.together(v))


def roots_latex(values) -> str:
    vals = sorted(values, key=lambda v: float(sp.N(v)))
    if len(vals) == 1:
        return f"x = {root_latex(vals[0])}"
    return r",\ ".join(f"x_{{{i + 1}}} = {root_latex(v)}" for i, v in enumerate(vals))


# ============================================================ linear equations
@register
class LinearEquation(Generator):
    id = "linear-equation"
    topic_id = "linear-equations"
    title_ka = "წრფივი განტოლება"
    skills = ("isolate-variable", "brackets", "denominators")
    formula_refs = ("linear-equation",)

    def build(self, rng, d):
        xv = Fraction(rng.randint(-10, 12))
        if d == 1:
            a = rng.randint(2, 9)
            b = rng.randint(-15, 20)
            c = a * xv + b
            lhs, rhs = a * x + b, sp.Integer(int(c))
            latex = f"{a}x {signed(b)} = {int(c)}" if b else f"{a}x = {int(c)}"
            steps = [St(f"ორივე მხარეს გადავიტანოთ {b}: მარცხნიდან ვაკლებთ, მარჯვნივ ვაკლებთ:", rf"{a}x = {int(c)} {signed(-b)} = {int(c - b)}"),
                     St(f"ორივე მხარე გავყოთ {a}-ზე:", rf"x = \frac{{{int(c - b)}}}{{{a}}} = {ltx(xv)}")]
        elif d == 2:
            a, c = rng.sample(range(2, 10), 2)
            b = rng.randint(-15, 15)
            e = int((a - c) * xv + b)
            lhs, rhs = a * x + b, c * x + e
            latex = f"{a}x {signed(b)} = {c}x {signed(e)}"
            steps = [St("უცნობიანი წევრები — მარცხნივ, რიცხვები — მარჯვნივ (გადატანისას ნიშანი იცვლება):", rf"{a}x - {c}x = {e} {signed(-b)}"),
                     St("მსგავსი წევრების შეკრება:", rf"{a - c}x = {e - b}"),
                     St(f"გავყოთ {a - c}-ზე:", rf"x = {ltx(xv)}")]
        elif d in (3, 4):
            a = rng.randint(2, 6) if d == 3 else nonzero(rng, -6, 6)
            b = nonzero(rng, -9, 9)
            c = rng.randint(1, 9) if d == 3 else nonzero(rng, -6, 6)
            if a == c:
                raise ValueError("retry")
            e = int(a * (xv + b) - c * xv)
            lhs, rhs = a * (x + b), c * x + e
            latex = rf"{a}\left(x {signed(b)}\right) = {c}x {signed(e)}"
            steps = [St(f"გავხსნათ ფრჩხილები ({a} მრავლდება ფრჩხილის ყველა წევრზე):", rf"{a}x {signed(a * b)} = {c}x {signed(e)}"),
                     St("უცნობები ერთ მხარეს, რიცხვები — მეორეზე:", rf"{a - c}x = {e - a * b}"),
                     St(f"გავყოთ {a - c}-ზე:", rf"x = {ltx(xv)}")]
        elif d == 5:
            m, n = rng.sample([2, 3, 4, 5, 6], 2)
            a, b = rng.randint(-6, 6), rng.randint(-6, 6)
            total = Fraction(xv - a, m) + Fraction(xv + b, n)
            if total.denominator != 1:
                raise ValueError("retry")
            lcm = m * n // math.gcd(m, n)
            lhs, rhs = (x - a) / m + (x + b) / n, sp.Integer(int(total))
            latex = rf"\frac{{x {signed(-a)}}}{{{m}}} + \frac{{x {signed(b)}}}{{{n}}} = {int(total)}"
            k1, k2 = lcm // m, lcm // n
            steps = [St(f"უსჯ({m}, {n}) = {lcm}. ორივე მხარე გავამრავლოთ {lcm}-ზე, რომ მნიშვნელები გაქრეს:",
                        rf"{k1}\left(x {signed(-a)}\right) + {k2}\left(x {signed(b)}\right) = {lcm * int(total)}"),
                     St("გავხსნათ ფრჩხილები:", rf"{k1}x {signed(-k1 * a)} + {k2}x {signed(k2 * b)} = {lcm * int(total)}"),
                     St("გავამარტივოთ:", rf"{k1 + k2}x = {lcm * int(total) + k1 * a - k2 * b}"),
                     St(f"გავყოთ {k1 + k2}-ზე:", rf"x = {ltx(xv)}")]
        else:
            q = rng.randint(2, 7)
            xv = Fraction(nonzero(rng, -9, 9), q)
            if xv.denominator == 1:
                raise ValueError("retry")
            a, c = rng.sample(range(-9, 10), 2)
            if a - c == 0 or a == 0:
                raise ValueError("retry")
            k = (a - c) * xv
            # a x + b = c x + e with integer b, e:  e - b = (a - c) x
            if k.denominator != 1:
                raise ValueError("retry")
            b = rng.randint(-10, 10)
            e = b + int(k)
            lhs, rhs = a * x + b, c * x + e
            latex = f"{coef_term(a, first=True)} {signed(b)} = {coef_term(c, first=True)} {signed(e)}"
            steps = [St("უცნობიანი წევრები მარცხნივ, რიცხვები მარჯვნივ:", rf"{a - c}x = {e - b}"),
                     St(f"გავყოთ {a - c}-ზე (პასუხი წილადია — ეს ნორმალურია):", rf"x = \frac{{{e - b}}}{{{a - c}}} = {ltx(xv)}")]
        sub = sp.sympify(lhs).subs(x, sp.Rational(xv.numerator, xv.denominator))
        steps.append(St("შემოწმება: ჩავსვათ ნაპოვნი x საწყის განტოლებაში — ორივე მხარე ერთსა და იმავე რიცხვს იძლევა ✓", rf"\text{{მარცხენა}} = \text{{მარჯვენა}} = {L(sub)}"))
        steps.append(St("პასუხი:", f"x = {ltx(xv)}"))
        return self.make(
            prompt_ka="ამოხსენი განტოლება:", prompt_latex=latex, answer=num_spec(xv), answer_latex=f"x = {ltx(xv)}",
            answer_format="number", data={"eq": str(sp.sympify(lhs) - sp.sympify(rhs))},
            hints=[H("მიზანია x-ის „გამოყოფა“: ერთ მხარეს მხოლოდ x დარჩეს."),
                   H("ორივე მხარეს ერთი და იგივე მოქმედება ტოლობას არ არღვევს; წევრის გადატანისას ნიშანი იცვლება.", r"ax + b = 0 \Rightarrow x = -\frac{b}{a}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        sol = sp.solve(sp.sympify(p.data["eq"]), x)
        check(len(sol) == 1, f"solutions: {sol}")
        same(sol[0], sp.sympify(p.answer.value))


# ========================================================= quadratic equations
@register
class QuadraticEquation(Generator):
    id = "quadratic-equation"
    topic_id = "quadratic-equations"
    title_ka = "კვადრატული განტოლება"
    skills = ("discriminant", "quadratic-formula", "incomplete-quadratic")
    formula_refs = ("quadratic-formula", "vieta-theorem")

    def build(self, rng, d):
        if d == 1:
            k = rng.randint(1, 12)
            a = pick(rng, [1, 1, 2, 3])
            expr = a * x**2 - a * k * k
            latex = f"{poly_latex(a, 0, -a * k * k)} = 0"
            roots = [k, -k]
            steps = [St("არასრული განტოლებაა (b = 0). რიცხვი გადავიტანოთ მარჯვნივ:", rf"{coef_term(a, 'x^2', True)} = {a * k * k}"),
                     St(f"გავყოთ {a}-ზე:" if a != 1 else "მივიღეთ:", rf"x^2 = {k * k}"),
                     St("ორი ფესვი — დადებითი და უარყოფითი:", rf"x = \pm\sqrt{{{k * k}}} = \pm {k}")]
        elif d in (2, 3, 5):
            r1 = rng.randint(-9, 9)
            r2 = rng.randint(-9, 9)
            if r1 == r2:
                raise ValueError("retry")
            if d == 3:
                a = rng.randint(2, 4)
                q = pick(rng, [2, 3, 4])
                r2 = sp.Rational(nonzero(rng, -7, 7), q)
                if r2.q == 1:
                    raise ValueError("retry")
                expr = sp.expand(a * q * (x - r1) * (x - r2))
            else:
                expr = sp.expand((x - r1) * (x - r2))
            roots = [sp.Integer(r1), sp.sympify(r2)]
            A, B, C = [int(c) for c in sp.Poly(expr, x).all_coeffs()]
            if d == 5:
                # (x + s)(x + t) = k form, which expands to the same quadratic
                # (x+s)(x+t) = x^2 + (s+t)x + st, so choose s+t = B and k = st - C
                s = nonzero(rng, -6, 6)
                t = B - s
                k = s * t - C
                if t == 0 or k == 0:
                    raise ValueError("retry")
                latex = rf"(x {signed(s)})(x {signed(t)}) = {k}"
                steps = [St("ჯერ გავხსნათ ფრჩხილები და ყველაფერი ერთ მხარეს გადავიტანოთ:", f"{poly_latex(1, s + t, s * t)} = {k}"),
                         St("სტანდარტული სახე:", f"{poly_latex(A, B, C)} = 0")]
            else:
                latex = f"{poly_latex(A, B, C)} = 0"
                steps = []
            D = B * B - 4 * A * C
            sq = int(math.isqrt(D))
            steps += [St("ამოვწეროთ კოეფიციენტები:", rf"a = {A},\ b = {B},\ c = {C}"),
                      St("დისკრიმინანტი:", rf"D = ({B})^2 - 4\cdot {A}\cdot ({C}) = {D}"),
                      St(f"D > 0 — ორი ფესვი. √D = {sq}:", rf"x_{{1,2}} = \frac{{{-B} \pm {sq}}}{{{2 * A}}}"),
                      St("გამოვთვალოთ:", roots_latex(roots))]
        elif d == 4:
            while True:
                B = rng.randint(-10, 10)
                C = rng.randint(-10, 10)
                D = B * B - 4 * C
                if D > 0 and math.isqrt(D) ** 2 != D:
                    break
            A = 1
            expr = x**2 + B * x + C
            latex = f"{poly_latex(1, B, C)} = 0"
            roots = sp.solve(expr, x)
            simp = sp.sqrt(D)
            steps = [St("ამოვწეროთ კოეფიციენტები:", rf"a = 1,\ b = {B},\ c = {C}"),
                     St("დისკრიმინანტი:", rf"D = ({B})^2 - 4\cdot 1\cdot ({C}) = {D}"),
                     St("D სრული კვადრატი არ არის — ფესვები ირაციონალურია:", rf"x_{{1,2}} = \frac{{{-B} \pm {L(simp)}}}{{2}}"),
                     St("გავამარტივოთ:", roots_latex(roots))]
        else:
            a, b = rng.sample(range(1, 6), 2)
            expr = sp.expand((x**2 - a * a) * (x**2 - b * b))
            P, Q = -(a * a + b * b), a * a * b * b
            latex = f"x^4 {signed(P)}x^2 {signed(Q)} = 0"
            roots = [a, -a, b, -b]
            steps = [St("ბიკვადრატული განტოლებაა: შემოვიტანოთ t = x², t ≥ 0:", f"t^2 {signed(P)}t {signed(Q)} = 0"),
                     St("ვიეტით (ჯამი {s}, ნამრავლი {p}):".format(s=-P, p=Q), rf"t_1 = {a * a},\quad t_2 = {b * b}"),
                     St("დავბრუნდეთ x-ზე: x² = t:", rf"x = \pm {a},\quad x = \pm {b}")]
        steps.append(St("შემოწმება: ყოველი ფესვის ჩასმით განტოლება 0-ს იძლევა ✓"))
        steps.append(St("პასუხი:", roots_latex(roots)))
        return self.make(
            prompt_ka="ამოხსენი განტოლება:", prompt_latex=latex, answer=set_spec(roots), answer_latex=roots_latex(roots),
            answer_format="set", data={"expr": str(sp.expand(expr))},
            hints=[H("კვადრატული განტოლება ჯერ ax² + bx + c = 0 სახეზე უნდა იყოს." if d != 6 else "აქ x მხოლოდ ლუწ ხარისხებშია — სცადე ჩანაცვლება t = x²."),
                   H("ფესვების ფორმულა:", r"D = b^2 - 4ac,\qquad x_{1,2} = \frac{-b \pm \sqrt{D}}{2a}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        sol = sp.solve(sp.sympify(p.data["expr"]), x)
        expected = [sp.sympify(v) for v in p.answer.value.split(";")]
        check(len(sol) == len(expected), f"root count {sol} vs {expected}")
        for s in sol:
            check(any(sp.simplify(s - e) == 0 for e in expected), f"root {s} missing")


@register
class Vieta(Generator):
    id = "vieta"
    topic_id = "quadratic-equations"
    title_ka = "ვიეტის თეორემა"
    skills = ("vieta",)
    formula_refs = ("vieta-theorem",)

    def build(self, rng, d):
        r1, r2 = rng.randint(-9, 9), rng.randint(-9, 9)
        a = 1 if d in (1, 2, 4, 5) else rng.randint(2, 5)
        A, B, C = a, -a * (r1 + r2), a * r1 * r2
        eq = f"{poly_latex(A, B, C)} = 0"
        if r1 == r2 or C == 0:
            raise ValueError("retry")
        D = B * B - 4 * A * C
        if d in (1, 3):
            ans = sp.Rational(-B, A)
            prompt = "იპოვე განტოლების ფესვების ჯამი (ამოხსნის გარეშე):"
            steps = [St("ფესვები არსებობს:", rf"D = {D} > 0"), St("ვიეტის თეორემით:", rf"x_1 + x_2 = -\frac{{b}}{{a}} = -\frac{{{B}}}{{{A}}} = {L(ans)}")]
            data = {"want": "sum"}
        elif d == 2:
            ans = sp.Rational(C, A)
            prompt = "იპოვე განტოლების ფესვების ნამრავლი (ამოხსნის გარეშე):"
            steps = [St("ფესვები არსებობს:", rf"D = {D} > 0"), St("ვიეტის თეორემით:", rf"x_1 x_2 = \frac{{c}}{{a}} = \frac{{{C}}}{{{A}}} = {L(ans)}")]
            data = {"want": "product"}
        elif d == 4:
            ans = sp.Integer(r2)
            prompt = f"განტოლების ერთი ფესვია {r1}. იპოვე მეორე ფესვი."
            steps = [St("ფესვების ნამრავლი:", rf"x_1 x_2 = {C}"), St(f"ერთი ფესვი {r1}-ია:", rf"x_2 = \frac{{{C}}}{{{r1}}} = {r2}")]
            if r1 == 0:
                raise ValueError("retry")
            data = {"want": "other", "known": r1}
        elif d == 5:
            ans = sp.Integer(B)
            eq = f"x^2 + px {signed(C)} = 0"
            prompt = f"x² + px {'+' if C > 0 else '−'} {abs(C)} = 0 განტოლების ერთი ფესვია {r1}. იპოვე p."
            if r1 == 0:
                raise ValueError("retry")
            steps = [St("ნამრავლით ვპოულობთ მეორე ფესვს:", rf"x_2 = \frac{{{C}}}{{{r1}}} = {r2}"),
                     St("ჯამი = −p:", rf"{r1} + ({r2}) = -p \;\Rightarrow\; p = {B}")]
            data = {"want": "p", "known": r1, "C": C}
        else:
            ans = sp.Rational(B * B, A * A) - 2 * sp.Rational(C, A)
            prompt = "იპოვე x₁² + x₂², სადაც x₁ და x₂ განტოლების ფესვებია (ამოხსნის გარეშე)."
            s, pr = sp.Rational(-B, A), sp.Rational(C, A)
            steps = [St("ვიეტით:", rf"x_1 + x_2 = {L(s)},\quad x_1 x_2 = {L(pr)}"),
                     St("ჯამის კვადრატიდან:", r"x_1^2 + x_2^2 = (x_1 + x_2)^2 - 2x_1x_2"),
                     St("ჩავსვათ:", rf"\left({L(s)}\right)^2 - 2\cdot\left({L(pr)}\right) = {L(ans)}")]
            data = {"want": "squares"}
        data.update({"coefs": [A, B, C]})
        steps.append(St("პასუხი:", L(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=eq, answer=num_spec(ans), answer_latex=L(ans), answer_format="number", data=data,
            hints=[H("ვიეტის თეორემა ფესვების ჯამსა და ნამრავლს კოეფიციენტებით გამოსახავს."),
                   H("ვიეტის თეორემა:", r"x_1 + x_2 = -\frac{b}{a},\qquad x_1 x_2 = \frac{c}{a}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        if d["want"] == "p":
            pp = sp.Symbol("p")
            sol = sp.solve(sp.sympify(d["known"]) ** 2 + pp * d["known"] + d["C"], pp)
            same(sol[0], sp.sympify(p.answer.value))
            return
        A, B, C = d["coefs"]
        r = sp.solve(A * x**2 + B * x + C, x)
        check(len(r) == 2, "two roots expected")
        v = {"sum": r[0] + r[1], "product": r[0] * r[1], "squares": r[0]**2 + r[1]**2,
             "other": next((t for t in r if t != d.get("known")), None)}[d["want"]]
        same(v, sp.sympify(p.answer.value))


# =================================================== short multiplication
@register
class ShortMultiplication(Generator):
    id = "short-multiplication"
    topic_id = "short-multiplication"
    title_ka = "შემოკლებული გამრავლების ფორმულები"
    skills = ("square-of-sum", "difference-of-squares", "cubes")
    formula_refs = ("square-of-sum", "difference-of-squares", "sum-difference-of-cubes")

    def build(self, rng, d):
        if d in (1, 2, 3):
            a = 1 if d < 3 else rng.randint(2, 5)
            b = nonzero(rng, -9, 9)
            k = 2 * a * b
            sq = f"({coef_term(a, 'x', True)} {signed(b)})^2"
            if d == 2:
                latex = rf"{sq} = {coef_term(a * a, 'x^2', True)} + kx {signed(b * b)}"
                prompt = "იპოვე k:"
            else:
                latex = rf"{sq} = {coef_term(a * a, 'x^2', True)} + kx + {b * b}"
                prompt = "იპოვე k:"
            ans = sp.Integer(k)
            steps = [St("ჯამის (სხვაობის) კვადრატი:", r"(m + n)^2 = m^2 + 2mn + n^2"),
                     St("შუა წევრი არის „გაორკეცებული ნამრავლი“:", rf"2\cdot {coef_term(a, 'x', True)}\cdot ({b}) = {k}x"),
                     St("ესე იგი:", rf"k = {k}")]
            data = {"type": "k", "expr": str((a * x + b) ** 2), "known": str(a * a * x**2 + b * b)}
        elif d == 4:
            n = pick(rng, [20, 30, 40, 50, 60, 70, 80, 90, 100])
            m = rng.randint(1, 4)
            latex = rf"{n - m}\cdot {n + m}"
            prompt = "გამოთვალე ფორმულის გამოყენებით:"
            ans = sp.Integer(n * n - m * m)
            steps = [St("ჩავწეროთ (a − b)(a + b) სახით:", rf"({n} - {m})({n} + {m})"),
                     St("კვადრატების სხვაობით:", rf"{n}^2 - {m}^2 = {n * n} - {m * m} = {n * n - m * m}")]
            data = {"type": "num", "py": f"{n - m}*{n + m}"}
        elif d == 5:
            a = rng.randint(51, 199)
            b = a - pick(rng, [2, 4, 6, 8, 10])
            latex = f"{a}^2 - {b}^2"
            prompt = "გამოთვალე ფორმულის გამოყენებით:"
            ans = sp.Integer(a * a - b * b)
            steps = [St("კვადრატების სხვაობა:", rf"({a} - {b})({a} + {b})"),
                     St("გამოვთვალოთ:", rf"{a - b}\cdot {a + b} = {a * a - b * b}")]
            data = {"type": "num", "py": f"{a}**2 - {b}**2"}
        else:
            a, b = rng.randint(2, 9), rng.randint(1, 8)
            sgn = pick(rng, [1, -1])
            if sgn < 0 and a == b:
                raise ValueError("retry")
            latex = (rf"\frac{{a^3 + b^3}}{{a + b}},\quad a = {a},\ b = {b}" if sgn > 0
                     else rf"\frac{{a^3 - b^3}}{{a - b}},\quad a = {a},\ b = {b}")
            prompt = "გამოთვალე (ჯერ შეკვეცე ფორმულით):"
            ans = sp.Integer(a * a - sgn * a * b + b * b)
            steps = [St("კუბების " + ("ჯამი" if sgn > 0 else "სხვაობა") + " მამრავლებად:",
                        r"a^3 + b^3 = (a + b)(a^2 - ab + b^2)" if sgn > 0 else r"a^3 - b^3 = (a - b)(a^2 + ab + b^2)"),
                     St("შევკვეცოთ:", r"a^2 - ab + b^2" if sgn > 0 else r"a^2 + ab + b^2"),
                     St("ჩავსვათ:", rf"{a * a} {'-' if sgn > 0 else '+'} {a * b} + {b * b} = {ans}")]
            data = {"type": "num", "py": f"({a}**3 {'+' if sgn > 0 else '-'} {b}**3)/({a} {'+' if sgn > 0 else '-'} {b})"}
        steps.append(St("პასუხი:", L(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=L(ans), answer_format="integer", data=data,
            hints=[H("გამოიყენე შემოკლებული გამრავლების ფორმულა."),
                   H("ფორმულები:", r"(a \pm b)^2 = a^2 \pm 2ab + b^2,\qquad a^2 - b^2 = (a - b)(a + b)"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        if d["type"] == "k":
            diff = sp.expand(sp.sympify(d["expr"]) - sp.sympify(d["known"]))
            same(diff.coeff(x, 1), sp.sympify(p.answer.value))
        else:
            same(sp.sympify(d["py"]), sp.sympify(p.answer.value))


@register
class Factoring(Generator):
    id = "factoring"
    topic_id = "factoring"
    title_ka = "მამრავლებად დაშლა"
    skills = ("factor-trinomial", "common-factor", "grouping")
    formula_refs = ("quadratic-factorization", "difference-of-squares")

    def build(self, rng, d):
        if d in (1, 2, 3):
            r1, r2 = rng.randint(-9, 9), rng.randint(-9, 9)
            if r1 == r2 or 0 in (r1, r2):
                raise ValueError("retry")
            a = 1 if d < 3 else rng.randint(2, 4)
            A, B, C = [int(c) for c in sp.Poly(sp.expand(a * (x - r1) * (x - r2)), x).all_coeffs()]
            latex = rf"{poly_latex(A, B, C)} = {'' if a == 1 else str(a)}(x {signed(-r1)})(x + m)"
            prompt = "იპოვე m:"
            ans = sp.Integer(-r2)
            steps = [St("სამწევრის ფესვები ვიპოვოთ (ვიეტით ან ფორმულით):", rf"x_1 = {r1},\quad x_2 = {r2}"),
                     St("დაშლის ფორმულით:", rf"{poly_latex(A, B, C)} = {'' if a == 1 else str(a)}(x {signed(-r1)})(x {signed(-r2)})"),
                     St("შევადაროთ:", rf"x + m = x {signed(-r2)} \;\Rightarrow\; m = {-r2}")]
            data = {"poly": str(A * x**2 + B * x + C), "a": a, "r1": r1}
        elif d == 4:
            g = rng.randint(2, 6)
            u, v = rng.randint(1, 5), nonzero(rng, -9, 9)
            if math.gcd(u, abs(v)) != 1:
                raise ValueError("retry")
            latex = rf"{poly_latex(g * u, g * v, 0)} = {g}x({coef_term(u, 'x', True)} + m)"
            prompt = "გამოიტანე საერთო მამრავლი და იპოვე m:"
            ans = sp.Integer(v)
            steps = [St(f"ორივე წევრი იყოფა {g}x-ზე:", rf"{poly_latex(g * u, g * v, 0)} = {g}x\left({coef_term(u, 'x', True)} {signed(v)}\right)"),
                     St("შევადაროთ:", rf"m = {v}")]
            data = {"poly": str(g * u * x**2 + g * v * x), "check": f"{g}*x*({u}*x + m)"}
        else:
            r1, r2 = rng.sample(range(1, 8), 2)
            a = rng.randint(1, 6)
            poly = sp.expand((x - a) * (x - r1) * (x + r1)) if d == 5 else sp.expand((x + a) * (x**2 - r1 * r1))
            coefs = [int(c) for c in sp.Poly(poly, x).all_coeffs()]
            latex = f"{poly_latex(*coefs)} = 0"
            prompt = "ამოხსენი განტოლება (დაჯგუფებით):"
            roots = sp.solve(poly, x)
            c3, c2, c1, c0 = coefs
            lin = -a if d == 5 else a
            steps = [St("დავაჯგუფოთ პირველი ორი და ბოლო ორი წევრი:", rf"x^2\left(x {signed(lin)}\right) {signed(-r1 * r1)}\left(x {signed(lin)}\right) = 0"),
                     St("საერთო მამრავლი:", rf"\left(x {signed(lin)}\right)\left(x^2 - {r1 * r1}\right) = 0"),
                     St("ნამრავლი ნულია, როცა ერთ-ერთი მამრავლი ნულია:", rf"x = {-lin},\quad x^2 = {r1 * r1} \Rightarrow x = \pm {r1}")]
            steps.append(St("პასუხი:", roots_latex(roots)))
            return self.make(
                prompt_ka=prompt, prompt_latex=latex, answer=set_spec(roots), answer_latex=roots_latex(roots), answer_format="set",
                data={"poly": str(poly), "roots": True},
                hints=[H("4 წევრი — სცადე დაჯგუფება წყვილებად."),
                       H("ორივე წყვილიდან ერთი და იგივე ფრჩხილი უნდა „გამოვიდეს“; შემდეგ კვადრატების სხვაობა.", r"a^2 - b^2 = (a - b)(a + b)"),
                       first_hint(steps)],
                steps=steps)
        steps.append(St("პასუხი:", f"m = {ans}"))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=f"m = {ans}", answer_format="integer", data=data,
            hints=[H("დაშლის შემდეგ მარჯვენა მხარე გახსენი — მარცხენა უნდა მიიღო."),
                   H("კვადრატული სამწევრის დაშლა:", r"ax^2 + bx + c = a(x - x_1)(x - x_2)"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        if d.get("roots"):
            sol = sp.solve(sp.sympify(d["poly"]), x)
            expected = [sp.sympify(v) for v in p.answer.value.split(";")]
            check(len(sol) == len(expected) and all(any(sp.simplify(s - e) == 0 for e in expected) for s in sol), "roots differ")
            return
        m = sp.sympify(p.answer.value)
        if "check" in d:
            rhs = sp.sympify(d["check"], locals={"x": x, "m": m})
        else:
            rhs = d["a"] * (x - d["r1"]) * (x + m)
        same(sp.expand(rhs - sp.sympify(d["poly"])), 0)


# ================================================================== systems
@register
class LinearSystem(Generator):
    id = "linear-system"
    topic_id = "systems-of-equations"
    title_ka = "განტოლებათა სისტემა"
    skills = ("substitution", "elimination")

    def build(self, rng, d):
        xv, yv = rng.randint(-8, 9), rng.randint(-8, 9)
        if d == 6:
            xv, yv = rng.randint(2, 15), rng.randint(2, 15)
            p1, p2 = rng.sample([2, 3, 4, 5, 6, 8, 10], 2)
            total, money = xv + yv, p1 * xv + p2 * yv
            prompt = (f"კინოში შეიძინეს {total} ბილეთი: საბავშვო {p1} ლარად და ზრდასრულის {p2} ლარად. "
                      f"სულ გადაიხადეს {money} ლარი. რამდენი საბავშვო და რამდენი ზრდასრულის ბილეთი იყიდეს? (ჩაწერე რიგით: საბავშვო; ზრდასრული)")
            eqs = [(1, 1, total), (p1, p2, money)]
            latex = rf"\begin{{cases}} x + y = {total} \\ {p1}x + {p2}y = {money} \end{{cases}}"
        else:
            if d == 1:
                eqs = [(1, 1, xv + yv), (1, -1, xv - yv)]
            elif d == 2:
                a = rng.randint(2, 5)
                eqs = [(a, 1, a * xv + yv), (1, -1, xv - yv)]
            else:
                while True:
                    a1, b1, a2, b2 = [nonzero(rng, -6 if d >= 4 else 1, 6) for _ in range(4)]
                    if a1 * b2 - a2 * b1 != 0:
                        break
                eqs = [(a1, b1, a1 * xv + b1 * yv), (a2, b2, a2 * xv + b2 * yv)]
            prompt = "ამოხსენი სისტემა (პასუხი ჩაწერე რიგით: x; y):"
            rows = [f"{coef_term(a, 'x', True)} {coef_term(b, 'y')} = {c}" for a, b, c in eqs]
            latex = rf"\begin{{cases}} {rows[0]} \\ {rows[1]} \end{{cases}}"
        (a1, b1, c1), (a2, b2, c2) = eqs
        # elimination of y
        k1, k2 = b2, b1
        ex_a, ex_c = a1 * k1 - a2 * k2, c1 * k1 - c2 * k2
        steps = []
        if b1 == b2:
            steps.append(St("y-ის კოეფიციენტები ტოლია — მეორე განტოლება გამოვაკლოთ პირველს, y გაქრება:", rf"{a1 - a2}x = {c1 - c2}"))
        elif b1 == -b2:
            steps.append(St("y-ის კოეფიციენტები საპირისპიროა — განტოლებები შევკრიბოთ, y გაქრება:", rf"{a1 + a2}x = {c1 + c2}"))
        else:
            steps.append(St(f"y რომ გაქრეს, პირველი გავამრავლოთ {k1}-ზე, მეორე — {k2}-ზე და გამოვაკლოთ:", rf"{ex_a}x = {ex_c}"))
        steps.append(St("აქედან x:", rf"x = {xv}"))
        steps.append(St("ჩავსვათ პირველ განტოლებაში და ვიპოვოთ y:", rf"{a1}\cdot({xv}) + {b1}y = {c1} \;\Rightarrow\; y = {yv}"))
        steps.append(St("შემოწმება მეორე განტოლებაში ✓", rf"{a2}\cdot({xv}) + {b2}\cdot({yv}) = {c2}"))
        steps.append(St("პასუხი:", rf"x = {xv},\ y = {yv}"))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=AnswerSpec("tuple", f"{xv}; {yv}"), answer_latex=rf"({xv};\ {yv})",
            answer_format="tuple", data={"eqs": [list(e) for e in eqs]},
            hints=[H("შეეცადე ერთ-ერთი უცნობი „გააქრო“ — შეკრებით ან ჩასმით."),
                   H("შეკრების ხერხი: განტოლებები ისე გაამრავლე, რომ y-ის კოეფიციენტები საპირისპირო გახდეს, შემდეგ შეკრიბე."),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        (a1, b1, c1), (a2, b2, c2) = p.data["eqs"]
        sol = sp.solve([a1 * x + b1 * y - c1, a2 * x + b2 * y - c2], [x, y], dict=True)
        check(len(sol) == 1, "unique solution expected")
        xv, yv = [sp.sympify(t) for t in p.answer.value.split(";")]
        same(sol[0][x], xv)
        same(sol[0][y], yv)


# ============================================================== inequalities
@register
class Inequality(Generator):
    id = "inequality"
    topic_id = "inequalities"
    title_ka = "უტოლობები"
    skills = ("linear-inequality", "sign-flip", "interval-method")

    def build(self, rng, d):
        if d <= 4:
            a, c = rng.sample(range(-7, 8), 2)
            if a - c == 0:
                raise ValueError("retry")
            if d <= 2:
                c = 0
                a = rng.randint(2, 9) if d == 1 else -rng.randint(2, 9)
            b, e = rng.randint(-12, 12), rng.randint(-12, 12)
            op = pick(rng, [">", "<", r"\ge", r"\le"])
            # (a - c) x  op  e - b
            k, r = a - c, sp.Rational(e - b, a - c)
            flip = k < 0
            final_op = {">": "<", "<": ">", r"\ge": r"\le", r"\le": r"\ge"}[op] if flip else op
            if final_op in (">", r"\ge"):
                ans = sp.floor(r) + 1 if (final_op == ">" and r == sp.floor(r)) else sp.ceiling(r)
                want = "უმცირესი"
            else:
                ans = sp.ceiling(r) - 1 if (final_op == "<" and r == sp.ceiling(r)) else sp.floor(r)
                want = "უდიდესი"
            lhs = f"{coef_term(a, first=True)} {signed(b)}" if b else coef_term(a, first=True)
            rhs = (f"{coef_term(c, first=True)} {signed(e)}" if c else str(e))
            latex = f"{lhs} {op} {rhs}"
            prompt = f"იპოვე უტოლობის {want} მთელი ამონახსნი:"
            steps = [St("უცნობი მარცხნივ, რიცხვები მარჯვნივ:", f"{k}x {op} {e - b}")]
            if flip:
                steps.append(St(f"ვყოფთ უარყოფით რიცხვზე ({k}) — უტოლობის ნიშანი შებრუნდება!", rf"x {final_op} {L(r)}"))
            else:
                steps.append(St(f"ვყოფთ დადებით რიცხვზე ({k}) — ნიშანი არ იცვლება:", rf"x {final_op} {L(r)}"))
            steps.append(St(f"{want} მთელი რიცხვი, რომელიც ამ პირობას აკმაყოფილებს:", str(ans)))
            data = {"ineq": f"{a}*x + {b} - ({c}*x + {e})", "op": op, "want": "min" if want == "უმცირესი" else "max"}
        else:
            r1, r2 = sorted(rng.sample(range(-8, 9), 2))
            strict = rng.random() < 0.5 if d == 6 else True
            op = "<" if strict else r"\le"
            rel = op
            A, B, C = [int(t) for t in sp.Poly(sp.expand((x - r1) * (x - r2)), x).all_coeffs()]
            latex = f"{poly_latex(A, B, C)} {op} 0"
            count = (r2 - r1 - 1) if strict else (r2 - r1 + 1)
            ans = sp.Integer(count)
            prompt = "რამდენი მთელი რიცხვი აკმაყოფილებს უტოლობას?"
            steps = [St("ვიპოვოთ ფესვები:", rf"x_1 = {r1},\quad x_2 = {r2}"),
                     St("პარაბოლის შტოები ზემოთაა (a > 0), ამიტომ ფუნქცია უარყოფითია ფესვებს შორის:", rf"{r1} {rel} x {rel} {r2}"),
                     St("მთელი რიცხვები ამ შუალედში:", f"{count}")]
            data = {"r": [r1, r2], "strict": strict}
        steps.append(St("პასუხი:", str(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=str(ans), answer_format="integer", data=data,
            hints=[H("უტოლობა ამოიხსნება განტოლების მსგავსად, ერთი განსხვავებით — უარყოფით რიცხვზე გამრავლება/გაყოფა ნიშანს აბრუნებს." if d <= 4
                     else "კვადრატული უტოლობისთვის იპოვე ფესვები და დაადგინე, სად არის ფუნქცია უარყოფითი."),
                   H("ინტერვალების მეთოდი: ნიშანი იცვლება ფესვებზე." if d > 4 else "x-ს მოაგროვე ერთ მხარეს, შემდეგ გაყავი x-ის კოეფიციენტზე."),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        ans = int(sp.sympify(p.answer.value))
        if "ineq" in d:
            f = sp.sympify(d["ineq"])
            rel = {">": lambda v: v > 0, "<": lambda v: v < 0, r"\ge": lambda v: v >= 0, r"\le": lambda v: v <= 0}[d["op"]]
            ok = [t for t in range(-200, 201) if rel(f.subs(x, t))]
            check(ok, "no integer solutions")
            same(min(ok) if d["want"] == "min" else max(ok), ans)
        else:
            r1, r2 = d["r"]
            f = (x - r1) * (x - r2)
            cnt = sum(1 for t in range(-50, 51) if (f.subs(x, t) < 0 if d["strict"] else f.subs(x, t) <= 0))
            same(cnt, ans)


# ============================================================ absolute value
@register
class AbsEquation(Generator):
    id = "abs-equation"
    topic_id = "absolute-value"
    title_ka = "მოდულიანი განტოლება"
    skills = ("abs-definition", "extraneous-roots")
    formula_refs = ("absolute-value",)

    def build(self, rng, d):
        if d == 1:
            a, b = rng.randint(-9, 9), rng.randint(-9, 9)
            ans = sp.Integer(abs(a) + abs(b))
            prompt, latex = "გამოთვალე:", rf"|{a}| + |{b}|"
            steps = [St("მოდული — მანძილი 0-მდე, ყოველთვის არაუარყოფითი:", rf"|{a}| = {abs(a)},\quad |{b}| = {abs(b)}"),
                     St("შევკრიბოთ:", str(ans))]
            steps.append(St("პასუხი:", str(ans)))
            return self.make(prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=str(ans),
                             answer_format="integer", data={"py": f"Abs({a}) + Abs({b})"},
                             hints=[H("მოდული უარყოფით რიცხვს ნიშანს უცვლის, დადებითს — არა."), H("მოდულის განმარტება: |a| = a, როცა a ≥ 0, და |−a| = a."),
                                    first_hint(steps)], steps=steps)
        if d in (2, 3, 4):
            a = 1 if d == 2 else rng.randint(2, 5)
            b = rng.randint(-9, 9)
            c = rng.randint(1, 12)
            sols = [sp.Rational(c - b, a), sp.Rational(-c - b, a)]
            if d == 4:
                # |a x + b| + k = m
                k = rng.randint(1, 9)
                latex = rf"|{coef_term(a, first=True)} {signed(b)}| + {k} = {c + k}"
                pre = [St(f"მოდული მარტო დავტოვოთ (გამოვაკლოთ {k}):", rf"|{coef_term(a, first=True)} {signed(b)}| = {c}")]
            else:
                latex = rf"|{coef_term(a, first=True)} {signed(b)}| = {c}"
                pre = []
            steps = pre + [St(f"მოდული {c}-ია, ესე იგი შიგნით ან {c} დგას, ან −{c}:", rf"{coef_term(a, first=True)} {signed(b)} = {c}\quad\text{{ან}}\quad {coef_term(a, first=True)} {signed(b)} = -{c}"),
                           St("ამოვხსნათ ორივე:", roots_latex(sols))]
            data = {"eq": f"Abs({a}*x + {b}) - {c}"}
        else:
            # |x - a| = x + b  or |2x - a| = x + b : one root may be extraneous
            k = 1 if d == 5 else 2
            a = rng.randint(-6, 8)
            b = rng.randint(-6, 6)
            cand = [sp.Rational(a + b, k - 1) if k != 1 else None, sp.Rational(a - b, k + 1)]
            # case 1: k x - a = x + b  → (k-1)x = a + b
            sols = []
            notes = []
            if k == 1:
                if a + b != 0:
                    notes.append("შემთხვევა 1 (x − a = x + b) ამონახსნს არ იძლევა.")
                else:
                    raise ValueError("retry")  # identity case: infinitely many — avoid
            for c in cand:
                if c is None:
                    continue
                if c + b >= 0 and abs(k * c - a) == c + b:
                    sols.append(c)
            if not sols:
                raise ValueError("retry")
            latex = rf"|{coef_term(k, first=True)} {signed(-a)}| = x {signed(b)}"
            steps = [St("მოდული არაუარყოფითია, ამიტომ მარჯვენა მხარე ≥ 0 უნდა იყოს:", rf"x {signed(b)} \ge 0"),
                     St("ორი შემთხვევა:", rf"{coef_term(k, first=True)} {signed(-a)} = x {signed(b)}\quad\text{{ან}}\quad {coef_term(k, first=True)} {signed(-a)} = -(x {signed(b)})"),
                     St("ამოვხსნათ და შევამოწმოთ პირობა x + b ≥ 0 (უცხო ფესვებს ვაგდებთ):", roots_latex(sols))]
            data = {"eq": f"Abs({k}*x - {a}) - (x + {b})"}
        sols = sorted(set(sols), key=float)
        steps.append(St("შემოწმება: ყოველი ფესვის ჩასმით ორივე მხარე ტოლდება ✓"))
        steps.append(St("პასუხი:", roots_latex(sols)))
        return self.make(
            prompt_ka="ამოხსენი განტოლება:", prompt_latex=latex, answer=set_spec(sols), answer_latex=roots_latex(sols),
            answer_format="set", data=data,
            hints=[H("|A| = c (c > 0) ნიშნავს: A = c ან A = −c."),
                   H("თუ მარჯვენა მხარე x-ს შეიცავს, ბოლოს აუცილებლად შეამოწმე ფესვები — მოდული უარყოფითს ვერ უდრის."),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        if "py" in p.data:
            same(sp.sympify(p.data["py"]), sp.sympify(p.answer.value))
            return
        xr = sp.Symbol("x", real=True)
        f = sp.sympify(p.data["eq"]).subs(x, xr)
        sol = sp.solve(f, xr)
        expected = [sp.sympify(v) for v in p.answer.value.split(";")]
        check(len(sol) == len(expected) and all(any(sp.simplify(s - e) == 0 for e in expected) for s in sol), f"{sol} vs {expected}")


# ================================================================ logarithms
@register
class Logarithms(Generator):
    id = "logarithms"
    topic_id = "logarithms"
    title_ka = "ლოგარითმები"
    skills = ("log-definition", "log-properties", "change-of-base", "log-equation")
    formula_refs = ("logarithm-definition", "logarithm-properties", "change-of-base")

    def build(self, rng, d):
        a = pick(rng, [2, 3, 5]) if d != 3 else pick(rng, [2, 3, 5, 10])
        if d == 1:
            n = rng.randint(1, 5 if a == 2 else 4)
            ans = sp.Integer(n)
            latex = rf"\log_{{{a}}} {a ** n}"
            steps = [St(f"ვეძებთ მაჩვენებელს: {a} რომელ ხარისხში იძლევა {a ** n}-ს?", rf"{a}^{{{n}}} = {a ** n}")]
            py = f"log({a**n}, {a})"
        elif d == 2:
            n = rng.randint(1, 4)
            ans = sp.Integer(-n)
            latex = rf"\log_{{{a}}} \frac{{1}}{{{a ** n}}}"
            steps = [St("წილადი — უარყოფითი მაჩვენებელი:", rf"\frac{{1}}{{{a ** n}}} = {a}^{{-{n}}}"),
                     St("ლოგარითმი — მაჩვენებელი:", rf"\log_{{{a}}} {a}^{{-{n}}} = -{n}")]
            py = f"log(Rational(1, {a**n}), {a})"
        elif d == 3:
            n = rng.randint(2, 4 if a != 10 else 3)
            u = pick(rng, [q for q in range(2, a ** n) if (a ** n) % q == 0 and q != 1])
            v = a ** n // u
            ans = sp.Integer(n)
            fn = "lg" if a == 10 else rf"\log_{{{a}}}"
            latex = rf"{fn} {u} + {fn} {v}"
            steps = [St("ლოგარითმების ჯამი = ნამრავლის ლოგარითმი:", rf"{fn} ({u}\cdot {v}) = {fn} {a ** n}"),
                     St("გამოვთვალოთ:", rf"{fn} {a ** n} = {n}")]
            py = f"log({u}, {a}) + log({v}, {a})"
        elif d == 4:
            n = rng.randint(1, 4)
            v = rng.randint(2, 7)
            u = v * a ** n
            ans = sp.Integer(n)
            latex = rf"\log_{{{a}}} {u} - \log_{{{a}}} {v}"
            steps = [St("ლოგარითმების სხვაობა = განაყოფის ლოგარითმი:", rf"\log_{{{a}}} \frac{{{u}}}{{{v}}} = \log_{{{a}}} {a ** n}"),
                     St("გამოვთვალოთ:", rf"\log_{{{a}}} {a ** n} = {n}")]
            py = f"log({u}, {a}) - log({v}, {a})"
        elif d == 5:
            k, m = rng.randint(2, 3), rng.randint(1, 6)
            ans = sp.Rational(m, k)
            latex = rf"\log_{{{a ** k}}} {a ** m}"
            steps = [St(f"ორივე {a}-ის ხარისხია — გადავიდეთ {a} ფუძეზე:", rf"\frac{{\log_{{{a}}} {a ** m}}}{{\log_{{{a}}} {a ** k}}} = \frac{{{m}}}{{{k}}}")]
            if math.gcd(m, k) > 1:
                steps.append(St("შევკვეცოთ:", L(ans)))
            py = f"log({a**m}, {a**k})"
        else:
            n = rng.randint(1, 4)
            b = rng.randint(-9, 9)
            xv = a ** n - b
            ans = sp.Integer(xv)
            latex = rf"\log_{{{a}}} (x {signed(b)}) = {n}"
            steps = [St("დასაშვები მნიშვნელობები:", rf"x {signed(b)} > 0"),
                     St("განმარტებით:", rf"x {signed(b)} = {a}^{{{n}}} = {a ** n}"),
                     St("ამოვხსნათ:", rf"x = {xv}"),
                     St("შემოწმება", f"x {'+' if b >= 0 else '−'} {abs(b)} = {a ** n} > 0 ✓")]
            py = None
        steps.append(St("პასუხი:", L(ans)))
        return self.make(
            prompt_ka="ამოხსენი განტოლება:" if d == 6 else "გამოთვალე:", prompt_latex=latex, answer=num_spec(ans), answer_latex=L(ans),
            answer_format="number", data={"py": py, "eq": f"log(x + {b}, {a}) - {n}" if d == 6 else None},
            hints=[H("ლოგარითმი — მაჩვენებელი: log_a b = c ნიშნავს aᶜ = b."),
                   H("თვისებები:", r"\log_a x + \log_a y = \log_a xy,\quad \log_a x - \log_a y = \log_a\frac{x}{y},\quad \log_a b = \frac{\log_c b}{\log_c a}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        if p.data["py"]:
            v = sp.nsimplify(sp.N(sp.sympify(p.data["py"]), 40), rational=True)
            same(v, sp.sympify(p.answer.value))
        else:
            xr = sp.Symbol("x", positive=True)
            sol = sp.solve(sp.sympify(p.data["eq"]).subs(x, xr), xr)
            check(len(sol) == 1, "one solution")
            same(sol[0], sp.sympify(p.answer.value))


@register
class ExponentialEquation(Generator):
    id = "exponential-equation"
    topic_id = "exponential"
    title_ka = "მაჩვენებლიანი განტოლება"
    skills = ("same-base", "substitution")
    formula_refs = ("power-properties",)

    def build(self, rng, d):
        a = pick(rng, [2, 3, 5])
        if d == 1:
            n = rng.randint(1, 5 if a == 2 else 3)
            latex, eq = rf"{a}^x = {a ** n}", f"{a}**x - {a ** n}"
            sols = [sp.Integer(n)]
            steps = [St("მარჯვენა მხარე ჩავწეროთ იმავე ფუძით:", rf"{a}^x = {a}^{{{n}}}"), St("ფუძეები ტოლია — ტოლია მაჩვენებლებიც:", f"x = {n}")]
        elif d == 2:
            n, b = rng.randint(1, 4), rng.randint(-4, 4)
            latex, eq = rf"{a}^{{x {signed(b)}}} = {a ** n}", f"{a}**(x + {b}) - {a ** n}"
            sols = [sp.Integer(n - b)]
            steps = [St("ერთი ფუძე:", rf"{a}^{{x {signed(b)}}} = {a}^{{{n}}}"), St("მაჩვენებლები ტოლია:", rf"x {signed(b)} = {n} \;\Rightarrow\; x = {n - b}")]
        elif d == 3:
            n = rng.randint(1, 4)
            latex, eq = rf"\left(\frac{{1}}{{{a}}}\right)^x = {a ** n}", f"(1/{a})**x - {a ** n}"
            sols = [sp.Integer(-n)]
            steps = [St("გამოვიყენოთ 1/a = a⁻¹ — მარცხენა მხარეც იმავე ფუძით ჩაიწერება:", rf"{a}^{{-x}} = {a}^{{{n}}}"), St("მაჩვენებლები:", rf"-x = {n} \;\Rightarrow\; x = {-n}")]
        elif d == 4:
            base, target = pick(rng, [(4, 2), (8, 2), (9, 3), (25, 5), (27, 3)])
            kb = round(math.log(base, target))
            m = rng.randint(1, 6)
            ans = sp.Rational(m, kb)
            latex, eq = rf"{base}^x = {target ** m}", f"{base}**x - {target ** m}"
            sols = [ans]
            steps = [St(f"ორივე მხარე {target}-ის ხარისხია:", rf"{target}^{{{kb}x}} = {target}^{{{m}}}"),
                     St("მაჩვენებლები:", rf"{kb}x = {m} \;\Rightarrow\; x = {L(ans)}")]
        elif d == 5:
            n = rng.randint(0, 3)
            k = rng.randint(1, 2)
            total = (a ** k + 1) * a ** n
            latex, eq = rf"{a}^{{x+{k}}} + {a}^x = {total}", f"{a}**(x+{k}) + {a}**x - {total}"
            sols = [sp.Integer(n)]
            steps = [St(f"გამოვიტანოთ {a}^x:", rf"{a}^x\left({a}^{{{k}}} + 1\right) = {total} \;\Rightarrow\; {a}^x\cdot {a ** k + 1} = {total}"),
                     St(f"გავყოთ {a ** k + 1}-ზე:", rf"{a}^x = {a ** n}"), St("მაჩვენებელი:", f"x = {n}")]
        else:
            m, n = rng.sample(range(0, 4), 2)
            s, pr = a ** m + a ** n, a ** m * a ** n
            latex, eq = rf"{a}^{{2x}} - {s}\cdot {a}^x + {pr} = 0", f"{a}**(2*x) - {s}*{a}**x + {pr}"
            sols = sorted([sp.Integer(m), sp.Integer(n)])
            steps = [St(f"ჩანაცვლება t = {a}^x (t > 0):", f"t^2 - {s}t + {pr} = 0"),
                     St("ვიეტით:", rf"t_1 = {a ** min(m, n)},\quad t_2 = {a ** max(m, n)}"),
                     St(f"დავბრუნდეთ: {a}^x = t:", rf"x = {min(m, n)},\quad x = {max(m, n)}")]
        steps.append(St("პასუხი:", roots_latex(sols)))
        spec = set_spec(sols) if len(sols) > 1 else num_spec(sols[0])
        return self.make(
            prompt_ka="ამოხსენი განტოლება:", prompt_latex=latex, answer=spec, answer_latex=roots_latex(sols),
            answer_format="set" if len(sols) > 1 else "number", data={"eq": eq},
            hints=[H("მიიყვანე ორივე მხარე ერთსა და იმავე ფუძეზე."),
                   H("თუ aᵐ = aⁿ, მაშინ m = n. რთულ შემთხვევაში — ჩანაცვლება t = aˣ."),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        xr = sp.Symbol("x", real=True)
        f = sp.sympify(p.data["eq"]).subs(x, xr)
        expected = [sp.sympify(v) for v in p.answer.value.split(";")]
        for e in expected:
            check(abs(complex(sp.N(f.subs(xr, e), 30))) < 1e-20, f"{e} is not a root")
        sol = sp.solve(f, xr)
        real = [s for s in sol if s.is_real]
        check(len(real) == len(expected), f"root count {real} vs {expected}")
