"""Generators: planimetry. Verification builds the figure in coordinates (SymPy
geometry) or solves the defining equations, independently of the solution text."""

from __future__ import annotations

import sympy as sp

import math

from mathos.generators.base import Generator, St, check, close, ltx, pick, same
from mathos.generators.registry import register

TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25), (12, 16, 20), (20, 21, 29), (9, 40, 41)]
P = sp.Point


def deg(v) -> str:
    return rf"{ltx(v)}^\circ"


def tri_from_sides(a, b, c):
    """Triangle with BC = a, CA = b, AB = c built in coordinates: A(0,0), B(c,0)."""
    A, B = P(0, 0), P(c, 0)
    X, Y = sp.symbols("X Y", real=True)
    sol = [s for s in sp.solve([X**2 + Y**2 - b**2, (X - c)**2 + Y**2 - a**2], [X, Y], dict=True) if s[Y].is_positive]
    check(len(sol) == 1, "triangle does not exist")
    return sp.Triangle(A, B, P(sol[0][X], sol[0][Y]))


def tri_sas(b, c, angle_deg):
    """Triangle with AB = c, AC = b and angle A."""
    t = sp.rad(angle_deg)
    return sp.Triangle(P(0, 0), P(c, 0), P(b * sp.cos(t), b * sp.sin(t)))


# ================================================================ triangles
@register
class TriangleAngles(Generator):
    id = "triangle-angles"
    topic_id = "triangles"
    title_ka = "სამკუთხედის კუთხეები"
    skills = ("angle-sum", "isosceles", "exterior-angle", "ratio")
    formula_refs = ("triangle-angle-sum",)

    def build(self, rng, d):
        A_, B_, C_ = sp.symbols("A B C")
        if d == 1:
            a, b = rng.randint(20, 100), rng.randint(20, 100)
            if a + b >= 170:
                raise ValueError("retry")
            ans = 180 - a - b
            prompt = f"სამკუთხედის ორი კუთხეა {a}° და {b}°. იპოვე მესამე კუთხე (გრადუსებში)."
            steps = [St("სამკუთხედის კუთხეების ჯამი 180°-ია:", rf"\angle C = 180^\circ - {a}^\circ - {b}^\circ = {deg(ans)}")]
            eqs, target = [A_ - a, B_ - b, A_ + B_ + C_ - 180], C_
        elif d == 2:
            v = 2 * rng.randint(10, 80)
            ans = (180 - v) // 2
            prompt = f"ტოლფერდა სამკუთხედის წვეროსთან მდებარე კუთხე (ფერდებს შორის) {v}°-ია. იპოვე ფუძესთან მდებარე კუთხე."
            steps = [St("ტოლფერდა სამკუთხედში ფუძესთან კუთხეები ტოლია — აღვნიშნოთ x:", rf"x + x + {v}^\circ = 180^\circ"),
                     St("ამოვხსნათ:", rf"2x = {180 - v}^\circ \Rightarrow x = {deg(ans)}")]
            eqs, target = [C_ - v, A_ - B_, A_ + B_ + C_ - 180], A_
        elif d == 3:
            while True:
                r = sorted(rng.sample(range(1, 10), 3))
                if 180 % sum(r) == 0:
                    break
            k = 180 // sum(r)
            ans = r[2] * k
            prompt = f"სამკუთხედის კუთხეები შეეფარდება როგორც {r[0]} : {r[1]} : {r[2]}. იპოვე უდიდესი კუთხე."
            steps = [St("აღვნიშნოთ კუთხეები: " + f"{r[0]}x, {r[1]}x, {r[2]}x. მათი ჯამი 180°:", rf"{sum(r)}x = 180^\circ \Rightarrow x = {k}^\circ"),
                     St("უდიდესი კუთხე:", rf"{r[2]}\cdot {k}^\circ = {deg(ans)}")]
            eqs, target = [A_ * r[1] - B_ * r[0], B_ * r[2] - C_ * r[1], A_ + B_ + C_ - 180], C_
        elif d == 4:
            a = rng.randint(25, 80)
            ext = rng.randint(a + 10, 170)
            ans = ext - a
            prompt = f"ABC სამკუთხედში ∠A = {a}°, ხოლო C წვეროსთან გარე კუთხე {ext}°-ია. იპოვე ∠B."
            steps = [St("გარე კუთხე უდრის მის არამოსაზღვრე ორი შიგა კუთხის ჯამს:", rf"{ext}^\circ = \angle A + \angle B"),
                     St("ამოვხსნათ:", rf"\angle B = {ext}^\circ - {a}^\circ = {deg(ans)}")]
            eqs, target = [A_ - a, (180 - C_) - ext, A_ + B_ + C_ - 180], B_
        elif d == 5:
            a, b = 2 * rng.randint(15, 50), 2 * rng.randint(15, 50)
            if a + b >= 170:
                raise ValueError("retry")
            ans = 180 - a // 2 - b // 2
            prompt = f"ABC სამკუთხედში ∠A = {a}°, ∠B = {b}°. A და B კუთხეების ბისექტრისები იკვეთება O წერტილში. იპოვე ∠AOB."
            steps = [St("ბისექტრისა კუთხეს შუაზე ყოფს:", rf"\angle OAB = {a // 2}^\circ,\quad \angle OBA = {b // 2}^\circ"),
                     St("AOB სამკუთხედში:", rf"\angle AOB = 180^\circ - {a // 2}^\circ - {b // 2}^\circ = {deg(ans)}")]
            # independent: 90 + C/2
            eqs, target = [A_ - a, B_ - b, A_ + B_ + C_ - 180], None
            data = {"eqs": [str(e) for e in eqs], "kind": "bisectors"}
        else:
            ext = rng.randint(91, 160)
            ans = 2 * ext - 180
            prompt = f"ტოლფერდა სამკუთხედის ფუძესთან გარე კუთხე {ext}°-ია. იპოვე წვეროსთან მდებარე კუთხე (ფერდებს შორის)."
            steps = [St("ფუძესთან შიგა კუთხე — გარეს მოსაზღვრე:", rf"180^\circ - {ext}^\circ = {180 - ext}^\circ"),
                     St("ფუძესთან ორივე კუთხე ტოლია, ამიტომ წვეროსთან:", rf"180^\circ - 2\cdot {180 - ext}^\circ = {deg(ans)}")]
            eqs, target = [A_ - B_, (180 - A_) - ext, A_ + B_ + C_ - 180], C_
        data = {"eqs": [str(e) for e in eqs], "target": str(target) if target is not None else None}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="degrees", unit_latex=r"^\circ",
                           hint1="დაიწყე ნახაზით და აღნიშნე ცნობილი კუთხეები.",
                           hint2="სამკუთხედის კუთხეების ჯამი 180°-ია; გარე კუთხე = ორი არამოსაზღვრე შიგა კუთხის ჯამი.",
                           hint2_latex=r"\angle A + \angle B + \angle C = 180^\circ")

    def verify(self, p):
        A_, B_, C_ = sp.symbols("A B C")
        sol = sp.solve([sp.sympify(e) for e in p.data["eqs"]], [A_, B_, C_], dict=True)
        check(len(sol) == 1 and all(v > 0 for v in sol[0].values()), "angles must be positive")
        v = sp.sympify(p.data["target"]).subs(sol[0]) if p.data["target"] else 90 + sol[0][C_] / 2
        same(v, sp.sympify(p.answer.value))


@register
class Pythagoras(Generator):
    id = "pythagoras"
    topic_id = "pythagorean-theorem"
    title_ka = "პითაგორას თეორემა"
    skills = ("hypotenuse", "leg", "diagonal", "height")
    formula_refs = ("pythagorean-theorem",)

    def build(self, rng, d):
        k = rng.randint(1, 3)
        a, b, c = (k * t for t in pick(rng, TRIPLES))
        if d == 1:
            ans = sp.Integer(c)
            prompt = f"მართკუთხა სამკუთხედის კათეტებია {a} და {b}. იპოვე ჰიპოტენუზა."
            steps = [St("პითაგორას თეორემა:", rf"c^2 = a^2 + b^2 = {a}^2 + {b}^2 = {a * a} + {b * b} = {c * c}"),
                     St("ფესვი:", rf"c = \sqrt{{{c * c}}} = {c}")]
            data = {"kind": "seg", "pts": [[0, b], [a, 0]]}
        elif d == 2:
            ans = sp.Integer(b)
            prompt = f"მართკუთხა სამკუთხედის ჰიპოტენუზაა {c}, ერთ-ერთი კათეტი — {a}. იპოვე მეორე კათეტი."
            steps = [St("პითაგორას თეორემიდან:", rf"b^2 = c^2 - a^2 = {c * c} - {a * a} = {b * b}"),
                     St("ფესვი:", rf"b = {b}")]
            data = {"kind": "leg", "a": a, "c": c}
        elif d == 3:
            a, b = rng.sample(range(1, 10), 2)
            ans = sp.sqrt(a * a + b * b)
            if ans.is_Integer:
                raise ValueError("retry")
            prompt = f"მართკუთხა სამკუთხედის კათეტებია {a} და {b}. იპოვე ჰიპოტენუზა."
            steps = [St("პითაგორას თეორემა:", rf"c^2 = {a}^2 + {b}^2 = {a * a + b * b}"),
                     St("ფესვი (გავამარტივოთ, თუ შეიძლება):", rf"c = \sqrt{{{a * a + b * b}}} = {sp.latex(ans)}")]
            data = {"kind": "seg", "pts": [[0, b], [a, 0]]}
        elif d == 4:
            w, h = rng.randint(2, 12), rng.randint(2, 12)
            if w == h:
                raise ValueError("retry")
            ans = sp.sqrt(w * w + h * h)
            prompt = f"მართკუთხედის გვერდებია {w} და {h}. იპოვე მისი დიაგონალი."
            steps = [St("დიაგონალი მართკუთხედს ორ მართკუთხა სამკუთხედად ყოფს — დიაგონალი ჰიპოტენუზაა:", rf"d^2 = {w}^2 + {h}^2 = {w * w + h * h}"),
                     St("ფესვი:", rf"d = {sp.latex(ans)}")]
            data = {"kind": "seg", "pts": [[0, 0], [w, h]]}
        elif d == 5:
            ans = sp.Integer(b)
            prompt = f"ტოლფერდა სამკუთხედის ფუძეა {2 * a}, ფერდი — {c}. იპოვე ფუძეზე დაშვებული სიმაღლე."
            steps = [St("ტოლფერდა სამკუთხედში ფუძეზე დაშვებული სიმაღლე მედიანაცაა — ფუძეს შუაზე ყოფს:", rf"\frac{{{2 * a}}}{{2}} = {a}"),
                     St("მართკუთხა სამკუთხედიდან (ფერდი — ჰიპოტენუზა):", rf"h = \sqrt{{{c}^2 - {a}^2}} = \sqrt{{{c * c - a * a}}} = {b}")]
            data = {"kind": "iso-h", "base": 2 * a, "side": c}
        else:
            ans = sp.Integer(c)
            prompt = f"რომბის დიაგონალებია {2 * a} და {2 * b}. იპოვე რომბის გვერდი."
            steps = [St("რომბის დიაგონალები ურთიერთმართობულია და გადაკვეთის წერტილით შუაზე იყოფა:", rf"\frac{{{2 * a}}}{{2}} = {a},\quad \frac{{{2 * b}}}{{2}} = {b}"),
                     St("გვერდი — მართკუთხა სამკუთხედის ჰიპოტენუზა:", rf"s = \sqrt{{{a}^2 + {b}^2}} = \sqrt{{{c * c}}} = {c}")]
            data = {"kind": "seg", "pts": [[a, 0], [0, b]]}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="იპოვე მართკუთხა სამკუთხედი, რომლის გვერდია საძიებელი მონაკვეთი.",
                           hint2="პითაგორას თეორემა: ჰიპოტენუზის კვადრატი კათეტების კვადრატების ჯამია.",
                           hint2_latex=r"c^2 = a^2 + b^2")

    def verify(self, p):
        d = p.data
        if d["kind"] == "seg":
            v = P(*d["pts"][0]).distance(P(*d["pts"][1]))
        elif d["kind"] == "leg":
            X = sp.Symbol("X", positive=True)
            v = sp.solve(d["a"] ** 2 + X**2 - d["c"] ** 2, X)[0]
        else:
            T = tri_from_sides(d["side"], d["side"], d["base"])
            v = T.altitudes[T.vertices[2]].length
        same(v, sp.sympify(p.answer.value))


@register
class TriangleArea(Generator):
    id = "triangle-area"
    topic_id = "perimeter-area"
    title_ka = "სამკუთხედის ფართობი"
    skills = ("base-height", "sine-area", "heron", "equilateral")
    formula_refs = ("triangle-area", "triangle-area-sine", "heron-formula")

    def build(self, rng, d):
        if d == 1:
            a, h = rng.randint(2, 20), rng.randint(2, 20)
            ans = sp.Rational(a * h, 2)
            prompt = f"სამკუთხედის გვერდია {a} სმ, მასზე დაშვებული სიმაღლე — {h} სმ. იპოვე ფართობი (სმ²)."
            steps = [St("ფართობი — ფუძისა და სიმაღლის ნამრავლის ნახევარი:", rf"S = \frac{{a h}}{{2}} = \frac{{{a}\cdot {h}}}{{2}} = {ltx(ans)}")]
            data = {"kind": "tri", "pts": [[0, 0], [a, 0], [rng.randint(-3, a + 3), h]]}
        elif d == 2:
            a, b = rng.randint(2, 20), rng.randint(2, 20)
            ans = sp.Rational(a * b, 2)
            prompt = f"მართკუთხა სამკუთხედის კათეტებია {a} და {b}. იპოვე ფართობი."
            steps = [St("მართკუთხა სამკუთხედში ერთი კათეტი მეორეზე დაშვებული სიმაღლეა:", rf"S = \frac{{{a}\cdot {b}}}{{2}} = {ltx(ans)}")]
            data = {"kind": "tri", "pts": [[0, 0], [a, 0], [0, b]]}
        elif d in (3, 5):
            b, c = rng.randint(2, 16), rng.randint(2, 16)
            ang = pick(rng, [30, 150]) if d == 3 else pick(rng, [45, 60, 120, 135])
            s = sp.sin(sp.rad(ang))
            ans = sp.nsimplify(sp.Rational(b * c, 2) * s)
            prompt = f"სამკუთხედის ორი გვერდია {b} და {c}, მათ შორის კუთხე {ang}°. იპოვე ფართობი."
            steps = [St("ორი გვერდისა და მათ შორის კუთხის ფორმულა:", r"S = \frac{1}{2}ab\sin\gamma"),
                     St("გავიხსენოთ სინუსის მნიშვნელობა:", rf"\sin {ang}^\circ = {sp.latex(s)}"),
                     St("ჩავსვათ:", rf"S = \frac{{1}}{{2}}\cdot {b}\cdot {c}\cdot {sp.latex(s)} = {sp.latex(ans)}")]
            data = {"kind": "sas", "b": b, "c": c, "ang": ang}
        elif d == 4:
            a, b, c = pick(rng, [(13, 14, 15), (5, 5, 6), (5, 5, 8), (10, 10, 12), (7, 15, 20), (9, 10, 17), (10, 17, 21), (13, 20, 21), (6, 25, 29)])
            k = rng.randint(1, 2)
            a, b, c = a * k, b * k, c * k
            pp = sp.Rational(a + b + c, 2)
            ans = sp.sqrt(pp * (pp - a) * (pp - b) * (pp - c))
            prompt = f"სამკუთხედის გვერდებია {a}, {b} და {c}. იპოვე ფართობი."
            steps = [St("ნახევარპერიმეტრი:", rf"p = \frac{{{a} + {b} + {c}}}{{2}} = {ltx(pp)}"),
                     St("ჰერონის ფორმულა:", rf"S = \sqrt{{p(p - a)(p - b)(p - c)}} = \sqrt{{{ltx(pp)}\cdot {ltx(pp - a)}\cdot {ltx(pp - b)}\cdot {ltx(pp - c)}}}"),
                     St("გამოვთვალოთ:", rf"S = \sqrt{{{ltx(ans ** 2)}}} = {sp.latex(ans)}")]
            data = {"kind": "sss", "s": [a, b, c]}
        else:
            a = rng.randint(2, 12)
            ans = sp.sqrt(3) * a * a / 4
            prompt = f"ტოლგვერდა სამკუთხედის გვერდია {a}. იპოვე მისი ფართობი."
            steps = [St("ტოლგვერდა სამკუთხედის ყველა კუთხე 60°-ია:", r"S = \frac{1}{2}a^2\sin 60^\circ = \frac{a^2\sqrt{3}}{4}"),
                     St("ჩავსვათ:", rf"S = \frac{{{a}^2\sqrt{{3}}}}{{4}} = {sp.latex(ans)}")]
            data = {"kind": "sss", "s": [a, a, a]}
        if not sp.sympify(ans).is_Rational and d == 4:
            raise ValueError("retry")
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="შეარჩიე ფორმულა იმის მიხედვით, რა არის მოცემული: ფუძე და სიმაღლე, ორი გვერდი და კუთხე, თუ სამი გვერდი.",
                           hint2="ფართობის ფორმულები:", hint2_latex=r"S = \frac{ah}{2},\quad S = \frac{1}{2}ab\sin\gamma,\quad S = \sqrt{p(p-a)(p-b)(p-c)}")

    def verify(self, p):
        d = p.data
        if d["kind"] == "tri":
            T = sp.Triangle(*[P(*q) for q in d["pts"]])
        elif d["kind"] == "sas":
            T = tri_sas(d["b"], d["c"], d["ang"])
        else:
            T = tri_from_sides(*d["s"])
        same(abs(T.area), sp.sympify(p.answer.value))


# ============================================================ quadrilaterals
@register
class ParallelogramRhombus(Generator):
    id = "parallelogram-rhombus"
    topic_id = "parallelogram-rhombus"
    title_ka = "პარალელოგრამი და რომბი"
    skills = ("parallelogram-area", "rhombus-area", "parallelogram-angles")
    formula_refs = ("parallelogram-area", "rhombus-area")

    def build(self, rng, d):
        if d == 1:
            a, h = rng.randint(3, 20), rng.randint(2, 15)
            off = rng.randint(1, 6)
            ans = sp.Integer(a * h)
            prompt = f"პარალელოგრამის გვერდია {a}, მასზე დაშვებული სიმაღლე — {h}. იპოვე ფართობი."
            steps = [St("პარალელოგრამის ფართობი — გვერდისა და მასზე დაშვებული სიმაღლის ნამრავლი:", rf"S = a h = {a}\cdot {h} = {ans}")]
            data = {"kind": "poly", "pts": [[0, 0], [a, 0], [a + off, h], [off, h]]}
        elif d == 2:
            d1, d2 = 2 * rng.randint(2, 10), 2 * rng.randint(2, 10)
            ans = sp.Integer(d1 * d2 // 2)
            prompt = f"რომბის დიაგონალებია {d1} და {d2}. იპოვე ფართობი."
            steps = [St("რომბის ფართობი — დიაგონალების ნამრავლის ნახევარი:", rf"S = \frac{{d_1 d_2}}{{2}} = \frac{{{d1}\cdot {d2}}}{{2}} = {ans}")]
            data = {"kind": "poly", "pts": [[-d1 // 2, 0], [0, -d2 // 2], [d1 // 2, 0], [0, d2 // 2]]}
        elif d == 3:
            a = rng.randint(30, 150)
            if a == 90:
                raise ValueError("retry")
            ans = sp.Integer(180 - a)
            prompt = f"პარალელოგრამის ერთ-ერთი კუთხე {a}°-ია. იპოვე მისი მეზობელი კუთხე."
            steps = [St("პარალელოგრამის მეზობელი (ერთ გვერდთან მდებარე) კუთხეების ჯამი 180°-ია:", rf"180^\circ - {a}^\circ = {180 - a}^\circ")]
            return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data={"kind": "angle", "a": a}, answer_format="degrees", unit_latex=r"^\circ",
                               hint1="პარალელოგრამის მოპირდაპირე გვერდები პარალელურია — გაიხსენე შიგა ცალმხრივი კუთხეები.",
                               hint2="მეზობელი კუთხეები:", hint2_latex=r"\alpha + \beta = 180^\circ")
        elif d == 4:
            a, b = rng.randint(3, 16), rng.randint(3, 16)
            ang = pick(rng, [30, 150])
            ans = sp.Rational(a * b, 2)
            prompt = f"პარალელოგრამის გვერდებია {a} და {b}, მათ შორის კუთხე {ang}°. იპოვე ფართობი."
            steps = [St("ფართობი ორი გვერდითა და მათ შორის კუთხით:", r"S = ab\sin\alpha"),
                     St("ჩავსვათ:", rf"S = {a}\cdot {b}\cdot \sin {ang}^\circ = {a * b}\cdot \frac{{1}}{{2}} = {ltx(ans)}")]
            t = sp.rad(ang)
            data = {"kind": "poly", "pts": [[0, 0], [a, 0], [a + b * sp.cos(t), b * sp.sin(t)], [b * sp.cos(t), b * sp.sin(t)]]}
        elif d == 5:
            x, y, s = pick(rng, TRIPLES)
            ans = sp.Integer(2 * x * y)
            prompt = f"რომბის გვერდია {s}, ერთ-ერთი დიაგონალი — {2 * x}. იპოვე რომბის ფართობი."
            steps = [St("დიაგონალები შუაზე იყოფა და მართი კუთხით იკვეთება:", rf"\frac{{{2 * x}}}{{2}} = {x}"),
                     St("მეორე დიაგონალის ნახევარი (პითაგორა):", rf"\sqrt{{{s}^2 - {x}^2}} = {y} \Rightarrow d_2 = {2 * y}"),
                     St("ფართობი:", rf"S = \frac{{{2 * x}\cdot {2 * y}}}{{2}} = {ans}")]
            data = {"kind": "poly", "pts": [[-x, 0], [0, -y], [x, 0], [0, y]]}
        else:
            p1, p2 = rng.sample(range(1, 6), 2)
            k = rng.randint(1, 5)
            per = 2 * k * (p1 + p2)
            ans = sp.Integer(k * p1 * k * p2)
            prompt = f"მართკუთხედის პერიმეტრია {per}, გვერდები შეეფარდება როგორც {p1} : {p2}. იპოვე ფართობი."
            steps = [St(f"გვერდები: {p1}x და {p2}x. პერიმეტრი:", rf"2({p1}x + {p2}x) = {per} \Rightarrow x = {k}"),
                     St("გვერდები და ფართობი:", rf"{p1 * k}\cdot {p2 * k} = {ans}")]
            data = {"kind": "poly", "pts": [[0, 0], [k * p1, 0], [k * p1, k * p2], [0, k * p2]], "per": per}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="დახაზე ფიგურა და აღნიშნე მოცემული სიდიდეები.",
                           hint2="ფართობის ფორმულები:", hint2_latex=r"S_{\text{პარალ.}} = ah = ab\sin\alpha,\qquad S_{\text{რომბი}} = \frac{d_1 d_2}{2}")

    def verify(self, p):
        d = p.data
        if d["kind"] == "angle":
            same(sp.Integer(180) - d["a"], sp.sympify(p.answer.value))
            return
        poly = sp.Polygon(*[P(sp.nsimplify(a), sp.nsimplify(b)) for a, b in d["pts"]])
        if "per" in d:
            same(poly.perimeter, d["per"])
        same(abs(poly.area), sp.sympify(p.answer.value))


@register
class Trapezoid(Generator):
    id = "trapezoid"
    topic_id = "trapezoid"
    title_ka = "ტრაპეცია"
    skills = ("trapezoid-area", "midline", "isosceles-trapezoid")
    formula_refs = ("trapezoid-area",)

    def build(self, rng, d):
        b = rng.randint(2, 12)
        if d == 1:
            a, h = b + rng.randint(2, 12), rng.randint(2, 12)
            ans = sp.Rational((a + b) * h, 2)
            prompt = f"ტრაპეციის ფუძეებია {a} და {b}, სიმაღლე — {h}. იპოვე ფართობი."
            steps = [St("ფართობი — ფუძეების ნახევარჯამი გამრავლებული სიმაღლეზე:", rf"S = \frac{{a + b}}{{2}}h = \frac{{{a} + {b}}}{{2}}\cdot {h} = {ltx(ans)}")]
            data = {"kind": "poly", "pts": [[0, 0], [a, 0], [1 + b, h], [1, h]]}
        elif d == 2:
            a = b + 2 * rng.randint(1, 6)
            ans = sp.Integer((a + b) // 2)
            prompt = f"ტრაპეციის ფუძეებია {a} და {b}. იპოვე მისი შუახაზი."
            steps = [St("შუახაზი — ფუძეების ნახევარჯამი:", rf"m = \frac{{{a} + {b}}}{{2}} = {ans}")]
            data = {"kind": "mid", "a": a, "b": b}
        elif d == 3:
            a, h = b + rng.randint(2, 12), rng.randint(2, 12)
            S = sp.Rational((a + b) * h, 2)
            ans = sp.Integer(h)
            prompt = f"ტრაპეციის ფართობია {ltx(S).replace('{,}', ',')}, ფუძეები — {a} და {b}. იპოვე სიმაღლე."
            if not S.is_Integer:
                raise ValueError("retry")
            steps = [St("ფართობის ფორმულიდან გამოვსახოთ h:", rf"h = \frac{{2S}}{{a + b}} = \frac{{2\cdot {S}}}{{{a + b}}} = {h}")]
            data = {"kind": "h", "a": a, "b": b, "S": int(S)}
        elif d == 4:
            x, h, c = pick(rng, TRIPLES)
            a = b + 2 * x
            ans = sp.Integer((a + b) * h // 2)
            prompt = f"ტოლფერდა ტრაპეციის ფუძეებია {a} და {b}, ფერდი — {c}. იპოვე ფართობი."
            steps = [St("მცირე ფუძის ბოლოებიდან დავუშვათ სიმაღლეები; დიდ ფუძეზე თითო მხარეს რჩება:", rf"\frac{{{a} - {b}}}{{2}} = {x}"),
                     St("სიმაღლე (პითაგორა):", rf"h = \sqrt{{{c}^2 - {x}^2}} = {h}"),
                     St("ფართობი:", rf"S = \frac{{{a} + {b}}}{{2}}\cdot {h} = {ans}")]
            data = {"kind": "poly", "pts": [[0, 0], [a, 0], [a - x, h], [x, h]], "side": c}
        elif d == 5:
            x = rng.randint(1, 8)
            a = b + 2 * x
            ans = sp.Integer((a + b) * x // 2)
            prompt = f"ტოლფერდა ტრაპეციის ფუძეებია {a} და {b}, ფუძესთან კუთხე 45°-ია. იპოვე ფართობი."
            steps = [St("სიმაღლე „ჭრის“ ტოლფერდა მართკუთხა სამკუთხედს (45°), ამიტომ h ტოლია ნამეტისა:", rf"h = \frac{{{a} - {b}}}{{2}} = {x}"),
                     St("ფართობი:", rf"S = \frac{{{a} + {b}}}{{2}}\cdot {x} = {ans}")]
            data = {"kind": "poly", "pts": [[0, 0], [a, 0], [a - x, x], [x, x]], "angle": 45}
        else:
            x = rng.randint(1, 6)
            a = b + 2 * x
            h = x * sp.sqrt(3)
            ans = sp.nsimplify((a + b) * h / 2)
            prompt = f"ტოლფერდა ტრაპეციის ფუძეებია {a} და {b}, ფუძესთან კუთხე 60°-ია. იპოვე ფართობი."
            steps = [St("ნამეტი თითო მხარეს:", rf"\frac{{{a} - {b}}}{{2}} = {x}"),
                     St("სიმაღლე: მართკუთხა სამკუთხედში tg 60° = h / ნამეტი:", rf"h = {x}\cdot\sqrt{{3}} = {sp.latex(h)}"),
                     St("ფართობი:", rf"S = \frac{{{a} + {b}}}{{2}}\cdot {sp.latex(h)} = {sp.latex(ans)}")]
            data = {"kind": "poly", "pts": [[0, 0], [a, 0], [a - x, str(h)], [x, str(h)]], "angle": 60}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="ტოლფერდა ტრაპეციაში დაუშვი სიმაღლეები მცირე ფუძის ბოლოებიდან — მიიღებ მართკუთხა სამკუთხედებს.",
                           hint2="ტრაპეციის ფართობი და შუახაზი:", hint2_latex=r"S = \frac{a + b}{2}h,\qquad m = \frac{a + b}{2}")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        if d["kind"] == "mid":
            A, B, C, D = P(0, 0), P(d["a"], 0), P(1 + d["b"], 3), P(1, 3)
            same(sp.Segment(A, D).midpoint.distance(sp.Segment(B, C).midpoint), v)
        elif d["kind"] == "h":
            h = sp.Symbol("h", positive=True)
            same(sp.solve(sp.Polygon(P(0, 0), P(d["a"], 0), P(1 + d["b"], h), P(1, h)).area - d["S"], h)[0], v)
        else:
            pts = [P(sp.sympify(x_), sp.sympify(y_)) for x_, y_ in d["pts"]]
            if "side" in d:
                same(pts[0].distance(pts[3]), d["side"])
            if "angle" in d:
                ang = sp.Line(pts[0], pts[1]).angle_between(sp.Line(pts[0], pts[3]))
                same(ang, sp.rad(d["angle"]))
            same(abs(sp.Polygon(*pts).area), v)


# =================================================================== circles
@register
class CircleMeasures(Generator):
    id = "circle-measures"
    topic_id = "circle"
    title_ka = "წრეწირის სიგრძე და წრის ფართობი"
    skills = ("circumference", "circle-area")
    formula_refs = ("circle-area",)

    def build(self, rng, d):
        r = rng.randint(1, 15)
        pi = sp.pi
        if d == 1:
            ans = 2 * pi * r
            prompt = f"წრეწირის რადიუსია {r}. იპოვე წრეწირის სიგრძე (პასუხი π-ს საშუალებით)."
            steps = [St("წრეწირის სიგრძე:", rf"C = 2\pi R = 2\pi\cdot {r} = {sp.latex(ans)}")]
            data = {"kind": "C", "r": r}
        elif d == 2:
            ans = pi * r * r
            prompt = f"წრის რადიუსია {r}. იპოვე წრის ფართობი (პასუხი π-ს საშუალებით)."
            steps = [St("წრის ფართობი:", rf"S = \pi R^2 = \pi\cdot {r}^2 = {sp.latex(ans)}")]
            data = {"kind": "S", "r": r}
        elif d == 3:
            dd = 2 * r
            ans = pi * r * r
            prompt = f"წრის დიამეტრია {dd}. იპოვე წრის ფართობი (π-ს საშუალებით)."
            steps = [St("რადიუსი დიამეტრის ნახევარია:", rf"R = \frac{{{dd}}}{{2}} = {r}"),
                     St("ფართობი:", rf"S = \pi R^2 = {sp.latex(ans)}")]
            data = {"kind": "S", "r": r}
        elif d == 4:
            ans = pi * r * r
            prompt = f"წრეწირის სიგრძეა {sp.latex(2 * r)}π. იპოვე შესაბამისი წრის ფართობი (π-ს საშუალებით)."
            steps = [St("წრეწირის სიგრძიდან რადიუსი:", rf"2\pi R = {2 * r}\pi \Rightarrow R = {r}"),
                     St("ფართობი:", rf"S = \pi\cdot {r}^2 = {sp.latex(ans)}")]
            data = {"kind": "S", "r": r}
        elif d == 5:
            R = r + rng.randint(1, 6)
            ans = pi * (R * R - r * r)
            prompt = f"ორი კონცენტრული წრეწირის რადიუსებია {R} და {r}. იპოვე მათ შორის მოთავსებული რგოლის ფართობი (π-ს საშუალებით)."
            steps = [St("რგოლის ფართობი — დიდი და პატარა წრის ფართობების სხვაობა:", rf"S = \pi R^2 - \pi r^2 = \pi({R * R} - {r * r}) = {sp.latex(ans)}")]
            data = {"kind": "ring", "R": R, "r": r}
        else:
            a = rng.randint(2, 12)
            ans = pi * a * a / 2
            prompt = f"კვადრატის გვერდია {a}. იპოვე მასზე შემოხაზული წრის ფართობი (π-ს საშუალებით)."
            steps = [St("შემოხაზული წრის დიამეტრი კვადრატის დიაგონალია:", rf"d = {a}\sqrt{{2}} \Rightarrow R = \frac{{{a}\sqrt{{2}}}}{{2}}"),
                     St("ფართობი:", rf"S = \pi R^2 = \pi\cdot\frac{{{2 * a * a}}}{{4}} = {sp.latex(ans)}")]
            data = {"kind": "square", "a": a}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="pi",
                           hint1="ყველაფერი რადიუსზე დგას — ჯერ იპოვე R.",
                           hint2="ფორმულები:", hint2_latex=r"C = 2\pi R,\qquad S = \pi R^2")

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "C":
            v = sp.Circle(P(0, 0), d["r"]).circumference
        elif k == "S":
            v = sp.Circle(P(0, 0), d["r"]).area
        elif k == "ring":
            v = sp.Circle(P(0, 0), d["R"]).area - sp.Circle(P(0, 0), d["r"]).area
        else:
            a = d["a"]
            v = sp.Circle(P(a, a).midpoint(P(0, 0)), P(a, a).midpoint(P(0, 0)).distance(P(0, a))).area
        same(v, sp.sympify(p.answer.value))


@register
class ArcsSectors(Generator):
    id = "arcs-sectors"
    topic_id = "arcs-sectors"
    title_ka = "რკალი, სექტორი, ჩახაზული კუთხე"
    skills = ("arc-length", "sector-area", "inscribed-angle")
    formula_refs = ("arc-length", "sector-area", "inscribed-angle")

    def build(self, rng, d):
        r = rng.randint(2, 18)
        a = pick(rng, [30, 45, 60, 90, 120, 135, 150, 180, 210, 240, 270, 300])
        pi = sp.pi
        if d == 1:
            ans = pi * r * a / 180
            prompt = f"წრეწირის რადიუსია {r}. იპოვე {a}°-იანი რკალის სიგრძე (π-ს საშუალებით)."
            steps = [St("რკალის სიგრძე:", r"l = \frac{\pi R\alpha}{180^\circ}"),
                     St("ჩავსვათ:", rf"l = \frac{{\pi\cdot {r}\cdot {a}}}{{180}} = {sp.latex(ans)}")]
            data = {"kind": "arc", "r": r, "a": a}
            fmt = "pi"
        elif d == 2:
            ans = pi * r * r * a / 360
            prompt = f"წრის რადიუსია {r}. იპოვე {a}°-იანი სექტორის ფართობი (π-ს საშუალებით)."
            steps = [St("სექტორის ფართობი — წრის ფართობის α/360 ნაწილი:", r"S = \frac{\pi R^2\alpha}{360^\circ}"),
                     St("ჩავსვათ:", rf"S = \frac{{\pi\cdot {r * r}\cdot {a}}}{{360}} = {sp.latex(ans)}")]
            data = {"kind": "sector", "r": r, "a": a}
            fmt = "pi"
        elif d == 3:
            x = rng.randint(10, 85)
            ans = sp.Integer(2 * x)
            prompt = f"წრეწირში ჩახაზული კუთხე {x}°-ია. იპოვე იმავე რკალზე დაყრდნობილი ცენტრალური კუთხე."
            steps = [St("ჩახაზული კუთხე უდრის იმავე რკალზე დაყრდნობილი ცენტრალური კუთხის ნახევარს:", rf"\angle_{{\text{{ცენტრ.}}}} = 2\cdot {x}^\circ = {2 * x}^\circ")]
            data = {"kind": "inscribed", "x": x}
            fmt = "degrees"
        elif d == 4:
            l = sp.Rational(r * a, 180)
            ans = sp.Integer(a)
            prompt = f"წრეწირის რადიუსია {r}, რკალის სიგრძე — {sp.latex(l * pi).replace(chr(92) + 'pi', 'π').replace(chr(92) + 'frac', '')}. იპოვე რკალის გრადუსული ზომა."
            if not l.is_Integer:
                raise ValueError("retry")
            prompt = f"წრეწირის რადიუსია {r}, რკალის სიგრძე — {l}π. იპოვე რკალის გრადუსული ზომა."
            steps = [St("რკალის სიგრძის ფორმულიდან გამოვსახოთ α:", rf"\alpha = \frac{{180^\circ\cdot l}}{{\pi R}} = \frac{{180\cdot {l}\pi}}{{\pi\cdot {r}}} = {a}^\circ")]
            data = {"kind": "arc-angle", "r": r, "l": int(l)}
            fmt = "degrees"
        elif d == 5:
            x = rng.randint(20, 160)
            ans = sp.Integer(180 - x)
            prompt = f"ABCD ოთხკუთხედი ჩახაზულია წრეწირში, ∠A = {x}°. იპოვე ∠C."
            steps = [St("წრეწირში ჩახაზული ოთხკუთხედის მოპირდაპირე კუთხეების ჯამი 180°-ია (ისინი ეყრდნობა ორ რკალს, რომლებიც ერთად მთელ წრეწირს — 360°-ს — შეადგენს; ჩახაზული კუთხე თავისი რკალის ნახევარია):",
                        rf"\angle C = 180^\circ - {x}^\circ = {180 - x}^\circ")]
            data = {"kind": "cyclic", "x": x}
            fmt = "degrees"
        else:
            S = sp.Rational(r * r * a, 360)
            if not S.is_Integer:
                raise ValueError("retry")
            ans = sp.Integer(a)
            prompt = f"სექტორის ფართობია {S}π, წრის რადიუსი — {r}. იპოვე სექტორის ცენტრალური კუთხე (გრადუსებში)."
            steps = [St("სექტორის ფართობის ფორმულიდან:", rf"\alpha = \frac{{360^\circ\cdot S}}{{\pi R^2}} = \frac{{360\cdot {S}\pi}}{{\pi\cdot {r * r}}} = {a}^\circ")]
            data = {"kind": "sector-angle", "r": r, "S": int(S)}
            fmt = "degrees"
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format=fmt,
                           unit_latex=r"^\circ" if fmt == "degrees" else "",
                           hint1="რკალი და სექტორი მთელი წრეწირის/წრის α/360 ნაწილია.",
                           hint2="ფორმულები:", hint2_latex=r"l = \frac{\pi R\alpha}{180^\circ},\quad S = \frac{\pi R^2\alpha}{360^\circ},\quad \angle_{\text{ჩახ.}} = \frac{1}{2}\angle_{\text{ცენტრ.}}")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "arc":
            same(d["r"] * sp.rad(d["a"]), v)       # l = R·θ (θ in radians)
        elif k == "sector":
            same(d["r"] ** 2 * sp.rad(d["a"]) / 2, v)
        elif k == "arc-angle":
            same(sp.deg(sp.Integer(d["l"]) * sp.pi / d["r"]), v)
        elif k == "sector-angle":
            same(sp.deg(2 * d["S"] * sp.pi / d["r"] ** 2), v)
        elif k == "inscribed":
            # put the arc's endpoints on the unit circle and measure the inscribed angle from a third point
            c = 2 * sp.rad(d["x"])
            A, B = P(1, 0), P(sp.cos(c), sp.sin(c))
            M = P(sp.cos(c / 2 + sp.pi), sp.sin(c / 2 + sp.pi))
            ax, ay = float(A.x - M.x), float(A.y - M.y)
            bx, by = float(B.x - M.x), float(B.y - M.y)
            ins = math.degrees(math.acos((ax * bx + ay * by) / (math.hypot(ax, ay) * math.hypot(bx, by))))
            check(abs(ins - d["x"]) < 1e-7, "inscribed angle mismatch")
            same(sp.deg(c), v)
        else:
            same(180 - d["x"], v)


@register
class PolygonAngles(Generator):
    id = "polygon-angles"
    topic_id = "quadrilaterals"
    title_ka = "მრავალკუთხედის კუთხეები"
    skills = ("angle-sum", "regular-polygon", "diagonals")
    formula_refs = ("polygon-angle-sum",)

    def build(self, rng, d):
        n = pick(rng, [5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 36])
        if d == 1:
            ans = sp.Integer(180 * (n - 2))
            prompt = f"იპოვე {n}-კუთხედის შიგა კუთხეების ჯამი (გრადუსებში)."
            steps = [St("ამოზნექილი n-კუთხედის შიგა კუთხეების ჯამი:", rf"180^\circ(n - 2) = 180^\circ\cdot {n - 2} = {ans}^\circ")]
            kind = "sum"
        elif d == 2:
            ans = sp.Integer(180 * (n - 2) // n)
            prompt = f"იპოვე წესიერი {n}-კუთხედის შიგა კუთხე (გრადუსებში)."
            steps = [St("ჯამი გავყოთ კუთხეების რაოდენობაზე:", rf"\frac{{180^\circ({n} - 2)}}{{{n}}} = {ans}^\circ")]
            kind = "interior"
        elif d == 3:
            ans = sp.Integer(n)
            prompt = f"წესიერი მრავალკუთხედის გარე კუთხე {360 // n}°-ია. რამდენი გვერდი აქვს მას?"
            steps = [St("ამოზნექილი მრავალკუთხედის გარე კუთხეების ჯამი 360°-ია:", rf"n = \frac{{360^\circ}}{{{360 // n}^\circ}} = {n}")]
            kind = "n-ext"
        elif d == 4:
            ans = sp.Integer(n)
            prompt = f"წესიერი მრავალკუთხედის შიგა კუთხე {180 * (n - 2) // n}°-ია. რამდენი გვერდი აქვს მას?"
            steps = [St("გარე კუთხე — შიგას მოსაზღვრე:", rf"180^\circ - {180 * (n - 2) // n}^\circ = {360 // n}^\circ"),
                     St("გვერდების რაოდენობა:", rf"n = \frac{{360^\circ}}{{{360 // n}^\circ}} = {n}")]
            kind = "n-int"
        elif d == 5:
            ans = sp.Integer(n * (n - 3) // 2)
            prompt = f"რამდენი დიაგონალი აქვს {n}-კუთხედს?"
            steps = [St("თითო წვეროდან გამოდის n − 3 დიაგონალი (საკუთარ თავთან და ორ მეზობელთან არა); თითო დიაგონალი ორჯერ ითვლება:",
                        rf"\frac{{n(n - 3)}}{{2}} = \frac{{{n}\cdot {n - 3}}}{{2}} = {ans}")]
            kind = "diag"
        else:
            ans = sp.Integer(n)
            prompt = f"ამოზნექილი მრავალკუთხედის შიგა კუთხეების ჯამი {180 * (n - 2)}°-ია. რამდენი გვერდი აქვს მას?"
            steps = [St("ჯამის ფორმულიდან:", rf"180(n - 2) = {180 * (n - 2)} \Rightarrow n - 2 = {n - 2} \Rightarrow n = {n}")]
            kind = "n-sum"
        if 360 % n and d in (2, 3, 4):
            raise ValueError("retry")
        fmt = "degrees" if d in (1, 2) else "integer"
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data={"kind": kind, "n": n}, answer_format=fmt,
                           unit_latex=r"^\circ" if fmt == "degrees" else "",
                           hint1="n-კუთხედი დიაგონალებით ერთი წვეროდან n − 2 სამკუთხედად იყოფა.",
                           hint2="ფორმულები:", hint2_latex=r"\Sigma = 180^\circ(n - 2),\qquad \Sigma_{\text{გარე}} = 360^\circ")

    def verify(self, p):
        n, kind = p.data["n"], p.data["kind"]
        poly = sp.RegularPolygon(P(0, 0), 1, n)
        interior = sp.deg(poly.interior_angle)
        v = {"sum": interior * n, "interior": interior, "diag": sp.binomial(n, 2) - n}.get(kind, n)
        same(v, sp.sympify(p.answer.value))


@register
class SimilarTriangles(Generator):
    id = "similar-triangles"
    topic_id = "similar-triangles"
    title_ka = "მსგავსი სამკუთხედები"
    skills = ("similarity-ratio", "area-ratio", "midline", "parallel-cut")
    formula_refs = ("similar-triangles", "triangle-midline")

    def build(self, rng, d):
        if d == 1:
            a = rng.randint(2, 15)
            k = rng.randint(2, 5)
            ans = sp.Integer(a * k)
            prompt = f"ABC ~ A₁B₁C₁, მსგავსების კოეფიციენტი k = {k} (A₁B₁C₁ უფრო დიდია). AB = {a}. იპოვე A₁B₁."
            steps = [St("მსგავს სამკუთხედებში შესაბამისი გვერდების შეფარდება k-ს უდრის:", rf"A_1B_1 = k\cdot AB = {k}\cdot {a} = {ans}")]
            data = {"kind": "scale", "a": a, "k": k}
        elif d == 2:
            a, b = rng.randint(2, 12), rng.randint(2, 12)
            k = sp.Rational(rng.randint(2, 9), rng.randint(1, 4))
            ans = b * k
            if not ans.is_Integer or k == 1:
                raise ValueError("retry")
            a1 = a * k
            if not a1.is_Integer:
                raise ValueError("retry")
            prompt = f"ABC ~ A₁B₁C₁. AB = {a}, BC = {b}, A₁B₁ = {a1}. იპოვე B₁C₁."
            steps = [St("მსგავსების კოეფიციენტი:", rf"k = \frac{{A_1B_1}}{{AB}} = \frac{{{a1}}}{{{a}}} = {ltx(k)}"),
                     St("შესაბამისი გვერდი:", rf"B_1C_1 = k\cdot BC = {ltx(k)}\cdot {b} = {ans}")]
            data = {"kind": "prop", "a": a, "b": b, "a1": int(a1)}
        elif d == 3:
            p1 = rng.randint(10, 40)
            a, a1 = rng.sample(range(2, 12), 2)
            ans = sp.Rational(p1 * a1, a)
            if not ans.is_Integer:
                raise ValueError("retry")
            prompt = f"ორი მსგავსი სამკუთხედის შესაბამისი გვერდებია {a} და {a1}. პირველის პერიმეტრია {p1}. იპოვე მეორის პერიმეტრი."
            steps = [St("პერიმეტრების შეფარდება მსგავსების კოეფიციენტის ტოლია:", rf"k = \frac{{{a1}}}{{{a}}}"),
                     St("მეორე პერიმეტრი:", rf"P_2 = {p1}\cdot\frac{{{a1}}}{{{a}}} = {ans}")]
            data = {"kind": "perimeter", "a": a, "a1": a1, "p1": p1}
        elif d == 4:
            a, a1 = rng.sample(range(1, 8), 2)
            S1 = rng.randint(1, 10) * a * a
            ans = sp.Rational(S1 * a1 * a1, a * a)
            prompt = f"ორი მსგავსი სამკუთხედის შესაბამისი გვერდებია {a} და {a1}. პირველის ფართობია {S1}. იპოვე მეორის ფართობი."
            steps = [St("ფართობების შეფარდება მსგავსების კოეფიციენტის კვადრატის ტოლია:", rf"\frac{{S_2}}{{S_1}} = k^2 = \left(\frac{{{a1}}}{{{a}}}\right)^2 = \frac{{{a1 * a1}}}{{{a * a}}}"),
                     St("მეორე ფართობი:", rf"S_2 = {S1}\cdot \frac{{{a1 * a1}}}{{{a * a}}} = {ltx(ans)}")]
            data = {"kind": "area", "a": a, "a1": a1, "S1": S1}
        elif d == 5:
            c = 2 * rng.randint(2, 15)
            ans = sp.Integer(c // 2)
            prompt = f"ABC სამკუთხედში M და N შესაბამისად AB და BC გვერდების შუაწერტილებია. AC = {c}. იპოვე MN."
            steps = [St("MN შუახაზია — ის AC-ს პარალელურია და მისი ნახევარია:", rf"MN = \frac{{AC}}{{2}} = \frac{{{c}}}{{2}} = {ans}")]
            data = {"kind": "midline", "c": c}
        else:
            m, n = rng.randint(1, 5), rng.randint(1, 5)
            bc = (m + n) * rng.randint(1, 4)
            ans = sp.Rational(bc * m, m + n)
            prompt = (f"ABC სამკუთხედის AB გვერდზე აღებულია D წერტილი ისე, რომ AD : DB = {m} : {n}. D-ზე გავლებული BC-ს პარალელური წრფე AC-ს კვეთს E წერტილში. "
                      f"BC = {bc}. იპოვე DE.")
            steps = [St("DE ∥ BC, ამიტომ ADE ~ ABC (საერთო კუთხე A და შესაბამისი კუთხეები):", rf"\frac{{DE}}{{BC}} = \frac{{AD}}{{AB}} = \frac{{{m}}}{{{m} + {n}}}"),
                     St("ამოვხსნათ:", rf"DE = {bc}\cdot\frac{{{m}}}{{{m + n}}} = {ltx(ans)}")]
            data = {"kind": "cut", "m": m, "n": n, "bc": bc}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="მსგავს სამკუთხედებში ყველა წრფივი ზომა k-ჯერ იცვლება, ფართობი — k²-ჯერ.",
                           hint2="მსგავსების შეფარდებები:", hint2_latex=r"\frac{a_1}{a} = \frac{P_1}{P} = k,\qquad \frac{S_1}{S} = k^2")

    def verify(self, p):
        d = p.data
        k = d["kind"]
        v = sp.sympify(p.answer.value)
        base = sp.Triangle(P(0, 0), P(7, 0), P(2, 5))   # a fixed shape, scaled as needed
        if k == "scale":
            close(base.scale(d["k"], d["k"]).sides[0].length / base.sides[0].length * d["a"], v)
        elif k == "prop":
            same(sp.Rational(d["a1"], d["a"]) * d["b"], v)
        elif k == "perimeter":
            t2 = base.scale(sp.Rational(d["a1"], d["a"]), sp.Rational(d["a1"], d["a"]))
            close(t2.perimeter / base.perimeter * d["p1"], v)
        elif k == "area":
            t2 = base.scale(sp.Rational(d["a1"], d["a"]), sp.Rational(d["a1"], d["a"]))
            same(abs(t2.area) / abs(base.area) * d["S1"], v)
        elif k == "midline":
            A, B, C = P(0, 0), P(3, 4), P(d["c"], 0)
            same(A.midpoint(B).distance(B.midpoint(C)), v)
        else:
            A, B, C = P(0, 0), P(1, 3), P(1 + d["bc"], 3)    # BC horizontal, length bc
            t = sp.Rational(d["m"], d["m"] + d["n"])
            D = A + (B - A) * t
            E = sp.Line(D, D + P(1, 0)).intersection(sp.Line(A, C))[0]
            same(D.distance(E), v)


@register
class ParallelLines(Generator):
    id = "parallel-lines"
    topic_id = "parallel-lines"
    title_ka = "პარალელური წრფეები და მკვეთი"
    skills = ("corresponding", "alternate", "co-interior", "vertical-adjacent")
    formula_refs = ("parallel-lines-angles",)

    def build(self, rng, d):
        a = rng.randint(25, 155)
        if a == 90:
            raise ValueError("retry")
        if d == 1:
            ans, kind = a, "corr"
            prompt = f"ორ პარალელურ წრფეს კვეთს მესამე. ერთ-ერთი შესაბამისი კუთხე {a}°-ია. იპოვე მეორე შესაბამისი კუთხე."
            steps = [St("პარალელური წრფეების მკვეთით შექმნილი შესაბამისი კუთხეები ტოლია:", rf"{a}^\circ")]
        elif d == 2:
            ans, kind = a, "alt"
            prompt = f"a ∥ b, c მკვეთია. ერთ-ერთი შიგა ჯვარედინა კუთხე {a}°-ია. იპოვე მეორე შიგა ჯვარედინა კუთხე."
            steps = [St("შიგა ჯვარედინა კუთხეები პარალელურ წრფეებთან ტოლია:", rf"{a}^\circ")]
        elif d == 3:
            ans, kind = 180 - a, "co"
            prompt = f"a ∥ b, c მკვეთია. ერთ-ერთი შიგა ცალმხრივი კუთხე {a}°-ია. იპოვე მეორე შიგა ცალმხრივი კუთხე."
            steps = [St("შიგა ცალმხრივი კუთხეების ჯამი 180°-ია:", rf"180^\circ - {a}^\circ = {180 - a}^\circ")]
        elif d == 4:
            while True:
                m, n = rng.sample(range(1, 12), 2)
                if 180 % (m + n) == 0:
                    break
            k = 180 // (m + n)
            ans, kind, a = max(m, n) * k, "ratio", (m, n)
            prompt = f"პარალელური წრფეების მკვეთით მიღებული ორი შიგა ცალმხრივი კუთხე შეეფარდება როგორც {m} : {n}. იპოვე უდიდესი მათგანი."
            steps = [St(f"კუთხეები {m}x და {n}x, მათი ჯამი 180°:", rf"{m + n}x = 180^\circ \Rightarrow x = {k}^\circ"),
                     St("უდიდესი:", rf"{max(m, n)}\cdot {k}^\circ = {ans}^\circ")]
        elif d == 5:
            diff = 2 * rng.randint(5, 70)
            ans, kind, a = (180 + diff) // 2, "diff", diff
            prompt = f"a ∥ b. ორი შიგა ცალმხრივი კუთხის სხვაობა {diff}°-ია. იპოვე უდიდესი მათგანი."
            steps = [St(f"აღვნიშნოთ კუთხეები x და y: x + y = 180°, x − y = {diff}°. შევკრიბოთ ტოლობები:", rf"2x = {180 + diff}^\circ \Rightarrow x = {ans}^\circ")]
        else:
            ans, kind = 180 - a, "vert-adj"
            prompt = (f"a ∥ b, c მკვეთი a-ს კვეთს A წერტილში, b-ს — B წერტილში. A-სთან ერთ-ერთი შიგა კუთხე (a და b წრფეებს შორის) {a}°-ია. "
                      f"იპოვე B-სთან მისი შიგა ჯვარედინა კუთხის მოსაზღვრე კუთხე.")
            steps = [St("შიგა ჯვარედინა კუთხე ტოლია:", rf"{a}^\circ"),
                     St("მოსაზღვრე კუთხეების ჯამი 180°-ია:", rf"180^\circ - {a}^\circ = {180 - a}^\circ")]
        return self.finish(prompt_ka=prompt, ans=sp.Integer(ans), steps=steps, data={"kind": kind, "a": a},
                           answer_format="degrees", unit_latex=r"^\circ",
                           hint1="დახაზე ორი პარალელური წრფე და მკვეთი; აღნიშნე 8 კუთხე.",
                           hint2="შესაბამისი და შიგა ჯვარედინა კუთხეები ტოლია; შიგა ცალმხრივების ჯამი 180°.",
                           hint2_latex=r"\alpha + \beta = 180^\circ")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        # Build: line a: y = 0, line b: y = 1, transversal through (0,0) making angle t with a.
        if d["kind"] in ("corr", "alt", "co", "vert-adj"):
            # Numeric model: a is y = 0, b is y = 1, the transversal leaves A(0,0) at angle t to a.
            t = math.radians(d["a"])
            A = (0.0, 0.0)
            B = (math.cos(t) / math.sin(t), 1.0)          # where the transversal meets b
            BA = (A[0] - B[0], A[1] - B[1])
            # angle at B between ray towards A and ray along b pointing back (−x): alternate to t
            cosv = (BA[0] * -1.0) / math.hypot(*BA)
            ang_alt = math.degrees(math.acos(cosv))
            res = {"corr": ang_alt, "alt": ang_alt, "co": 180 - ang_alt, "vert-adj": 180 - ang_alt}[d["kind"]]
            close(res, v, tol=1e-7)
        elif d["kind"] == "ratio":
            m, n = d["a"]
            x = sp.Symbol("x")
            k = sp.solve(m * x + n * x - 180, x)[0]
            same(max(m, n) * k, v)
        else:
            x, y = sp.symbols("x y")
            sol = sp.solve([x + y - 180, x - y - d["a"]], [x, y])
            same(sol[x], v)


@register
class InscribedCircumscribed(Generator):
    id = "inscribed-circumscribed"
    topic_id = "inscribed-circumscribed"
    title_ka = "ჩახაზული და შემოხაზული წრეწირები"
    skills = ("circumradius", "inradius", "right-triangle-median")
    formula_refs = ("inscribed-circle-radius", "circumscribed-circle-radius", "right-triangle-median")

    HERON = [(13, 14, 15), (5, 5, 6), (5, 5, 8), (10, 10, 12), (9, 10, 17), (10, 17, 21), (13, 20, 21), (7, 15, 20)]

    def build(self, rng, d):
        k = rng.randint(1, 3)
        a, b, c = (k * t for t in pick(rng, TRIPLES))
        if d == 1:
            ans = sp.Rational(c, 2)
            prompt = f"მართკუთხა სამკუთხედის ჰიპოტენუზაა {c}. იპოვე შემოხაზული წრეწირის რადიუსი."
            steps = [St("მართი კუთხე ჩახაზულია და ეყრდნობა დიამეტრს — ჰიპოტენუზა დიამეტრია:", rf"R = \frac{{c}}{{2}} = \frac{{{c}}}{{2}} = {ltx(ans)}")]
            data = {"kind": "R", "s": [a, b, c]}
        elif d == 2:
            ans = sp.Rational(c, 2)
            prompt = f"მართკუთხა სამკუთხედის კათეტებია {a} და {b}. იპოვე ჰიპოტენუზაზე გავლებული მედიანა."
            steps = [St("ჰიპოტენუზა (პითაგორა):", rf"c = \sqrt{{{a}^2 + {b}^2}} = {c}"),
                     St("ჰიპოტენუზის მედიანა მისი ნახევარია (ის შემოხაზული წრეწირის რადიუსია):", rf"m_c = \frac{{{c}}}{{2}} = {ltx(ans)}")]
            data = {"kind": "median", "s": [a, b, c]}
        elif d == 3:
            ans = sp.Rational(a + b - c, 2)
            prompt = f"მართკუთხა სამკუთხედის კათეტებია {a} და {b}, ჰიპოტენუზა — {c}. იპოვე ჩახაზული წრეწირის რადიუსი."
            steps = [St("მართკუთხა სამკუთხედში (მხების მონაკვეთების ტოლობიდან):", rf"r = \frac{{a + b - c}}{{2}} = \frac{{{a} + {b} - {c}}}{{2}} = {ltx(ans)}"),
                     St("შემოწმება ფორმულით r = S/p:", rf"\frac{{{a * b // 2 if (a * b) % 2 == 0 else ltx(sp.Rational(a * b, 2))}}}{{{ltx(sp.Rational(a + b + c, 2))}}} = {ltx(ans)}")]
            data = {"kind": "r", "s": [a, b, c]}
        elif d == 4:
            s = rng.randint(1, 8) * 3
            ans = s * sp.sqrt(3) / 3
            want_R = rng.random() < 0.5
            if not want_R:
                ans = ans / 2
            prompt = f"ტოლგვერდა სამკუთხედის გვერდია {s}. იპოვე {'შემოხაზული' if want_R else 'ჩახაზული'} წრეწირის რადიუსი."
            steps = [St("ტოლგვერდა სამკუთხედში ცენტრები ემთხვევა და მედიანას 2 : 1 ფარდობით ყოფს; სიმაღლე:", rf"h = \frac{{a\sqrt{{3}}}}{{2}} = \frac{{{s}\sqrt{{3}}}}{{2}}"),
                     St("შემოხაზული წრეწირის რადიუსი R = ⅔h, ჩახაზულის — r = ⅓h:", rf"{'R = ' + chr(92) + 'frac{a}{' + chr(92) + 'sqrt{3}}' if want_R else 'r = ' + chr(92) + 'frac{a}{2' + chr(92) + 'sqrt{3}}'} = {sp.latex(ans)}")]
            data = {"kind": "R" if want_R else "r", "s": [s, s, s]}
        else:
            a, b, c = pick(rng, self.HERON)
            pp = sp.Rational(a + b + c, 2)
            S = sp.sqrt(pp * (pp - a) * (pp - b) * (pp - c))
            want_R = d == 6
            ans = sp.nsimplify(a * b * c / (4 * S)) if want_R else sp.nsimplify(S / pp)
            prompt = f"სამკუთხედის გვერდებია {a}, {b} და {c}. იპოვე {'შემოხაზული' if want_R else 'ჩახაზული'} წრეწირის რადიუსი."
            steps = [St("ჰერონის ფორმულით ფართობი:", rf"p = {ltx(pp)},\quad S = \sqrt{{{ltx(pp)}\cdot {ltx(pp - a)}\cdot {ltx(pp - b)}\cdot {ltx(pp - c)}}} = {sp.latex(S)}")]
            if want_R:
                steps.append(St("შემოხაზული წრეწირის რადიუსი:", rf"R = \frac{{abc}}{{4S}} = \frac{{{a}\cdot {b}\cdot {c}}}{{4\cdot {sp.latex(S)}}} = {sp.latex(ans)}"))
            else:
                steps.append(St("ჩახაზული წრეწირის რადიუსი:", rf"r = \frac{{S}}{{p}} = \frac{{{sp.latex(S)}}}{{{ltx(pp)}}} = {sp.latex(ans)}"))
            data = {"kind": "R" if want_R else "r", "s": [a, b, c]}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="შემოხაზული წრეწირის ცენტრი — შუამართობების გადაკვეთა, ჩახაზულის — ბისექტრისების.",
                           hint2="ფორმულები:", hint2_latex=r"r = \frac{S}{p},\qquad R = \frac{abc}{4S},\qquad R_{\text{მართკ.}} = \frac{c}{2}")

    def verify(self, p):
        d = p.data
        a, b, c = d["s"]
        T = tri_from_sides(a, b, c)
        v = sp.sympify(p.answer.value)
        if d["kind"] == "R":
            same(T.circumradius, v)
        elif d["kind"] == "r":
            same(T.inradius, v)
        else:
            # median from the right-angle vertex to the hypotenuse midpoint
            A, B, C = T.vertices              # A(0,0), B(c,0): hypotenuse is AB (side c)
            same(C.distance(A.midpoint(B)), v)
