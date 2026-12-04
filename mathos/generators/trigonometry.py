"""Generators: trigonometry. Verification evaluates with SymPy's exact trig,
builds triangles in coordinates, or solves equations numerically on a grid."""

from __future__ import annotations

import math
from functools import lru_cache

import sympy as sp

from mathos.generators.base import Generator, St, check, close, ltx, pick, same
from mathos.generators.registry import register

pi = sp.pi
P = sp.Point

FN_KA = {"sin": r"\sin", "cos": r"\cos", "tg": r"\operatorname{tg}", "ctg": r"\operatorname{ctg}"}
FN_SP = {"sin": sp.sin, "cos": sp.cos, "tg": sp.tan, "ctg": sp.cot}
TABLE = {  # exact values the student must know, degrees → (sin, cos)
    0: (0, 1), 30: (sp.Rational(1, 2), sp.sqrt(3) / 2), 45: (sp.sqrt(2) / 2, sp.sqrt(2) / 2),
    60: (sp.sqrt(3) / 2, sp.Rational(1, 2)), 90: (1, 0),
}


@lru_cache(maxsize=None)
def exact(fn: str, a: int):
    """Exact value of fn at a degrees (cached — used to scan 0°…345° for roots)."""
    return sp.nsimplify(FN_SP[fn](sp.rad(a)))


def L(v) -> str:
    return sp.latex(sp.nsimplify(v))


def table_value(fn: str, a: int):
    s, c = TABLE[a]
    return {"sin": s, "cos": c, "tg": (s / c if c else None), "ctg": (c / s if s else None)}[fn]


def rad_latex(deg_: int) -> str:
    return sp.latex(sp.Rational(deg_, 180) * pi)


@register
class DegreesRadians(Generator):
    id = "degrees-radians"
    topic_id = "degrees-radians"
    title_ka = "გრადუსი და რადიანი"
    skills = ("deg-to-rad", "rad-to-deg", "coterminal", "arc-radians")
    formula_refs = ("degrees-radians",)

    def build(self, rng, d):
        if d in (1, 3):
            a = pick(rng, [30, 45, 60, 90, 120, 135, 150, 180, 270, 360]) if d == 1 else pick(rng, [15, 20, 36, 72, 105, 210, 225, 240, 300, 315, 330, 540])
            ans = sp.Rational(a, 180) * pi
            prompt = f"გამოსახე {a}° რადიანებში (π-ს საშუალებით)."
            steps = [St("180° = π რადიანი, ამიტომ ვამრავლებთ π/180-ზე:", rf"{a}^\circ = {a}\cdot\frac{{\pi}}{{180}} = {L(ans)}")]
            data = {"kind": "d2r", "a": a}
            fmt = "pi"
        elif d == 2:
            a = pick(rng, [30, 45, 60, 90, 120, 135, 150, 180, 210, 240, 270, 300, 330])
            ans = sp.Integer(a)
            prompt = "გამოსახე კუთხე გრადუსებში:"
            steps = [St("π რადიანი = 180°, ამიტომ π-ს ნაცვლად ვსვამთ 180°-ს:", rf"{rad_latex(a)} = {a}^\circ")]
            data = {"kind": "r2d", "a": a}
            fmt = "degrees"
            return self.finish(prompt_ka=prompt, prompt_latex=rad_latex(a), ans=ans, steps=steps, data=data, answer_format=fmt,
                               unit_latex=r"^\circ", hint1="π რადიანი ნახევარი ბრუნია.",
                               hint2="გადაყვანის წესი:", hint2_latex=r"\pi = 180^\circ,\qquad \alpha^\circ = \alpha\cdot\frac{180^\circ}{\pi}")
        elif d == 4:
            R = rng.randint(2, 12)
            alpha = sp.Rational(rng.randint(1, 5), pick(rng, [1, 2, 4]))
            ans = R * alpha
            prompt = f"წრეწირის რადიუსია {R}. იპოვე რკალის სიგრძე, რომელსაც შეესაბამება {sp.latex(alpha).replace(chr(92) + 'frac', '').replace('}{', '/').replace('{', '').replace('}', '')} რადიანის ცენტრალური კუთხე."
            steps = [St("რადიანის განმარტებით რკალის სიგრძე — რადიუსი × კუთხე რადიანებში:", rf"l = R\alpha = {R}\cdot {L(alpha)} = {L(ans)}")]
            data = {"kind": "arc", "R": R, "alpha": str(alpha)}
            fmt = "number"
        elif d == 5:
            a = rng.randint(1, 359)
            k = rng.randint(1, 4) * pick(rng, [1, -1])
            big = a + 360 * k
            ans = sp.Integer(a)
            prompt = f"{big}° კუთხე ჩაწერე როგორც α + 360°·k, სადაც 0° ≤ α < 360°. იპოვე α."
            steps = [St("სრული ბრუნი (360°) კუთხის მდებარეობას არ ცვლის:", rf"{big}^\circ = {a}^\circ + 360^\circ\cdot ({k})")]
            data = {"kind": "cot", "big": big}
            fmt = "degrees"
            return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format=fmt, unit_latex=r"^\circ",
                               hint1="დაამატე ან გამოაკელი 360° მანამ, სანამ შუალედში [0°; 360°) არ მოხვდები.",
                               hint2="კოტერმინალური კუთხეები:", hint2_latex=r"\alpha + 360^\circ k")
        else:
            n = pick(rng, [5, 6, 8, 9, 10, 12])
            ans = sp.Rational(n - 2, n) * pi
            prompt = f"იპოვე წესიერი {n}-კუთხედის შიგა კუთხე რადიანებში (π-ს საშუალებით)."
            steps = [St("შიგა კუთხეების ჯამი რადიანებში:", rf"\pi(n - 2) = {n - 2}\pi"),
                     St("ერთი კუთხე:", rf"\frac{{{n - 2}\pi}}{{{n}}} = {L(ans)}")]
            data = {"kind": "poly", "n": n}
            fmt = "pi"
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format=fmt,
                           hint1="π რადიანი = 180°.", hint2="გადაყვანის წესი:",
                           hint2_latex=r"\alpha_{\text{რად}} = \alpha^\circ\cdot\frac{\pi}{180^\circ},\qquad l = R\alpha_{\text{რად}}")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "d2r":
            same(sp.rad(d["a"]), v)
        elif k == "r2d":
            same(sp.deg(sp.Rational(d["a"], 180) * pi), v)
        elif k == "arc":
            same(sp.Circle(P(0, 0), d["R"]).circumference * sp.sympify(d["alpha"]) / (2 * pi), v)
        elif k == "cot":
            same(sp.Mod(d["big"], 360), v)
        else:
            same(sp.RegularPolygon(P(0, 0), 1, d["n"]).interior_angle, v)


@register
class TrigValues(Generator):
    id = "trig-values"
    topic_id = "trig-values"
    title_ka = "ტრიგონომეტრიული მნიშვნელობები"
    skills = ("table-values", "reduction", "radians")
    formula_refs = ("trig-values", "reduction-formulas")

    def build(self, rng, d):
        def term():
            fn = pick(rng, ["sin", "cos", "tg"])
            a = pick(rng, [0, 30, 45, 60] + ([90] if fn != "tg" else []))
            return fn, a

        if d in (1, 2, 3):
            n = 1 if d == 1 else 2
            terms = [term() for _ in range(n)]
            coefs = [rng.randint(1, 4) for _ in range(n)]
            op = "+" if d == 2 else "*"
            if d == 1:
                parts, val = [rf"{FN_KA[terms[0][0]]} {terms[0][1]}^\circ"], table_value(*terms[0])
            elif d == 2:
                parts = [rf"{coefs[i] if coefs[i] != 1 else ''}{FN_KA[f]} {a}^\circ" for i, (f, a) in enumerate(terms)]
                val = sum(c * table_value(f, a) for c, (f, a) in zip(coefs, terms))
            else:
                parts = [rf"{FN_KA[f]} {a}^\circ" for f, a in terms]
                val = sp.Mul(*[table_value(f, a) for f, a in terms]) * coefs[0]
                parts[0] = (f"{coefs[0]}" if coefs[0] != 1 else "") + parts[0]
            latex = (" + " if op == "+" else r"\cdot ").join(parts)
            ans = sp.nsimplify(sp.radsimp(sp.sympify(val)))
            vals = ",\\quad ".join(rf"{FN_KA[f]} {a}^\circ = {L(table_value(f, a))}" for f, a in terms)
            steps = [St("ცხრილიდან:", vals), St("ჩავსვათ და გამოვთვალოთ:", rf"{latex} = {L(ans)}")]
            data = {"expr": _sp_expr(terms, coefs, op, d)}
        elif d == 4:
            fn = pick(rng, ["sin", "cos", "tg"])
            base = pick(rng, [30, 45, 60])
            shift, sgn = pick(rng, [(180, -1), (180, 1), (360, -1), (90, 1)])
            a = shift + sgn * base
            ans = sp.nsimplify(FN_SP[fn](sp.rad(a)))
            latex = rf"{FN_KA[fn]} {a}^\circ"
            steps = [St("ჩავწეროთ ცნობილი კუთხის საშუალებით:", rf"{a}^\circ = {shift}^\circ {'+' if sgn > 0 else '-'} {base}^\circ"),
                     St("დაყვანის ფორმულა: დავადგინოთ მეოთხედი და ნიშანი" + (", 90°-ზე ფუნქცია იცვლება (sin↔cos, tg↔ctg)" if shift == 90 else "") + ":",
                        rf"{FN_KA[fn]} {a}^\circ = {L(ans)}")]
            data = {"expr": f"{_fsp(fn)}(rad({a}))"}
        elif d == 5:
            fn = pick(rng, ["sin", "cos"])
            a = pick(rng, [30, 45, 60, 120, 135, 150])
            ans = sp.nsimplify(FN_SP[fn](-sp.rad(a)))
            latex = rf"{FN_KA[fn]}\left(-{rad_latex(a)}\right)"
            steps = [St("რადიანები გრადუსებში:", rf"{rad_latex(a)} = {a}^\circ"),
                     St("cos ლუწია, sin — კენტი:" , r"\cos(-\alpha) = \cos\alpha,\quad \sin(-\alpha) = -\sin\alpha"),
                     St("გამოვთვალოთ:", rf"{latex} = {L(ans)}")]
            data = {"expr": f"{_fsp(fn)}(-pi*{a}/180)"}
        else:
            a = pick(rng, [15, 20, 25, 35, 40, 50, 70, 75, 80])
            c = rng.randint(2, 5)
            ans = sp.Integer(c + 1)
            latex = rf"{c}\sin^2 {a}^\circ + {c}\cos^2 {a}^\circ + \operatorname{{tg}} {a}^\circ\cdot\operatorname{{ctg}} {a}^\circ"
            steps = [St("ძირითადი იგივეობა:", rf"{c}(\sin^2 {a}^\circ + \cos^2 {a}^\circ) = {c}\cdot 1 = {c}"),
                     St("ტანგენსისა და კოტანგენსის ნამრავლი 1-ია:", rf"\operatorname{{tg}} {a}^\circ\cdot\operatorname{{ctg}} {a}^\circ = 1"),
                     St("ჯამი:", rf"{c} + 1 = {c + 1}")]
            data = {"expr": f"{c}*sin(rad({a}))**2 + {c}*cos(rad({a}))**2 + tan(rad({a}))*cot(rad({a}))"}
        return self.finish(prompt_ka="გამოთვალე:", prompt_latex=latex, ans=ans, steps=steps, data=data,
                           answer_format="root" if not ans.is_Rational else "number",
                           hint1="გაიხსენე მნიშვნელობების ცხრილი 0°, 30°, 45°, 60°, 90° კუთხეებისთვის.",
                           hint2="ძირითადი მნიშვნელობები:", hint2_latex=r"\sin 30^\circ = \tfrac{1}{2},\ \sin 45^\circ = \tfrac{\sqrt{2}}{2},\ \sin 60^\circ = \tfrac{\sqrt{3}}{2},\ \operatorname{tg} 45^\circ = 1")

    def verify(self, p):
        expr = sp.sympify(p.data["expr"], locals={"rad": sp.rad})
        close(expr, sp.sympify(p.answer.value))
        same(sp.nsimplify(sp.N(expr, 50), [sp.sqrt(2), sp.sqrt(3)]), sp.sympify(p.answer.value))


def _fsp(fn: str) -> str:
    return {"sin": "sin", "cos": "cos", "tg": "tan", "ctg": "cot"}[fn]


def _sp_expr(terms, coefs, op, d) -> str:
    if d == 1:
        f, a = terms[0]
        return f"{_fsp(f)}(rad({a}))"
    if op == "+":
        return " + ".join(f"{c}*{_fsp(f)}(rad({a}))" for c, (f, a) in zip(coefs, terms))
    return f"{coefs[0]}*" + "*".join(f"{_fsp(f)}(rad({a}))" for f, a in terms)


@register
class RightTriangleTrig(Generator):
    id = "right-triangle-trig"
    topic_id = "right-triangle-trig"
    title_ka = "მართკუთხა სამკუთხედის ტრიგონომეტრია"
    skills = ("sin-cos-tg-definitions", "solve-right-triangle")
    formula_refs = ("right-triangle-trig",)

    TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]

    def build(self, rng, d):
        a, b, c = pick(rng, self.TRIPLES)   # a — opposite to angle A, b — adjacent, c — hypotenuse
        if rng.random() < 0.5:
            a, b = b, a
        if d == 1:
            fn = pick(rng, ["sin", "cos", "tg"])
            ans = {"sin": sp.Rational(a, c), "cos": sp.Rational(b, c), "tg": sp.Rational(a, b)}[fn]
            prompt = f"ABC მართკუთხა სამკუთხედში (∠C = 90°) BC = {a}, AC = {b}, AB = {c}. იპოვე {fn} A."
            what = {"sin": "მოპირდაპირე კათეტი / ჰიპოტენუზა", "cos": "მიმდებარე კათეტი / ჰიპოტენუზა", "tg": "მოპირდაპირე კათეტი / მიმდებარე კათეტი"}[fn]
            steps = [St(f"A კუთხის მოპირდაპირე კათეტია BC, მიმდებარე — AC. {fn} A = {what}:", rf"{FN_KA[fn]} A = {L(ans)}")]
            data = {"kind": "ratio", "fn": fn, "a": a, "b": b}
        elif d in (2, 4):
            ang = pick(rng, [30, 60]) if d == 2 else pick(rng, [30, 45, 60])
            hyp = 2 * rng.randint(2, 12)
            if d == 2:
                ans = sp.nsimplify(hyp * sp.sin(sp.rad(ang)))
                prompt = f"მართკუთხა სამკუთხედის ჰიპოტენუზაა {hyp}, ერთ-ერთი მახვილი კუთხე {ang}°. იპოვე ამ კუთხის მოპირდაპირე კათეტი."
                steps = [St("მოპირდაპირე კათეტი = ჰიპოტენუზა × sin:", rf"a = c\sin {ang}^\circ = {hyp}\cdot {L(sp.sin(sp.rad(ang)))} = {L(ans)}")]
                data = {"kind": "opp", "c": hyp, "ang": ang}
            else:
                adj = rng.randint(2, 12)
                ans = sp.nsimplify(adj / sp.cos(sp.rad(ang)))
                prompt = f"მართკუთხა სამკუთხედის ერთ-ერთი მახვილი კუთხეა {ang}°, ამ კუთხის მიმდებარე კათეტი — {adj}. იპოვე ჰიპოტენუზა."
                steps = [St("cos = მიმდებარე / ჰიპოტენუზა, ამიტომ:", rf"c = \frac{{{adj}}}{{\cos {ang}^\circ}} = \frac{{{adj}}}{{{L(sp.cos(sp.rad(ang)))}}} = {L(ans)}")]
                data = {"kind": "hyp", "adj": adj, "ang": ang}
        elif d == 3:
            k = rng.randint(1, 3)
            ans = sp.Integer(a * k)
            prompt = f"მართკუთხა სამკუთხედში tg A = {a}/{b}, A კუთხის მიმდებარე კათეტი {b * k}-ია. იპოვე მოპირდაპირე კათეტი."
            steps = [St("tg A = მოპირდაპირე / მიმდებარე:", rf"BC = AC\cdot\operatorname{{tg}} A = {b * k}\cdot\frac{{{a}}}{{{b}}} = {a * k}")]
            data = {"kind": "tan-leg", "a": a, "b": b, "k": k}
        elif d == 5:
            ans = sp.Rational(b, c)
            prompt = f"α მახვილი კუთხეა და sin α = {a}/{c}. იპოვე cos α."
            steps = [St("ძირითადი იგივეობა:", rf"\cos^2\alpha = 1 - \sin^2\alpha = 1 - \frac{{{a * a}}}{{{c * c}}} = \frac{{{b * b}}}{{{c * c}}}"),
                     St("α მახვილია, ამიტომ cos α > 0:", rf"\cos\alpha = \frac{{{b}}}{{{c}}}")]
            data = {"kind": "sin2cos", "s": f"{a}/{c}"}
        else:
            ang = pick(rng, [30, 45, 60])
            dist = rng.randint(3, 30)
            ans = sp.nsimplify(dist * sp.tan(sp.rad(ang)))
            prompt = (f"შენობიდან {dist} მ მანძილზე მდგარი დამკვირვებელი შენობის სახურავს ჰორიზონტის მიმართ {ang}° კუთხით ხედავს "
                      "(დამკვირვებლის სიმაღლე უგულებელყავი). იპოვე შენობის სიმაღლე (მ).")
            steps = [St("სიმაღლე — მოპირდაპირე კათეტი, მანძილი — მიმდებარე:", rf"h = {dist}\cdot\operatorname{{tg}} {ang}^\circ = {dist}\cdot {L(sp.tan(sp.rad(ang)))} = {L(ans)}")]
            data = {"kind": "height", "dist": dist, "ang": ang}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           answer_format="root" if not ans.is_Rational else "number",
                           hint1="დახაზე სამკუთხედი, აღნიშნე კუთხე, მისი მოპირდაპირე და მიმდებარე კათეტები.",
                           hint2="განმარტებები:", hint2_latex=r"\sin A = \frac{a}{c},\quad \cos A = \frac{b}{c},\quad \operatorname{tg} A = \frac{a}{b}")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "ratio":
            # triangle C(0,0), A(b,0), B(0,a); measure angle A from coordinates
            A, B, C = P(d["b"], 0), P(0, 0 + d["a"]), P(0, 0)
            angA = sp.Triangle(A, B, C).angles[A]
            same(FN_SP[d["fn"]](angA), v)
        elif k == "opp":
            t = sp.rad(d["ang"])
            B = P(d["c"] * sp.cos(t), d["c"] * sp.sin(t))     # A at origin, hypotenuse AB at angle t
            same(B.y, v)
        elif k == "hyp":
            t = sp.rad(d["ang"])
            B = P(d["adj"], d["adj"] * sp.tan(t))
            close(P(0, 0).distance(B), v)
        elif k == "tan-leg":
            same(sp.Rational(d["a"], d["b"]) * d["b"] * d["k"], v)
        elif k == "sin2cos":
            al = sp.asin(sp.Rational(d["s"]))
            same(sp.cos(al), v)
        else:
            close(d["dist"] * sp.tan(sp.rad(d["ang"])), v)


@register
class TrigIdentities(Generator):
    id = "trig-identities"
    topic_id = "trig-identities"
    title_ka = "ტრიგონომეტრიული იგივეობები"
    skills = ("pythagorean-identity", "quadrant-sign", "double-angle", "tan-from-sin")
    formula_refs = ("trig-pythagorean-identity", "tan-cot-identities", "double-angle")

    TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29)]

    def build(self, rng, d):
        a, b, c = pick(rng, self.TRIPLES)
        if rng.random() < 0.5:
            a, b = b, a
        s, co = sp.Rational(a, c), sp.Rational(b, c)
        if d == 1:
            k = rng.randint(2, 9)
            ang = rng.randint(5, 85)
            ans = sp.Integer(k)
            latex = rf"{k}\sin^2 {ang}^\circ + {k}\cos^2 {ang}^\circ"
            prompt = "გამოთვალე:"
            steps = [St("გამოვიტანოთ საერთო მამრავლი:", rf"{k}(\sin^2 {ang}^\circ + \cos^2 {ang}^\circ)"),
                     St("ძირითადი იგივეობით ფრჩხილი 1-ია:", rf"{k}\cdot 1 = {k}")]
            data = {"kind": "expr", "expr": f"{k}*sin(rad({ang}))**2 + {k}*cos(rad({ang}))**2"}
        elif d == 2:
            latex, prompt = None, f"α მახვილი კუთხეა, cos α = {b}/{c}. იპოვე tg α."
            ans = sp.Rational(a, b)
            steps = [St("ჯერ sin α:", rf"\sin\alpha = \sqrt{{1 - \frac{{{b * b}}}{{{c * c}}}}} = \frac{{{a}}}{{{c}}}"),
                     St("ტანგენსი — სინუსის შეფარდება კოსინუსთან:", rf"\operatorname{{tg}}\alpha = \frac{{{a}}}{{{c}}} : \frac{{{b}}}{{{c}}} = {L(ans)}")]
            data = {"kind": "q", "given": "cos", "val": str(co), "quad": 1, "want": "tg"}
        elif d == 3:
            latex = None
            prompt = f"ცნობილია, რომ sin α = {a}/{c} და 90° < α < 180°. იპოვე cos α."
            ans = -co
            steps = [St("ძირითადი იგივეობა:", rf"\cos^2\alpha = 1 - \frac{{{a * a}}}{{{c * c}}} = \frac{{{b * b}}}{{{c * c}}}"),
                     St("II მეოთხედში კოსინუსი უარყოფითია:", rf"\cos\alpha = -\frac{{{b}}}{{{c}}}")]
            data = {"kind": "q", "given": "sin", "val": str(s), "quad": 2, "want": "cos"}
        elif d == 4:
            latex = None
            q = pick(rng, [3, 4])
            prompt = f"ცნობილია, რომ cos α = −{b}/{c} და α {'III' if q == 3 else 'II'} მეოთხედის კუთხეა. იპოვე sin α."
            ans = -s if q == 3 else s
            steps = [St("ძირითადი იგივეობა:", rf"\sin^2\alpha = 1 - \frac{{{b * b}}}{{{c * c}}} = \frac{{{a * a}}}{{{c * c}}}"),
                     St(f"{'III' if q == 3 else 'II'} მეოთხედში სინუსი {'უარყოფითია' if q == 3 else 'დადებითია'}:", rf"\sin\alpha = {L(ans)}")]
            data = {"kind": "q", "given": "cos", "val": str(-co), "quad": 3 if q == 3 else 2, "want": "sin"}
        elif d == 5:
            latex = None
            prompt = f"α მახვილი კუთხეა, sin α = {a}/{c}. იპოვე sin 2α."
            ans = 2 * s * co
            steps = [St("ჯერ cos α (მახვილი კუთხე — დადებითი):", rf"\cos\alpha = \frac{{{b}}}{{{c}}}"),
                     St("ორმაგი კუთხის ფორმულა:", rf"\sin 2\alpha = 2\sin\alpha\cos\alpha = 2\cdot\frac{{{a}}}{{{c}}}\cdot\frac{{{b}}}{{{c}}} = {L(ans)}")]
            data = {"kind": "q", "given": "sin", "val": str(s), "quad": 1, "want": "sin2"}
        else:
            t = sp.Rational(rng.randint(1, 9), rng.randint(1, 5))
            latex = rf"\frac{{\sin\alpha + \cos\alpha}}{{\sin\alpha - \cos\alpha}},\quad \operatorname{{tg}}\alpha = {L(t)}"
            if t == 1:
                raise ValueError("retry")
            prompt = "გამოთვალე, თუ ცნობილია tg α:"
            ans = (t + 1) / (t - 1)
            steps = [St("მრიცხველი და მნიშვნელი გავყოთ cos α-ზე (cos α ≠ 0, რადგან tg α არსებობს):", r"\frac{\operatorname{tg}\alpha + 1}{\operatorname{tg}\alpha - 1}"),
                     St("ჩავსვათ:", rf"\frac{{{L(t)} + 1}}{{{L(t)} - 1}} = {L(ans)}")]
            data = {"kind": "tanexpr", "t": str(t)}
        return self.finish(prompt_ka=prompt, prompt_latex=latex, ans=ans, steps=steps, data=data, answer_format="number",
                           hint1="ერთი ფუნქციის მნიშვნელობიდან დანარჩენები ძირითადი იგივეობით მიიღება; ნიშანს მეოთხედი განსაზღვრავს.",
                           hint2="იგივეობები:", hint2_latex=r"\sin^2\alpha + \cos^2\alpha = 1,\quad \operatorname{tg}\alpha = \frac{\sin\alpha}{\cos\alpha},\quad \sin 2\alpha = 2\sin\alpha\cos\alpha")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "expr":
            close(sp.sympify(d["expr"], locals={"rad": sp.rad}), v)
            return
        if k == "tanexpr":
            al = sp.atan(sp.Rational(d["t"]))
            close((sp.sin(al) + sp.cos(al)) / (sp.sin(al) - sp.cos(al)), v)
            return
        val = float(sp.Rational(d["val"]))
        # find α in the stated quadrant numerically
        base = math.asin(val) if d["given"] == "sin" else math.acos(val)
        cands = [base, math.pi - base, -base, 2 * math.pi - base, math.pi + base] if d["given"] == "sin" else [base, 2 * math.pi - base]
        lo, hi = (d["quad"] - 1) * math.pi / 2, d["quad"] * math.pi / 2
        al = [x % (2 * math.pi) for x in cands if lo < x % (2 * math.pi) < hi]
        check(al, "no angle in quadrant")
        x = al[0]
        got = {"sin": math.sin(x), "cos": math.cos(x), "tg": math.tan(x), "sin2": math.sin(2 * x)}[d["want"]]
        close(got, v)


@register
class LawOfCosines(Generator):
    id = "law-of-cosines"
    topic_id = "law-of-cosines"
    title_ka = "კოსინუსების თეორემა"
    skills = ("third-side", "cos-of-angle", "angle-from-sides")
    formula_refs = ("law-of-cosines",)

    # integer triangles with a 60° or 120° angle opposite the last side
    T60 = [(3, 8, 7), (5, 8, 7), (5, 21, 19), (7, 15, 13), (8, 15, 13), (16, 21, 19), (1, 1, 1)]
    T120 = [(3, 5, 7), (7, 8, 13), (5, 16, 19), (11, 24, 31), (7, 33, 37), (13, 35, 43)]

    def build(self, rng, d):
        if d in (1, 2):
            ang = 60 if d == 1 else 120
            a, b, c = pick(rng, self.T60[:-1] if ang == 60 else self.T120)
            k = rng.randint(1, 2)
            a, b, c = a * k, b * k, c * k
            ans = sp.Integer(c)
            prompt = f"სამკუთხედის ორი გვერდია {a} და {b}, მათ შორის კუთხე {ang}°. იპოვე მესამე გვერდი."
            cosv = sp.Rational(1, 2) if ang == 60 else sp.Rational(-1, 2)
            steps = [St("კოსინუსების თეორემა:", r"c^2 = a^2 + b^2 - 2ab\cos\gamma"),
                     St("ჩავსვათ:", rf"c^2 = {a * a} + {b * b} - 2\cdot {a}\cdot {b}\cdot\left({L(cosv)}\right) = {c * c}"),
                     St("ფესვი:", rf"c = {c}")]
            data = {"kind": "sas", "a": a, "b": b, "ang": ang}
        elif d == 3:
            a, b = rng.randint(2, 9), rng.randint(2, 9)
            ang = pick(rng, [45, 135, 30, 150])
            cosv = sp.cos(sp.rad(ang))
            ans = sp.sqrt(sp.nsimplify(a * a + b * b - 2 * a * b * cosv))
            prompt = f"სამკუთხედის ორი გვერდია {a} და {b}, მათ შორის კუთხე {ang}°. იპოვე მესამე გვერდის კვადრატი."
            ans = sp.nsimplify(a * a + b * b - 2 * a * b * cosv)
            steps = [St("კოსინუსების თეორემა:", r"c^2 = a^2 + b^2 - 2ab\cos\gamma"),
                     St("ჩავსვათ:", rf"c^2 = {a * a} + {b * b} - 2\cdot {a}\cdot {b}\cdot\left({L(cosv)}\right) = {L(ans)}")]
            data = {"kind": "sas2", "a": a, "b": b, "ang": ang}
        elif d == 4:
            while True:
                a, b, c = sorted(rng.sample(range(2, 15), 3))
                if a + b > c:
                    break
            ans = sp.Rational(a * a + b * b - c * c, 2 * a * b)
            prompt = f"სამკუთხედის გვერდებია {a}, {b} და {c}. იპოვე უდიდესი კუთხის კოსინუსი."
            steps = [St("უდიდესი კუთხე უდიდესი გვერდის ({c}) პირდაპირ მდებარეობს:".format(c=c), r"\cos\gamma = \frac{a^2 + b^2 - c^2}{2ab}"),
                     St("ჩავსვათ:", rf"\cos\gamma = \frac{{{a * a} + {b * b} - {c * c}}}{{2\cdot {a}\cdot {b}}} = {L(ans)}"),
                     St("ნიშანი გვეუბნება სამკუთხედის სახეს: " + ("cos γ < 0 — სამკუთხედი ბლაგვკუთხაა." if ans < 0 else ("cos γ = 0 — სამკუთხედი მართკუთხაა." if ans == 0 else "cos γ > 0 — უდიდესი კუთხე მახვილია, სამკუთხედი მახვილკუთხაა.")))]
            data = {"kind": "cos", "s": [a, b, c]}
        elif d == 5:
            ang = pick(rng, [60, 120])
            a, b, c = pick(rng, self.T60[:-1] if ang == 60 else self.T120)
            ans = sp.Integer(ang)
            prompt = f"სამკუთხედის გვერდებია {a}, {b} და {c}. იპოვე {c} სიგრძის გვერდის მოპირდაპირე კუთხე."
            cosv = sp.Rational(a * a + b * b - c * c, 2 * a * b)
            steps = [St("კოსინუსების თეორემიდან:", rf"\cos\gamma = \frac{{{a * a} + {b * b} - {c * c}}}{{2\cdot {a}\cdot {b}}} = {L(cosv)}"),
                     St("კუთხე 0°-სა და 180°-ს შორისაა:", rf"\gamma = {ang}^\circ")]
            data = {"kind": "angle", "s": [a, b, c]}
            return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="degrees", unit_latex=r"^\circ",
                               hint1="სამი გვერდით კუთხე კოსინუსების თეორემიდან გამოითვლება.",
                               hint2="ფორმულა:", hint2_latex=r"\cos\gamma = \frac{a^2 + b^2 - c^2}{2ab}")
        else:
            a, b = rng.randint(2, 10), rng.randint(2, 10)
            ang = 60
            d1sq = a * a + b * b - a * b       # diagonal opposite the 60° angle
            d2sq = a * a + b * b + a * b
            ans = sp.Integer(d1sq + d2sq)
            prompt = f"პარალელოგრამის გვერდებია {a} და {b}, მახვილი კუთხე 60°. იპოვე მისი დიაგონალების კვადრატების ჯამი."
            steps = [St("მცირე დიაგონალი მახვილი კუთხის პირდაპირ (კოსინუსების თეორემა, cos 60° = ½):", rf"d_1^2 = {a * a} + {b * b} - {a * b} = {d1sq}"),
                     St("დიდი დიაგონალი ბლაგვი (120°) კუთხის პირდაპირ (cos 120° = −½):", rf"d_2^2 = {a * a} + {b * b} + {a * b} = {d2sq}"),
                     St("ჯამი (შემოწმება: d₁² + d₂² = 2(a² + b²)):", rf"{d1sq} + {d2sq} = {d1sq + d2sq} = 2({a * a} + {b * b})")]
            data = {"kind": "para", "a": a, "b": b, "ang": ang}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="ორი გვერდი და მათ შორის კუთხე, ან სამი გვერდი — ეს კოსინუსების თეორემის შემთხვევაა.",
                           hint2="კოსინუსების თეორემა:", hint2_latex=r"c^2 = a^2 + b^2 - 2ab\cos\gamma")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k in ("sas", "sas2"):
            t = sp.rad(d["ang"])
            A, B = P(d["a"], 0), P(d["b"] * sp.cos(t), d["b"] * sp.sin(t))
            dist2 = sp.nsimplify(sp.expand((A.x - B.x) ** 2 + (A.y - B.y) ** 2))
            same(sp.sqrt(dist2) if k == "sas" else dist2, v)
        elif k in ("cos", "angle"):
            a, b, c = d["s"]
            X, Y = sp.symbols("X Y", real=True)
            sol = [s_ for s_ in sp.solve([X**2 + Y**2 - b**2, (X - a)**2 + Y**2 - c**2], [X, Y], dict=True) if s_[Y].is_positive]
            Cp = P(sol[0][X], sol[0][Y])            # vertex: O(0,0)=angle γ between sides a (to (a,0)) and b (to Cp)
            cosg = Cp.x / b
            same(cosg, v) if k == "cos" else close(sp.deg(sp.acos(cosg)), v)
        else:
            a, b = d["a"], d["b"]
            t = sp.rad(d["ang"])
            O, A, D = P(0, 0), P(a, 0), P(b * sp.cos(t), b * sp.sin(t))
            C = A + D
            same(sp.expand(O.distance(C) ** 2 + A.distance(D) ** 2), v)


@register
class LawOfSines(Generator):
    id = "law-of-sines"
    topic_id = "law-of-sines"
    title_ka = "სინუსების თეორემა"
    skills = ("side-from-angles", "circumradius")
    formula_refs = ("law-of-sines", "circumscribed-circle-radius")

    def build(self, rng, d):
        if d in (1, 3, 5):
            A_, B_ = pick(rng, [(30, 90), (30, 45), (45, 30), (60, 45), (45, 60), (30, 60), (60, 30), (30, 120), (45, 135), (120, 30)]) if d > 1 else pick(rng, [(30, 90), (90, 30), (30, 150), (150, 30)])
            if A_ + B_ >= 180:
                raise ValueError("retry")
            a = 2 * rng.randint(1, 10)
            ans = sp.nsimplify(sp.radsimp(a * sp.sin(sp.rad(B_)) / sp.sin(sp.rad(A_))))
            prompt = f"ABC სამკუთხედში BC = {a}, ∠A = {A_}°, ∠B = {B_}°. იპოვე AC."
            steps = [St("სინუსების თეორემა: გვერდები მოპირდაპირე კუთხეების სინუსების პროპორციულია:", r"\frac{BC}{\sin A} = \frac{AC}{\sin B}"),
                     St("ამოვხსნათ:", rf"AC = \frac{{{a}\cdot\sin {B_}^\circ}}{{\sin {A_}^\circ}} = \frac{{{a}\cdot {L(sp.sin(sp.rad(B_)))}}}{{{L(sp.sin(sp.rad(A_)))}}} = {L(ans)}")]
            data = {"kind": "side", "a": a, "A": A_, "B": B_}
        elif d in (2, 4):
            A_ = pick(rng, [30, 150, 90]) if d == 2 else pick(rng, [45, 60, 120, 135])
            R = rng.randint(1, 12)
            a = sp.nsimplify(2 * R * sp.sin(sp.rad(A_)))
            ans = sp.Integer(R)
            prompt = f"სამკუთხედის ერთ-ერთი გვერდია {L(a).replace(chr(92) + 'sqrt{', '√').replace('}', '')}, მის პირდაპირ კუთხე {A_}°. იპოვე შემოხაზული წრეწირის რადიუსი."
            steps = [St("სინუსების თეორემის გაფართოებული სახე:", r"\frac{a}{\sin\alpha} = 2R"),
                     St("ჩავსვათ:", rf"R = \frac{{{L(a)}}}{{2\sin {A_}^\circ}} = \frac{{{L(a)}}}{{2\cdot {L(sp.sin(sp.rad(A_)))}}} = {R}")]
            data = {"kind": "R", "a": str(a), "A": A_}
        else:
            R = rng.randint(1, 12)
            A_ = pick(rng, [30, 45, 60, 90, 120, 135, 150])
            ans = sp.nsimplify(2 * R * sp.sin(sp.rad(A_)))
            prompt = f"სამკუთხედზე შემოხაზული წრეწირის რადიუსია {R}, ერთ-ერთი კუთხე — {A_}°. იპოვე ამ კუთხის მოპირდაპირე გვერდი."
            steps = [St("სინუსების თეორემით:", rf"a = 2R\sin\alpha = 2\cdot {R}\cdot {L(sp.sin(sp.rad(A_)))} = {L(ans)}")]
            data = {"kind": "chord", "R": R, "A": A_}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           answer_format="root" if not sp.sympify(ans).is_Rational else "number",
                           hint1="ცნობილია გვერდი და მისი მოპირდაპირე კუთხე? — სინუსების თეორემის დროა.",
                           hint2="სინუსების თეორემა:", hint2_latex=r"\frac{a}{\sin\alpha} = \frac{b}{\sin\beta} = \frac{c}{\sin\gamma} = 2R")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "side":
            # build: A at origin, AB along x; rays from A at angle A and from B at 180-B meet at C
            Ad, Bd = sp.rad(d["A"]), sp.rad(d["B"])
            A = P(0, 0)
            Bp = P(1, 0)
            rayA = sp.Line(A, P(sp.cos(Ad), sp.sin(Ad)))
            rayB = sp.Line(Bp, Bp + P(-sp.cos(Bd), sp.sin(Bd)))
            C = rayA.intersection(rayB)[0]
            scale = d["a"] / Bp.distance(C)                  # make BC = a
            close(A.distance(C) * scale, v)
        elif k == "R":
            # chord of length a in a circle of radius R subtends central angle 2A (or 360-2A): a = 2R sin A
            Rs = sp.Symbol("R", positive=True)
            Bp = P(Rs, 0)
            Cp = P(Rs * sp.cos(2 * sp.rad(d["A"])), Rs * sp.sin(2 * sp.rad(d["A"])))
            sol = sp.solve(Bp.distance(Cp) ** 2 - sp.sympify(d["a"]) ** 2, Rs)
            close(sol[0], v)
        else:
            Rr = d["R"]
            Bp, Cp = P(Rr, 0), P(Rr * sp.cos(2 * sp.rad(d["A"])), Rr * sp.sin(2 * sp.rad(d["A"])))
            close(Bp.distance(Cp), v)


@register
class TrigEquation(Generator):
    id = "trig-equation"
    topic_id = "trig-equations"
    title_ka = "უმარტივესი ტრიგონომეტრიული განტოლებები"
    skills = ("sin-eq", "cos-eq", "tan-eq", "roots-in-interval")
    formula_refs = ("trig-equations",)

    def build(self, rng, d):
        fn = pick(rng, ["sin", "cos"]) if d != 3 else "tg"
        if d in (1, 2):
            val = pick(rng, [0, sp.Rational(1, 2), sp.sqrt(2) / 2, sp.sqrt(3) / 2, 1, -sp.Rational(1, 2), -1])
        elif d == 3:
            val = pick(rng, [1, -1, sp.sqrt(3), sp.sqrt(3) / 3, -sp.sqrt(3), 0])
        else:
            val = pick(rng, [sp.Rational(1, 2), sp.sqrt(2) / 2, sp.sqrt(3) / 2, -sp.Rational(1, 2), -sp.sqrt(3) / 2])
        # all table values are taken at multiples of 15° — exact comparison there is enough
        roots = [a for a in range(0, 360, 15) if (fn != "tg" or a % 180 != 90) and abs(float(exact(fn, a)) - float(val)) < 1e-12]
        check(roots, "no roots")
        eq = rf"{FN_KA[fn]} x = {L(val)}"
        if d == 1:
            ans = sp.Integer(roots[0]) if roots[0] > 0 else sp.Integer(roots[1] if len(roots) > 1 else 360)
            prompt = "იპოვე განტოლების უმცირესი დადებითი ამონახსნი (გრადუსებში):"
            kind = "min-pos"
        elif d in (2, 3):
            ans = sp.Integer(len(roots))
            prompt = "რამდენი ამონახსნი აქვს განტოლებას [0°; 360°) შუალედში?"
            kind = "count"
        elif d == 4:
            ans = sp.Integer(sum(roots))
            prompt = "იპოვე განტოლების ამონახსნების ჯამი [0°; 360°) შუალედში (გრადუსებში):"
            kind = "sum"
        elif d == 5:
            # sin 2x = val on [0;180): x = roots/2
            rts = [r / 2 for r in roots]
            ans = sp.nsimplify(sum(rts))
            eq = rf"{FN_KA[fn]} 2x = {L(val)}"
            prompt = "იპოვე განტოლების ამონახსნების ჯამი [0°; 180°) შუალედში (გრადუსებში):"
            kind = "sum2"
            roots = rts
        else:
            # 2 sin² x − 3 sin x + 1 = 0 type: t = sin x, roots t=1, t=1/2
            fn = pick(rng, ["sin", "cos"])
            eq = rf"2{FN_KA[fn]}^2 x - 3{FN_KA[fn]} x + 1 = 0"
            rts = sorted(a for a in range(0, 360, 15) if exact(fn, a) in (1, sp.Rational(1, 2)))
            ans = sp.Integer(len(rts))
            prompt = "რამდენი ამონახსნი აქვს განტოლებას [0°; 360°) შუალედში?"
            steps = [St(f"ჩანაცვლება t = {fn} x:", r"2t^2 - 3t + 1 = 0 \Rightarrow t_1 = 1,\ t_2 = \frac{1}{2}"),
                     St("ორივე მნიშვნელობა [−1; 1]-შია — ორივე გვაძლევს ამონახსნებს:", ",\\ ".join(f"{r}^\\circ" for r in rts)),
                     St("რაოდენობა:", str(len(rts)))]
            return self.finish(prompt_ka=prompt, prompt_latex=eq, ans=ans, steps=steps, data={"kind": "quad", "fn": fn},
                               answer_format="integer",
                               hint1="განტოლება კვადრატულია ფუნქციის მიმართ — შემოიტანე ახალი ცვლადი.",
                               hint2="t = sin x (ან cos x), |t| ≤ 1.", hint2_latex=r"2t^2 - 3t + 1 = 0")
        listing = ",\\ ".join(rf"{ltx(sp.nsimplify(r))}^\circ" for r in roots)
        steps = [St("ერთეულოვან წრეწირზე ვიპოვოთ კუთხეები, რომლებისთვისაც ფუნქცია ამ მნიშვნელობას იღებს" + (" (2x-ისთვის [0°; 360°), შემდეგ ვყოფთ 2-ზე)" if kind == "sum2" else "") + ":", listing)]
        if kind == "min-pos":
            steps.append(St("უმცირესი დადებითი:", rf"{ans}^\circ"))
        elif kind == "count":
            steps.append(St("რაოდენობა:", str(ans)))
        else:
            steps.append(St("ჯამი:", rf"{ltx(ans)}^\circ"))
        fmt = "integer" if kind == "count" else "degrees"
        return self.finish(prompt_ka=prompt, prompt_latex=eq, ans=ans, steps=steps,
                           data={"kind": kind, "fn": fn, "val": str(val)}, answer_format=fmt,
                           unit_latex=r"^\circ" if fmt == "degrees" else "",
                           hint1="დახაზე ერთეულოვანი წრეწირი: sin — ორდინატა, cos — აბსცისა, tg — მათი შეფარდება.",
                           hint2="ზოგადი ამონახსნები:", hint2_latex=r"\sin x = a:\ x = (-1)^k\arcsin a + 180^\circ k;\quad \cos x = a:\ x = \pm\arccos a + 360^\circ k")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        fns = {"sin": math.sin, "cos": math.cos, "tg": math.tan}
        k = d["kind"]
        if k == "quad":
            f = fns[d["fn"]]
            g = lambda a: 2 * f(math.radians(a)) ** 2 - 3 * f(math.radians(a)) + 1  # noqa: E731
            roots = _grid_roots(g, 0, 360)
        else:
            f = fns[d["fn"]]
            val = float(sp.sympify(d["val"]))
            mult = 2 if k == "sum2" else 1
            hi = 180 if k == "sum2" else 360
            roots = _grid_roots(lambda a: f(math.radians(mult * a)) - val, 0, hi, tangent=d["fn"] == "tg")
        if k in ("count", "quad"):
            same(len(roots), v)
        elif k == "min-pos":
            pos = [r for r in roots if r > 1e-9] or [360.0]
            close(min(pos), v, tol=1e-6)
        else:
            close(sum(roots), v, tol=1e-6)


def _grid_roots(g, lo, hi, tangent=False):
    """Roots of g on [lo, hi) found on a 0.25° grid, refined by bisection; touching roots detected via |g| minima."""
    roots = []
    step = 0.25
    xs = [lo + i * step for i in range(int((hi - lo) / step) + 1)]
    for x in xs[:-1]:
        if x >= hi:
            break
        gx = g(x)
        if abs(gx) < 1e-12:
            roots.append(x)
            continue
        x2 = x + step
        g2 = g(x2)
        if tangent and abs(gx) > 1e6 or tangent and abs(g2) > 1e6:
            continue
        if gx * g2 < 0 and not (tangent and abs(gx - g2) > 10):
            a, b = x, x2
            for _ in range(60):
                m = (a + b) / 2
                if g(a) * g(m) <= 0:
                    b = m
                else:
                    a = m
            roots.append((a + b) / 2)
        else:
            # touching root (double root, e.g. sin x = 1)
            gm = g(x + step / 2)
            if abs(gm) < 1e-9 and abs(gm) < abs(gx) and abs(gm) < abs(g2):
                roots.append(x + step / 2)
    out = []
    for r in sorted(roots):
        if r < hi - 1e-9 and (not out or abs(r - out[-1]) > 1e-6):
            out.append(r)
    return out
