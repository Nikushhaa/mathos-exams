"""Generators: coordinate geometry (distance, midpoint, lines, circles)."""

from __future__ import annotations

import sympy as sp

from mathos.generators.base import AnswerSpec, Generator, H, St, check, ltx, nonzero, num_spec, pick, same, first_hint
from mathos.generators.registry import register

# Pythagorean triples for integer distances
TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25), (12, 16, 20)]


def pt(x, y) -> str:
    return rf"({ltx(x)};\ {ltx(y)})"


@register
class DistanceMidpoint(Generator):
    id = "distance-midpoint"
    topic_id = "distance-midpoint"
    title_ka = "მანძილი და შუაწერტილი"
    skills = ("distance", "midpoint", "symmetric-point")
    formula_refs = ("distance-between-points", "midpoint")

    def build(self, rng, d):
        x1, y1 = rng.randint(-9, 9), rng.randint(-9, 9)
        if d in (1, 3, 5):
            if d == 1:
                dx, dy = pick(rng, [(rng.randint(1, 9), 0), (0, rng.randint(1, 9))])
                dist = sp.Integer(dx + dy)
            elif d == 3:
                a, b, c = pick(rng, TRIPLES)
                dx, dy = (a, b) if rng.random() < 0.5 else (b, a)
                dist = sp.Integer(c)
            else:
                dx, dy = rng.randint(1, 7), rng.randint(1, 7)
                dist = sp.sqrt(dx * dx + dy * dy)
                if dist.is_Integer:
                    raise ValueError("retry")
            dx *= pick(rng, [1, -1])
            dy *= pick(rng, [1, -1])
            x2, y2 = x1 + dx, y1 + dy
            prompt = f"იპოვე მანძილი A({x1}; {y1}) და B({x2}; {y2}) წერტილებს შორის."
            steps = [St("მანძილის ფორმულა:", r"AB = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2}"),
                     St("ჩავსვათ:", rf"AB = \sqrt{{({x2} - ({x1}))^2 + ({y2} - ({y1}))^2}} = \sqrt{{{dx * dx} + {dy * dy}}} = \sqrt{{{dx * dx + dy * dy}}}"),
                     St("გავამარტივოთ:", sp.latex(dist))]
            ans, fmt = dist, ("integer" if dist.is_Integer else "root")
            data = {"kind": "dist", "A": [x1, y1], "B": [x2, y2]}
        elif d == 2:
            x2, y2 = x1 + 2 * rng.randint(-5, 5), y1 + 2 * rng.randint(-5, 5)
            mx, my = (x1 + x2) // 2, (y1 + y2) // 2
            prompt = f"იპოვე AB მონაკვეთის შუაწერტილის კოორდინატები, თუ A({x1}; {y1}), B({x2}; {y2}). (ჩაწერე: x; y)"
            steps = [St("შუაწერტილი — კოორდინატების საშუალო არითმეტიკული:", r"M\left(\frac{x_1 + x_2}{2};\ \frac{y_1 + y_2}{2}\right)"),
                     St("ჩავსვათ:", rf"M\left(\frac{{{x1} + ({x2})}}{{2}};\ \frac{{{y1} + ({y2})}}{{2}}\right) = {pt(mx, my)}")]
            ans, fmt = None, "tuple"
            data = {"kind": "mid", "A": [x1, y1], "B": [x2, y2], "ans": [mx, my]}
        elif d == 4:
            mx, my = rng.randint(-6, 6), rng.randint(-6, 6)
            x2, y2 = 2 * mx - x1, 2 * my - y1
            prompt = f"M({mx}; {my}) არის AB მონაკვეთის შუაწერტილი, A({x1}; {y1}). იპოვე B წერტილის კოორდინატები. (ჩაწერე: x; y)"
            steps = [St("შუაწერტილის ფორმულიდან:", r"x_B = 2x_M - x_A,\quad y_B = 2y_M - y_A"),
                     St("ჩავსვათ:", rf"x_B = 2\cdot({mx}) - ({x1}) = {x2},\quad y_B = 2\cdot({my}) - ({y1}) = {y2}")]
            ans, fmt = None, "tuple"
            data = {"kind": "end", "A": [x1, y1], "M": [mx, my], "ans": [x2, y2]}
        else:
            # point on Ox equidistant from A and B
            x2, y2 = rng.randint(-9, 9), rng.randint(-9, 9)
            if x1 == x2:
                raise ValueError("retry")
            t = sp.Rational(x2 * x2 + y2 * y2 - x1 * x1 - y1 * y1, 2 * (x2 - x1))
            if not t.is_Integer:
                raise ValueError("retry")
            prompt = f"Ox ღერძზე იპოვე წერტილი, რომელიც თანაბრად არის დაშორებული A({x1}; {y1}) და B({x2}; {y2}) წერტილებიდან. ჩაწერე მისი აბსცისა."
            steps = [St("საძიებელი წერტილი P(t; 0). პირობა PA = PB ⇔ PA² = PB²:", rf"(t - ({x1}))^2 + ({y1})^2 = (t - ({x2}))^2 + ({y2})^2"),
                     St("t² ორივე მხარეს ქრება — დარჩება წრფივი განტოლება:", rf"{2 * (x2 - x1)}t = {x2 * x2 + y2 * y2 - x1 * x1 - y1 * y1}"),
                     St("ამოვხსნათ:", rf"t = {t}")]
            ans, fmt = t, "integer"
            data = {"kind": "equi", "A": [x1, y1], "B": [x2, y2]}
        if ans is None:
            spec = AnswerSpec("tuple", f"{data['ans'][0]}; {data['ans'][1]}")
            ans_ltx = pt(*data["ans"])
        else:
            spec, ans_ltx = num_spec(ans), sp.latex(ans)
        steps.append(St("პასუხი:", ans_ltx))
        return self.make(
            prompt_ka=prompt, prompt_latex=None, answer=spec, answer_latex=ans_ltx, answer_format=fmt, data=data,
            hints=[H("დახაზე წერტილები — ხშირად სურათი უკვე გვიჩვენებს გზას."),
                   H("ფორმულები:", r"d = \sqrt{(x_2 - x_1)^2 + (y_2 - y_1)^2},\qquad M\left(\frac{x_1 + x_2}{2};\ \frac{y_1 + y_2}{2}\right)"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "dist":
            same(sp.Point(*d["A"]).distance(sp.Point(*d["B"])), sp.sympify(p.answer.value))
            return
        if k == "equi":
            t = sp.Symbol("t")
            P = sp.Point(t, 0)
            sol = sp.solve(P.distance(sp.Point(*d["A"]))**2 - P.distance(sp.Point(*d["B"]))**2, t)
            same(sol[0], sp.sympify(p.answer.value))
            return
        got = [sp.sympify(v) for v in p.answer.value.split(";")]
        if k == "mid":
            m = sp.Segment(sp.Point(*d["A"]), sp.Point(*d["B"])).midpoint
        else:
            B = sp.Point(*got)
            m = sp.Segment(sp.Point(*d["A"]), B).midpoint
            check(m == sp.Point(*d["M"]), "M is not the midpoint")
            return
        check(m == sp.Point(*got), f"midpoint {m} vs {got}")


@register
class LineEquation(Generator):
    id = "line-equation"
    topic_id = "slope-line-equation"
    title_ka = "წრფის განტოლება"
    skills = ("slope", "parallel", "perpendicular")
    formula_refs = ("parallel-perpendicular-lines",)

    def build(self, rng, d):
        x1, y1 = rng.randint(-6, 6), rng.randint(-6, 6)
        if d in (1, 2):
            k = nonzero(rng, -5, 5)
            x2 = x1 + nonzero(rng, -4, 4)
            y2 = y1 + k * (x2 - x1)
            want = "k" if d == 1 else "b"
            b = y1 - k * x1
            prompt = f"A({x1}; {y1}) და B({x2}; {y2}) წერტილებზე გამავალი წრფის განტოლებაა y = kx + b. იპოვე {want}."
            ans = sp.Integer(k if d == 1 else b)
            steps = [St("დახრილობა:", rf"k = \frac{{{y2} - ({y1})}}{{{x2} - ({x1})}} = \frac{{{y2 - y1}}}{{{x2 - x1}}} = {k}")]
            if d == 2:
                steps.append(St("b — A წერტილის ჩასმით:", rf"{y1} = {k}\cdot({x1}) + b \Rightarrow b = {b}"))
            data = {"kind": want, "A": [x1, y1], "B": [x2, y2]}
        elif d in (3, 4):
            k0 = pick(rng, [1, -1, 2, -2, 3, -3, sp.Rational(1, 2), sp.Rational(-1, 2)])
            c = rng.randint(-8, 8)
            perp = d == 4
            k = -1 / k0 if perp else k0
            b = y1 - k * x1
            if not sp.sympify(b).is_Integer:
                raise ValueError("retry")
            rel = "მართობულია" if perp else "პარალელურია"
            prompt = (f"წრფე {rel} წრფის y = {_lin(k0, c)} და გადის P({x1}; {y1}) წერტილზე. მისი განტოლებაა y = kx + b. იპოვე b.")
            ans = sp.Integer(b)
            steps = [St("მართობული წრფეებისთვის k₁·k₂ = −1:" if perp else "პარალელურ წრფეებს ტოლი დახრილობა აქვთ:",
                        rf"k = -\frac{{1}}{{{sp.latex(k0)}}} = {sp.latex(k)}" if perp else rf"k = {sp.latex(k)}"),
                     St("ჩავსვათ P:", rf"{y1} = {sp.latex(k)}\cdot({x1}) + b \Rightarrow b = {b}")]
            data = {"kind": "rel", "k0": str(k0), "perp": perp, "P": [x1, y1]}
        elif d == 5:
            # intercepts: line ax + by = c; area of triangle with axes
            p_, q_ = nonzero(rng, -8, 8), nonzero(rng, -8, 8)
            area = sp.Rational(abs(p_ * q_), 2)
            # x/p + y/q = 1 → q x + p y = p q
            prompt = "იპოვე სამკუთხედის ფართობი, რომელსაც წრფე და კოორდინატთა ღერძები შემოსაზღვრავენ:"
            ans = area
            steps = [St("Ox-თან გადაკვეთა (y = 0):", rf"x = {p_}"),
                     St("Oy-თან გადაკვეთა (x = 0):", rf"y = {q_}"),
                     St("მართკუთხა სამკუთხედის კათეტებია |x| და |y|:", rf"S = \frac{{{abs(p_)}\cdot {abs(q_)}}}{{2}} = {sp.latex(area)}")]
            data = {"kind": "area", "a": q_, "b": p_, "c": p_ * q_}
            return self._done(prompt, rf"{_term(q_, 'x', True)} {_term(p_, 'y')} = {p_ * q_}", ans, data, steps, "number")
        else:
            # angle of inclination
            k, deg = pick(rng, [(1, 45), (-1, 135), (sp.sqrt(3), 60), (-sp.sqrt(3), 120), (sp.sqrt(3) / 3, 30), (-sp.sqrt(3) / 3, 150)])
            b = rng.randint(-6, 6)
            prompt = "იპოვე კუთხე (გრადუსებში), რომელსაც წრფე Ox ღერძის დადებით მიმართულებასთან ადგენს:"
            ans = sp.Integer(deg)
            steps = [St("დახრილობა — დახრის კუთხის ტანგენსი:", rf"\operatorname{{tg}}\alpha = k = {sp.latex(k)}"),
                     St("0° ≤ α < 180° შუალედში:", rf"\alpha = {deg}^\circ")]
            data = {"kind": "angle", "k": str(k)}
            return self._done(prompt, rf"y = {sp.latex(k)}x {'+' if b >= 0 else '-'} {abs(b)}", ans, data, steps, "degrees")
        return self._done(prompt, None, ans, data, steps, "number")

    def _done(self, prompt, latex, ans, data, steps, fmt):
        steps.append(St("პასუხი:", sp.latex(ans) + (r"^\circ" if fmt == "degrees" else "")))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=num_spec(ans), answer_latex=sp.latex(ans), answer_format=fmt, data=data,
            hints=[H("წრფის განტოლება y = kx + b: k — დახრილობა (tg α), b — Oy-თან გადაკვეთა."),
                   H("პარალელური: k₁ = k₂; მართობული: k₁·k₂ = −1.", r"k = \frac{y_2 - y_1}{x_2 - x_1}"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k in ("k", "b"):
            L = sp.Line(sp.Point(*d["A"]), sp.Point(*d["B"]))
            xs, ys = sp.symbols("x y")
            eq = sp.solve(L.equation(xs, ys), ys)[0]
            same(eq.coeff(xs, 1) if k == "k" else eq.subs(xs, 0), v)
        elif k == "rel":
            base = sp.Line(sp.Point(0, 0), sp.Point(1, sp.sympify(d["k0"])))
            P = sp.Point(*d["P"])
            L = base.perpendicular_line(P) if d["perp"] else base.parallel_line(P)
            yint = L.intersection(sp.Line(sp.Point(0, 0), sp.Point(0, 1)))[0]
            same(yint.y, v)
        elif k == "area":
            xs, ys = sp.symbols("x y")
            ex = sp.solve(d["a"] * xs - d["c"], xs)[0]
            ey = sp.solve(d["b"] * ys - d["c"], ys)[0]
            same(sp.Triangle(sp.Point(0, 0), sp.Point(ex, 0), sp.Point(0, ey)).area.__abs__(), v)
        else:
            ang = sp.atan(sp.sympify(d["k"]))
            ang = ang if ang >= 0 else ang + sp.pi
            same(ang * 180 / sp.pi, v)


def _lin(k, c) -> str:
    k = sp.sympify(k)
    if not (k.is_Rational and not k.is_Integer):
        head = {1: "x", -1: "−x"}.get(int(k), f"{int(k)}x".replace("-", "−"))
    else:
        head = f"{'−' if k < 0 else ''}{'' if abs(k.p) == 1 else abs(k.p)}x/{k.q}"
    return head if c == 0 else f"{head} {'+' if c > 0 else '−'} {abs(c)}"


def _term(c: int, v: str, first: bool = False) -> str:
    body = v if abs(c) == 1 else f"{abs(c)}{v}"
    if first:
        return body if c > 0 else f"-{body}"
    return f"+ {body}" if c > 0 else f"- {body}"


@register
class CircleEquation(Generator):
    id = "circle-equation"
    topic_id = "circle-equation"
    title_ka = "წრეწირის განტოლება"
    skills = ("center-radius", "complete-square", "point-on-circle")
    formula_refs = ("circle-equation",)

    def build(self, rng, d):
        a, b = rng.randint(-7, 7), rng.randint(-7, 7)
        r = rng.randint(1, 9)
        std = rf"(x {_sgn(-a)})^2 + (y {_sgn(-b)})^2 = {r * r}".replace("(x + 0)^2", "x^2").replace("(y + 0)^2", "y^2")
        if d == 1:
            prompt, latex, ans, fmt = "იპოვე წრეწირის რადიუსი:", std, sp.Integer(r), "integer"
            steps = [St("სტანდარტული სახე (x − a)² + (y − b)² = R²; მარჯვნივ R² დგას:", rf"R^2 = {r * r} \Rightarrow R = {r}")]
            data = {"kind": "r", "a": a, "b": b, "r2": r * r}
        elif d == 2:
            prompt, latex, ans, fmt = "იპოვე წრეწირის ცენტრის კოორდინატები (ჩაწერე: x; y):", std, None, "tuple"
            steps = [St("ფრჩხილებში ცენტრის კოორდინატები ნიშნის შებრუნებით ჩანს:", rf"(x - a)^2 + (y - b)^2 = R^2 \Rightarrow C({a};\ {b})")]
            data = {"kind": "center", "a": a, "b": b, "r2": r * r}
        elif d in (3, 4):
            D, E = -2 * a, -2 * b
            F = a * a + b * b - r * r
            latex = rf"x^2 + y^2 {_sgn(D, 'x')} {_sgn(E, 'y')} {_sgn(F)} = 0".replace("+ 0x ", "").replace("+ 0y ", "").replace(" + 0 = 0", " = 0")
            if d == 3:
                prompt, ans, fmt = "იპოვე წრეწირის რადიუსი:", sp.Integer(r), "integer"
            else:
                prompt, ans, fmt = "იპოვე წრეწირის ცენტრის კოორდინატები (ჩაწერე: x; y):", None, "tuple"
            steps = [St("სრული კვადრატების გამოყოფა (x-ზე და y-ზე ცალ-ცალკე):",
                        rf"(x {_sgn(-a)})^2 - {a * a} + (y {_sgn(-b)})^2 - {b * b} {_sgn(F)} = 0"),
                     St("სტანდარტული სახე:", std),
                     St("ცენტრი და რადიუსი:", rf"C({a};\ {b}),\quad R = \sqrt{{{r * r}}} = {r}")]
            data = {"kind": "r" if d == 3 else "center", "a": a, "b": b, "r2": r * r, "general": [D, E, F]}
        elif d == 5:
            # circle centre (a;b) through point P: find R^2
            px, py = a + rng.randint(-6, 6), b + rng.randint(-6, 6)
            if (px, py) == (a, b):
                raise ValueError("retry")
            r2 = (px - a) ** 2 + (py - b) ** 2
            prompt = f"წრეწირის ცენტრია C({a}; {b}) და ის გადის P({px}; {py}) წერტილზე. მისი განტოლებაა (x − a)² + (y − b)² = R². იპოვე R²."
            latex, ans, fmt = None, sp.Integer(r2), "integer"
            steps = [St("რადიუსი — მანძილი ცენტრიდან წრეწირის წერტილამდე:", rf"R^2 = ({px} - ({a}))^2 + ({py} - ({b}))^2 = {(px - a) ** 2} + {(py - b) ** 2} = {r2}")]
            data = {"kind": "through", "C": [a, b], "P": [px, py]}
        else:
            # circle with diameter AB: find R^2 ... center integer
            ax_, ay_ = rng.randint(-8, 8), rng.randint(-8, 8)
            bx_, by_ = ax_ + 2 * rng.randint(-4, 4), ay_ + 2 * rng.randint(-4, 4)
            if (ax_, ay_) == (bx_, by_):
                raise ValueError("retry")
            cx, cy = (ax_ + bx_) // 2, (ay_ + by_) // 2
            r2 = (ax_ - cx) ** 2 + (ay_ - cy) ** 2
            prompt = (f"AB წრეწირის დიამეტრია, A({ax_}; {ay_}), B({bx_}; {by_}). წრეწირის განტოლება ჩაწერე (x − a)² + (y − b)² = R² სახით და იპოვე a + b + R².")
            latex, ans, fmt = None, sp.Integer(cx + cy + r2), "integer"
            steps = [St("ცენტრი — დიამეტრის შუაწერტილი:", rf"C\left(\frac{{{ax_} + ({bx_})}}{{2}};\ \frac{{{ay_} + ({by_})}}{{2}}\right) = ({cx};\ {cy})"),
                     St("R² — მანძილის კვადრატი ცენტრიდან A-მდე:", rf"R^2 = ({ax_} - ({cx}))^2 + ({ay_} - ({cy}))^2 = {r2}"),
                     St("ჯამი:", rf"a + b + R^2 = {cx} + ({cy}) + {r2} = {cx + cy + r2}")]
            data = {"kind": "diameter", "A": [ax_, ay_], "B": [bx_, by_]}
        if ans is None:
            spec, ans_ltx = AnswerSpec("tuple", f"{a}; {b}"), rf"({a};\ {b})"
        else:
            spec, ans_ltx = num_spec(ans), sp.latex(ans)
        steps.append(St("პასუხი:", ans_ltx))
        return self.make(
            prompt_ka=prompt, prompt_latex=latex, answer=spec, answer_latex=ans_ltx, answer_format=fmt, data=data,
            hints=[H("წრეწირი — წერტილების სიმრავლე, რომლებიც ცენტრიდან R მანძილით არიან დაშორებული."),
                   H("წრეწირის განტოლება:", r"(x - a)^2 + (y - b)^2 = R^2,\quad C(a;\ b)"),
                   first_hint(steps)],
            steps=steps)

    def verify(self, p):
        d = p.data
        xs, ys = sp.symbols("x y")
        k = d["kind"]
        if k in ("r", "center"):
            if "general" in d:
                D, E, F = d["general"]
                eq = xs**2 + ys**2 + D * xs + E * ys + F
            else:
                eq = sp.expand((xs - d["a"])**2 + (ys - d["b"])**2 - d["r2"])
            ca, cb = -eq.coeff(xs, 1) / 2, -eq.coeff(ys, 1) / 2
            r2 = ca**2 + cb**2 - eq.subs({xs: 0, ys: 0})
            if k == "r":
                same(sp.sqrt(r2), sp.sympify(p.answer.value))
            else:
                got = [sp.sympify(v) for v in p.answer.value.split(";")]
                same(got[0], ca)
                same(got[1], cb)
        elif k == "through":
            same(sp.Point(*d["C"]).distance(sp.Point(*d["P"]))**2, sp.sympify(p.answer.value))
        else:
            A, B = sp.Point(*d["A"]), sp.Point(*d["B"])
            C = A.midpoint(B)
            same(C.x + C.y + C.distance(A)**2, sp.sympify(p.answer.value))


def _sgn(n: int, v: str = "") -> str:
    return f"+ {n}{v}" if n >= 0 else f"- {-n}{v}"
