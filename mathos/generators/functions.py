"""Generators: linear and quadratic functions."""

from __future__ import annotations

import sympy as sp

from mathos.generators.algebra import poly_latex
from mathos.generators.base import AnswerSpec, Generator, H, St, check, ltx, nonzero, num_spec, pick, same, first_hint
from mathos.generators.registry import register

x = sp.Symbol("x")


def lin_latex(k, b) -> str:
    k, b = sp.Rational(k), sp.Rational(b)
    head = {1: "x", -1: "-x"}.get(k, f"{ltx(k)}x") if k != 0 else ""
    if b == 0:
        return head or "0"
    tail = ltx(abs(b))
    if not head:
        return ltx(b)
    return f"{head} {'+' if b > 0 else '-'} {tail}"


@register
class LinearFunction(Generator):
    id = "linear-function"
    topic_id = "linear-function"
    title_ka = "წრფივი ფუნქცია"
    skills = ("evaluate", "slope-from-points", "intersection", "zero")
    formula_refs = ("linear-function",)

    def build(self, rng, d):
        k, b = nonzero(rng, -6, 6), rng.randint(-10, 10)
        f = lin_latex(k, b)
        if d == 1:
            x0 = rng.randint(-6, 6)
            prompt, latex = f"მოცემულია ფუნქცია. იპოვე f({x0}).", f"f(x) = {f}"
            ans = sp.Integer(k * x0 + b)
            steps = [St("x-ის ნაცვლად ჩავსვათ " + str(x0) + ":", rf"f({x0}) = {k}\cdot({x0}) {'+' if b >= 0 else '-'} {abs(b)} = {ans}")]
            data = {"kind": "eval", "k": k, "b": b, "x0": x0}
        elif d == 2:
            prompt, latex = "იპოვე ფუნქციის ნული (x, რომლისთვისაც y = 0):", f"y = {f}"
            ans = sp.Rational(-b, k)
            steps = [St("ნული — სადაც გრაფიკი Ox ღერძს კვეთს, ე.ი. y = 0:", rf"{f} = 0"),
                     St("ამოვხსნათ:", rf"x = \frac{{{-b}}}{{{k}}} = {ltx(ans)}")]
            data = {"kind": "zero", "k": k, "b": b}
        elif d in (3, 4):
            x1, x2 = rng.sample(range(-6, 7), 2)
            y1, y2 = k * x1 + b, k * x2 + b
            want = "k" if d == 3 else "b"
            prompt = f"წრფე y = kx + b გადის A({x1}; {y1}) და B({x2}; {y2}) წერტილებზე. იპოვე {want}."
            latex = None
            ans = sp.Integer(k if d == 3 else b)
            steps = [St("დახრილობა — y-ის ცვლილება გაყოფილი x-ის ცვლილებაზე:", rf"k = \frac{{y_2 - y_1}}{{x_2 - x_1}} = \frac{{{y2} - ({y1})}}{{{x2} - ({x1})}} = {k}")]
            if d == 4:
                steps.append(St("b ვიპოვოთ A წერტილის ჩასმით:", rf"{y1} = {k}\cdot({x1}) + b \Rightarrow b = {b}"))
            data = {"kind": want, "pts": [x1, y1, x2, y2]}
        elif d == 5:
            k2 = nonzero(rng, -6, 6)
            if k2 == k:
                raise ValueError("retry")
            x0 = rng.randint(-6, 6)
            b2 = (k - k2) * x0 + b
            prompt = "იპოვე წრფეების გადაკვეთის წერტილის აბსცისა (x):"
            latex = rf"y = {f}\quad\text{{და}}\quad y = {lin_latex(k2, b2)}"
            ans = sp.Integer(x0)
            steps = [St("გადაკვეთის წერტილში y-ები ტოლია:", rf"{f} = {lin_latex(k2, b2)}"),
                     St("ამოვხსნათ:", rf"{k - k2}x = {b2 - b} \Rightarrow x = {x0}"),
                     St("ორდინატაც:", rf"y = {k * x0 + b}")]
            data = {"kind": "intersect", "l1": [k, b], "l2": [k2, b2]}
        else:
            # line parallel to y = kx + c through point P
            x0, y0 = rng.randint(-5, 5), rng.randint(-8, 8)
            c = rng.randint(-9, 9)
            bb = y0 - k * x0
            prompt = (f"წრფე პარალელურია წრფის y = {lin_latex(k, c)} და გადის P({x0}; {y0}) წერტილზე. "
                      "იპოვე, რომელ წერტილში კვეთს ის Oy ღერძს (ჩაწერე ორდინატა).")
            latex = None
            ans = sp.Integer(bb)
            steps = [St("პარალელურ წრფეებს ტოლი დახრილობა აქვთ:", rf"k = {k}"),
                     St("ჩავსვათ P:", rf"{y0} = {k}\cdot({x0}) + b \Rightarrow b = {bb}"),
                     St("Oy ღერძს კვეთს (0; b) წერტილში:", rf"(0;\ {bb})")]
            data = {"kind": "parallel", "k": k, "P": [x0, y0]}
        steps.append(St("პასუხი:", ltx(ans)))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=ltx(ans), answer_format="number", data=data,
            hints=[H("წრფივი ფუნქცია: y = kx + b — k დახრილობაა, b — Oy ღერძთან გადაკვეთა."),
                   H("ორ წერტილზე გამავალი წრფის დახრილობა:", r"k = \frac{y_2 - y_1}{x_2 - x_1}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        kk, bb = sp.symbols("k b")
        kind = d["kind"]
        if kind == "eval":
            v = sp.Lambda(x, d["k"] * x + d["b"])(d["x0"])
        elif kind == "zero":
            v = sp.solve(d["k"] * x + d["b"], x)[0]
        elif kind in ("k", "b"):
            x1, y1, x2, y2 = d["pts"]
            sol = sp.solve([kk * x1 + bb - y1, kk * x2 + bb - y2], [kk, bb])
            v = sol[kk] if kind == "k" else sol[bb]
        elif kind == "intersect":
            (k1, b1), (k2, b2) = d["l1"], d["l2"]
            v = sp.solve(k1 * x + b1 - (k2 * x + b2), x)[0]
        else:
            x0, y0 = d["P"]
            v = sp.solve(d["k"] * x0 + bb - y0, bb)[0]
        same(v, sp.sympify(p.answer.value))


@register
class QuadraticFunction(Generator):
    id = "quadratic-function"
    topic_id = "quadratic-function"
    title_ka = "კვადრატული ფუნქცია"
    skills = ("vertex", "extremum", "axis-of-symmetry", "range")
    formula_refs = ("parabola-vertex",)

    def build(self, rng, d):
        a = pick(rng, [1, -1]) if d <= 2 else pick(rng, [1, -1, 2, -2, 3, -3])
        x0 = rng.randint(-6, 6)
        y0 = rng.randint(-12, 12)
        expr = sp.expand(a * (x - x0) ** 2 + y0)
        A, B, C = [int(c) for c in sp.Poly(expr, x).all_coeffs()]
        f = poly_latex(A, B, C)
        latex = f"y = {f}"
        vx = rf"x_0 = -\frac{{b}}{{2a}} = -\frac{{{B}}}{{2\cdot({A})}} = {x0}"
        vy = rf"y_0 = {A}\cdot({x0})^2 {'+' if B >= 0 else '-'} {abs(B)}\cdot({x0}) {'+' if C >= 0 else '-'} {abs(C)} = {y0}"
        if d == 1:
            prompt, ans = "იპოვე პარაბოლის წვეროს აბსცისა (სიმეტრიის ღერძი x = x₀):", sp.Integer(x0)
            steps = [St("წვეროს აბსცისა:", vx)]
            data = {"kind": "x0"}
            fmt, spec = "integer", num_spec(ans)
        elif d == 2:
            prompt, ans = "იპოვე პარაბოლის წვეროს ორდინატა:", sp.Integer(y0)
            steps = [St("ჯერ წვეროს აბსცისა:", vx), St("ჩავსვათ ფუნქციაში:", vy)]
            data = {"kind": "y0"}
            fmt, spec = "integer", num_spec(ans)
        elif d == 3:
            prompt = "იპოვე პარაბოლის წვეროს კოორდინატები (ჩაწერე: x; y):"
            ans = None
            steps = [St("წვეროს აბსცისა:", vx), St("ორდინატა:", vy)]
            data = {"kind": "vertex"}
            fmt, spec = "tuple", AnswerSpec("tuple", f"{x0}; {y0}")
        elif d == 4:
            word = "უმცირესი" if A > 0 else "უდიდესი"
            prompt, ans = f"იპოვე ფუნქციის {word} მნიშვნელობა:", sp.Integer(y0)
            steps = [St(f"a = {A} {'> 0 — შტოები ზემოთაა, წვეროში უმცირესი' if A > 0 else '< 0 — შტოები ქვემოთაა, წვეროში უდიდესი'} მნიშვნელობაა.", None),
                     St("წვეროს აბსცისა:", vx), St("მნიშვნელობა წვეროში:", vy)]
            data = {"kind": "extremum"}
            fmt, spec = "integer", num_spec(ans)
        elif d == 5:
            lo = x0 + rng.randint(1, 4) * pick(rng, [1, -1])
            hi = lo + rng.randint(2, 5)
            if lo <= x0 <= hi:
                raise ValueError("retry")
            vals = {t: a * (t - x0) ** 2 + y0 for t in (lo, hi)}
            want_max = rng.random() < 0.5
            word = "უდიდესი" if want_max else "უმცირესი"
            ans = sp.Integer(max(vals.values()) if want_max else min(vals.values()))
            prompt = f"იპოვე ფუნქციის {word} მნიშვნელობა [{lo}; {hi}] მონაკვეთზე:"
            steps = [St("წვეროს აბსცისა:", vx),
                     St(f"x₀ = {x0} მონაკვეთს არ ეკუთვნის, ამიტომ მონაკვეთზე ფუნქცია მონოტონურია — ექსტრემუმი ბოლოებშია:", None),
                     St("მნიშვნელობები ბოლოებში:", rf"y({lo}) = {vals[lo]},\quad y({hi}) = {vals[hi]}"),
                     St(f"ორიდან {word} მნიშვნელობა:", str(ans))]
            data = {"kind": "interval", "lo": lo, "hi": hi, "max": want_max}
            fmt, spec = "integer", num_spec(ans)
        else:
            # find c so that the parabola touches the x-axis (one common point)
            p0 = nonzero(rng, -6, 6)
            a2 = pick(rng, [1, 2, 3])
            Bc = -2 * a2 * p0
            cval = a2 * p0 * p0
            prompt = "c-ს რა მნიშვნელობისთვის ეხება პარაბოლა Ox ღერძს (აქვს მასთან ზუსტად ერთი საერთო წერტილი)?"
            latex = f"y = {poly_latex(a2, Bc, 0)} + c"
            ans = sp.Integer(cval)
            steps = [St("ერთი საერთო წერტილი Ox-თან ⇔ განტოლებას ერთი ფესვი აქვს ⇔ D = 0:", rf"D = ({Bc})^2 - 4\cdot {a2}\cdot c = 0"),
                     St("ამოვხსნათ c-ს მიმართ:", rf"{Bc * Bc} = {4 * a2}c \Rightarrow c = {cval}"),
                     St("შემოწმება: წვერო Ox ღერძზეა", rf"y = {'' if a2 == 1 else a2}(x {'-' if p0 > 0 else '+'} {abs(p0)})^2")]
            data = {"kind": "tangent", "a": a2, "b": Bc}
            fmt, spec = "integer", num_spec(ans)
        ans_ltx = rf"({x0};\ {y0})" if d == 3 else ltx(ans)
        steps.append(St("პასუხი:", ans_ltx))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=spec, answer_latex=ans_ltx, answer_format=fmt,
            data={**data, "expr": str(expr)},
            hints=[H("კვადრატული ფუნქციის გრაფიკი პარაბოლაა; ყველაფერი წვეროს გარშემო „ტრიალებს“."),
                   H("წვეროს ფორმულა:", r"x_0 = -\frac{b}{2a},\qquad y_0 = f(x_0)"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        f = sp.sympify(d["expr"])
        crit = sp.solve(sp.diff(f, x), x)
        kind = d["kind"]
        if kind == "tangent":
            c = sp.Symbol("c")
            sol = sp.solve(sp.discriminant(d["a"] * x**2 + d["b"] * x + c, x), c)
            same(sol[0], sp.sympify(p.answer.value))
            return
        check(len(crit) == 1, "one vertex")
        xv = crit[0]
        if kind == "x0":
            v = xv
        elif kind in ("y0", "extremum"):
            v = f.subs(x, xv)
        elif kind == "vertex":
            got = [sp.sympify(t) for t in p.answer.value.split(";")]
            same(got[0], xv)
            same(got[1], f.subs(x, xv))
            return
        else:
            ivl = sp.Interval(d["lo"], d["hi"])
            v = sp.maximum(f, x, ivl) if d["max"] else sp.minimum(f, x, ivl)
        same(v, sp.sympify(p.answer.value))
