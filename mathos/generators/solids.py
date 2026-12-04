"""Generators: solid geometry. Volumes are verified by integrating cross-section
areas (Cavalieri), surfaces by unrolling or by differentiating the volume —
deliberately different from the school formula used in the solution."""

from __future__ import annotations

import sympy as sp

from mathos.generators.base import Generator, St, ltx, pick, same
from mathos.generators.registry import register

z = sp.Symbol("z", real=True)
pi = sp.pi
TRIPLES = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25), (12, 16, 20)]


def L(v) -> str:
    return sp.latex(sp.nsimplify(v))


@register
class BoxPrism(Generator):
    id = "box-prism"
    topic_id = "prisms"
    title_ka = "მართკუთხა პარალელეპიპედი და პრიზმა"
    skills = ("box-volume", "box-surface", "box-diagonal", "prism-volume")
    formula_refs = ("rectangular-box", "prism-volume")

    def build(self, rng, d):
        a, b, c = rng.randint(2, 12), rng.randint(2, 12), rng.randint(2, 12)
        if d == 1:
            ans = sp.Integer(a * b * c)
            prompt = f"მართკუთხა პარალელეპიპედის ზომებია {a}, {b} და {c} სმ. იპოვე მოცულობა (სმ³)."
            steps = [St("მოცულობა — სამი ზომის ნამრავლი:", rf"V = abc = {a}\cdot {b}\cdot {c} = {ans}")]
            data = {"kind": "boxV", "s": [a, b, c]}
        elif d == 2:
            ans = sp.Integer(2 * (a * b + b * c + a * c))
            prompt = f"მართკუთხა პარალელეპიპედის ზომებია {a}, {b} და {c}. იპოვე სრული ზედაპირის ფართობი."
            steps = [St("6 წახნაგი, წყვილ-წყვილად ტოლი მართკუთხედები:", r"S = 2(ab + bc + ac)"),
                     St("ჩავსვათ:", rf"S = 2({a * b} + {b * c} + {a * c}) = {ans}")]
            data = {"kind": "boxS", "s": [a, b, c]}
        elif d == 3:
            a, b, c, dd = pick(rng, [(1, 2, 2, 3), (2, 3, 6, 7), (1, 4, 8, 9), (4, 4, 7, 9), (2, 6, 9, 11), (6, 6, 7, 11), (3, 4, 12, 13), (2, 10, 11, 15), (1, 12, 12, 17)])
            ans = sp.Integer(dd)
            prompt = f"მართკუთხა პარალელეპიპედის ზომებია {a}, {b} და {c}. იპოვე მისი დიაგონალი."
            steps = [St("ფუძის დიაგონალი (პითაგორა):", rf"d_1^2 = {a}^2 + {b}^2 = {a * a + b * b}"),
                     St("სივრცული დიაგონალი — მართკუთხა სამკუთხედის ჰიპოტენუზა d₁-ით და სიმაღლით:", rf"d^2 = d_1^2 + c^2 = {a * a + b * b} + {c * c} = {dd * dd}"),
                     St("ფესვი:", rf"d = {dd}")]
            data = {"kind": "diag", "s": [a, b, c]}
        elif d == 4:
            e = rng.randint(2, 10)
            ans = sp.Integer(6 * e * e)
            prompt = f"კუბის მოცულობაა {e ** 3}. იპოვე მისი სრული ზედაპირის ფართობი."
            steps = [St("კუბის წიბო:", rf"a = \sqrt[3]{{{e ** 3}}} = {e}"),
                     St("6 ტოლი კვადრატი:", rf"S = 6a^2 = 6\cdot {e * e} = {ans}")]
            data = {"kind": "cube", "V": e ** 3}
        elif d == 5:
            x, y, _ = pick(rng, TRIPLES)
            h = rng.randint(2, 15)
            ans = sp.Integer(x * y * h // 2) if (x * y * h) % 2 == 0 else sp.Rational(x * y * h, 2)
            prompt = f"სწორი პრიზმის ფუძე მართკუთხა სამკუთხედია კათეტებით {x} და {y}; პრიზმის სიმაღლეა {h}. იპოვე მოცულობა."
            steps = [St("ფუძის ფართობი:", rf"S_{{\text{{ფ}}}} = \frac{{{x}\cdot {y}}}{{2}} = {L(sp.Rational(x * y, 2))}"),
                     St("პრიზმის მოცულობა:", rf"V = S_{{\text{{ფ}}}}\cdot h = {L(sp.Rational(x * y, 2))}\cdot {h} = {L(ans)}")]
            data = {"kind": "prism", "base": [x, y], "h": h}
        else:
            k = rng.randint(1, 4)
            p1, p2, p3 = sorted(rng.sample(range(1, 6), 3))
            a, b, c = p1 * k, p2 * k, p3 * k
            ans = sp.Integer(a * b * c)
            S = 2 * (a * b + b * c + a * c)
            prompt = f"მართკუთხა პარალელეპიპედის ზომები შეეფარდება როგორც {p1} : {p2} : {p3}, სრული ზედაპირი კი {S}-ია. იპოვე მოცულობა."
            q = p1 * p2 + p2 * p3 + p1 * p3
            steps = [St(f"ზომები: {p1}x, {p2}x, {p3}x. ზედაპირი:", rf"2({p1 * p2} + {p2 * p3} + {p1 * p3})x^2 = {S} \Rightarrow {2 * q}x^2 = {S}"),
                     St("ვიპოვოთ x:", rf"x^2 = {k * k} \Rightarrow x = {k}"),
                     St("მოცულობა:", rf"V = {a}\cdot {b}\cdot {c} = {ans}")]
            data = {"kind": "ratio", "p": [p1, p2, p3], "S": S}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="წარმოიდგინე სხეული: რა არის ფუძე, რა არის სიმაღლე?",
                           hint2="ფორმულები:", hint2_latex=r"V = abc = S_{\text{ფ}}h,\quad S = 2(ab + bc + ac),\quad d^2 = a^2 + b^2 + c^2")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "boxV":
            a, b, c = d["s"]
            same(sp.integrate(a * b, (z, 0, c)), v)
        elif k == "boxS":
            a, b, c = d["s"]
            # count unit faces on the boundary of an a×b×c grid
            same(sum(2 * m * n for m, n in ((a, b), (b, c), (a, c))), v)
        elif k == "diag":
            same(sp.Point3D(0, 0, 0).distance(sp.Point3D(*d["s"])), v)
        elif k == "cube":
            e = sp.real_root(d["V"], 3)
            same(6 * e**2, v)
        elif k == "prism":
            x, y = d["base"]
            same(sp.integrate(abs(sp.Triangle(sp.Point(0, 0), sp.Point(x, 0), sp.Point(0, y)).area), (z, 0, d["h"])), v)
        else:
            t = sp.Symbol("t", positive=True)
            p1, p2, p3 = d["p"]
            k_ = sp.solve(2 * (p1 * p2 + p2 * p3 + p1 * p3) * t**2 - d["S"], t)[0]
            same(p1 * p2 * p3 * k_**3, v)


@register
class Pyramid(Generator):
    id = "pyramid"
    topic_id = "pyramids"
    title_ka = "პირამიდა"
    skills = ("pyramid-volume", "apothem", "lateral-surface")
    formula_refs = ("pyramid-volume",)

    def build(self, rng, d):
        if d == 1:
            a, h = rng.randint(2, 12), 3 * rng.randint(1, 6)
            ans = sp.Integer(a * a * h // 3)
            prompt = f"წესიერი ოთხკუთხა პირამიდის ფუძის გვერდია {a}, სიმაღლე — {h}. იპოვე მოცულობა."
            steps = [St("ფუძე კვადრატია:", rf"S_{{\text{{ფ}}}} = {a}^2 = {a * a}"),
                     St("პირამიდის მოცულობა — ფუძის ფართობისა და სიმაღლის ნამრავლის მესამედი:", rf"V = \frac{{1}}{{3}}\cdot {a * a}\cdot {h} = {ans}")]
            data = {"kind": "V", "a": a, "h": h}
        elif d == 2:
            S, h = rng.randint(2, 30), rng.randint(2, 15)
            ans = sp.Rational(S * h, 3)
            prompt = f"პირამიდის ფუძის ფართობია {S}, სიმაღლე — {h}. იპოვე მოცულობა."
            steps = [St("ფორმულა:", rf"V = \frac{{1}}{{3}}S_{{\text{{ფ}}}}h = \frac{{{S}\cdot {h}}}{{3}} = {ltx(ans)}")]
            data = {"kind": "VS", "S": S, "h": h}
        elif d in (3, 4):
            x, h, ap = pick(rng, TRIPLES)
            a = 2 * x
            if d == 3:
                ans = sp.Integer(ap)
                prompt = f"წესიერი ოთხკუთხა პირამიდის ფუძის გვერდია {a}, სიმაღლე — {h}. იპოვე აპოთემა (გვერდითი წახნაგის სიმაღლე)."
                steps = [St("სიმაღლის ფუძე კვადრატის ცენტრია; ცენტრიდან გვერდამდე მანძილი გვერდის ნახევარია:", rf"\frac{{{a}}}{{2}} = {x}"),
                         St("აპოთემა — მართკუთხა სამკუთხედის ჰიპოტენუზა:", rf"m = \sqrt{{{h}^2 + {x}^2}} = {ap}")]
                data = {"kind": "apothem", "a": a, "h": h}
            else:
                ans = sp.Integer(2 * a * ap)
                prompt = f"წესიერი ოთხკუთხა პირამიდის ფუძის გვერდია {a}, სიმაღლე — {h}. იპოვე გვერდითი ზედაპირის ფართობი."
                steps = [St("ჯერ აპოთემა:", rf"m = \sqrt{{{h}^2 + \left(\frac{{{a}}}{{2}}\right)^2}} = {ap}"),
                         St("4 ტოლი სამკუთხედი:", rf"S_{{\text{{გვ}}}} = 4\cdot\frac{{1}}{{2}}\cdot {a}\cdot {ap} = {ans}")]
                data = {"kind": "lateral", "a": a, "h": h}
        elif d == 5:
            # lateral edge l and height h with half-diagonal r (triple): base side = r√2
            r, h, l = pick(rng, TRIPLES)
            ans = sp.Rational(2 * r * r * h, 3)
            prompt = f"წესიერი ოთხკუთხა პირამიდის გვერდითი წიბოა {l}, სიმაღლე — {h}. იპოვე მოცულობა."
            steps = [St("სიმაღლის ფუძიდან (ცენტრიდან) წვერომდე მანძილი — ფუძის დიაგონალის ნახევარი:", rf"r = \sqrt{{{l}^2 - {h}^2}} = {r}"),
                     St("კვადრატის ფართობი დიაგონალით (d = 2r):", rf"S_{{\text{{ფ}}}} = \frac{{d^2}}{{2}} = \frac{{{(2 * r) ** 2}}}{{2}} = {2 * r * r}"),
                     St("მოცულობა:", rf"V = \frac{{1}}{{3}}\cdot {2 * r * r}\cdot {h} = {ltx(ans)}")]
            data = {"kind": "edge", "l": l, "h": h}
        else:
            a = rng.randint(1, 6) * 2
            ans = sp.Rational(a ** 3, 3)
            prompt = (f"კუბის წიბოა {a}. კუბის ზედა წახნაგის ცენტრი შევაერთეთ ქვედა წახნაგის წვეროებთან. "
                      "იპოვე მიღებული პირამიდის მოცულობა.")
            steps = [St("პირამიდის ფუძე კუბის ქვედა წახნაგია, სიმაღლე — კუბის წიბო:", rf"S_{{\text{{ფ}}}} = {a * a},\quad h = {a}"),
                     St("მოცულობა (კუბის მოცულობის მესამედი):", rf"V = \frac{{1}}{{3}}\cdot {a * a}\cdot {a} = {ltx(ans)}")]
            data = {"kind": "V", "a": a, "h": a}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="წესიერ პირამიდაში სიმაღლე ფუძის ცენტრში ეშვება — ეძებე მართკუთხა სამკუთხედები.",
                           hint2="ფორმულები:", hint2_latex=r"V = \frac{1}{3}S_{\text{ფ}}h,\qquad S_{\text{გვ}} = \frac{1}{2}P_{\text{ფ}}\,m")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "V":
            a, h = d["a"], d["h"]
            same(sp.integrate((a * (h - z) / h) ** 2, (z, 0, h)), v)      # square cross-sections shrink linearly
        elif k == "VS":
            S, h = d["S"], d["h"]
            same(sp.integrate(S * ((h - z) / h) ** 2, (z, 0, h)), v)
        else:
            if k == "edge":
                r = sp.sqrt(d["l"] ** 2 - d["h"] ** 2)
                a = r * sp.sqrt(2)
            else:
                a = d["a"]
            h = d["h"]
            A, B, C, D = (sp.Point3D(sx * a / 2, sy * a / 2, 0) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)))
            S_ = sp.Point3D(0, 0, h)
            if k == "edge":
                same(S_.distance(A), d["l"])
                same(sp.integrate((a * (h - z) / h) ** 2, (z, 0, h)), v)
                return
            apothem = S_.distance(A.midpoint(B))
            if k == "apothem":
                same(apothem, v)
            else:
                # area of triangle SAB by the cross product, ×4
                u, w = sp.Matrix(B - A), sp.Matrix(S_ - A)
                same(4 * u.cross(w).norm() / 2, v)


@register
class Cylinder(Generator):
    id = "cylinder"
    topic_id = "cylinders"
    title_ka = "ცილინდრი"
    skills = ("cylinder-volume", "cylinder-surface")
    formula_refs = ("cylinder",)

    def build(self, rng, d):
        r, h = rng.randint(1, 10), rng.randint(1, 15)
        if d == 1:
            ans = pi * r * r * h
            prompt = f"ცილინდრის ფუძის რადიუსია {r}, სიმაღლე — {h}. იპოვე მოცულობა (π-ს საშუალებით)."
            steps = [St("მოცულობა — ფუძის ფართობი × სიმაღლე:", rf"V = \pi R^2 H = \pi\cdot {r * r}\cdot {h} = {L(ans)}")]
            data = {"kind": "V", "r": r, "h": h}
        elif d == 2:
            ans = 2 * pi * r * h
            prompt = f"ცილინდრის ფუძის რადიუსია {r}, სიმაღლე — {h}. იპოვე გვერდითი ზედაპირის ფართობი (π-ს საშუალებით)."
            steps = [St("გაშლისას გვერდითი ზედაპირი მართკუთხედია: გვერდებია 2πR და H:", rf"S_{{\text{{გვ}}}} = 2\pi R H = 2\pi\cdot {r}\cdot {h} = {L(ans)}")]
            data = {"kind": "lat", "r": r, "h": h}
        elif d == 3:
            ans = 2 * pi * r * (r + h)
            prompt = f"ცილინდრის ფუძის რადიუსია {r}, სიმაღლე — {h}. იპოვე სრული ზედაპირის ფართობი (π-ს საშუალებით)."
            steps = [St("სრული = გვერდითი + ორი ფუძე:", rf"S = 2\pi RH + 2\pi R^2 = 2\pi\cdot {r}\cdot {h} + 2\pi\cdot {r * r} = {L(ans)}")]
            data = {"kind": "full", "r": r, "h": h}
        elif d == 4:
            ans = sp.Integer(h)
            prompt = f"ცილინდრის მოცულობაა {r * r * h}π, ფუძის რადიუსი — {r}. იპოვე სიმაღლე."
            steps = [St("მოცულობის ფორმულიდან:", rf"H = \frac{{V}}{{\pi R^2}} = \frac{{{r * r * h}\pi}}{{{r * r}\pi}} = {h}")]
            data = {"kind": "h", "r": r, "V": r * r * h}
        elif d == 5:
            x, y, c = pick(rng, TRIPLES)
            dd, hh = (x, y) if x % 2 == 0 else (y, x)
            if dd % 2:
                raise ValueError("retry")
            r2 = dd // 2
            ans = pi * r2 * r2 * hh
            prompt = f"ცილინდრის ღერძული კვეთა მართკუთხედია, რომლის დიაგონალია {c}, ფუძის დიამეტრი კი {dd}. იპოვე ცილინდრის მოცულობა (π-ს საშუალებით)."
            steps = [St("ღერძული კვეთის გვერდებია დიამეტრი და სიმაღლე:", rf"H = \sqrt{{{c}^2 - {dd}^2}} = {hh}"),
                     St("რადიუსი:", rf"R = \frac{{{dd}}}{{2}} = {r2}"),
                     St("მოცულობა:", rf"V = \pi\cdot {r2 * r2}\cdot {hh} = {L(ans)}")]
            data = {"kind": "V", "r": r2, "h": hh}
        else:
            R = rng.randint(2, 10)
            k = rng.randint(1, 4)
            rise = sp.Rational(4 * k ** 3, 3 * R * R)
            ans = rise
            prompt = (f"ცილინდრულ ჭურჭელში (ფუძის რადიუსი {R} სმ) ასხია წყალი. მასში ჩაუშვეს {k} სმ რადიუსის ბურთულა, რომელიც მთლიანად ჩაიძირა. "
                      "რამდენი სანტიმეტრით აიწია წყლის დონემ?")
            steps = [St("ამოძრავებული წყლის მოცულობა ბურთულის მოცულობის ტოლია:", rf"V = \frac{{4}}{{3}}\pi\cdot {k}^3 = \frac{{{4 * k ** 3}}}{{3}}\pi"),
                     St("ის ცილინდრის ფორმას იღებს (სიმაღლე Δh):", rf"\pi\cdot {R}^2\cdot \Delta h = \frac{{{4 * k ** 3}}}{{3}}\pi"),
                     St("ამოვხსნათ:", rf"\Delta h = \frac{{{4 * k ** 3}}}{{{3 * R * R}}} = {ltx(rise)}")]
            data = {"kind": "rise", "R": R, "k": k}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="ცილინდრის ფუძე წრეა, გვერდითი ზედაპირი გაშლისას — მართკუთხედი.",
                           hint2="ფორმულები:", hint2_latex=r"V = \pi R^2 H,\quad S_{\text{გვ}} = 2\pi RH,\quad S = 2\pi R(R + H)")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        Hs = sp.Symbol("H", positive=True)
        if k == "V":
            same(sp.integrate(pi * d["r"] ** 2, (z, 0, d["h"])), v)
        elif k in ("lat", "full"):
            r, h = sp.Symbol("r", positive=True), d["h"]
            V = sp.integrate(pi * r**2, (z, 0, h))
            lat = sp.diff(V, r).subs(r, d["r"])                  # dV/dr = lateral surface
            same(lat + (2 * pi * d["r"] ** 2 if k == "full" else 0), v)
        elif k == "h":
            same(sp.solve(sp.integrate(pi * d["r"] ** 2, (z, 0, Hs)) - d["V"] * pi, Hs)[0], v)
        else:
            ball = sp.integrate(pi * (d["k"] ** 2 - z**2), (z, -d["k"], d["k"]))
            same(sp.solve(pi * d["R"] ** 2 * Hs - ball, Hs)[0], v)


@register
class Cone(Generator):
    id = "cone"
    topic_id = "cones"
    title_ka = "კონუსი"
    skills = ("cone-volume", "slant-height", "cone-surface")
    formula_refs = ("cone",)

    def build(self, rng, d):
        k = rng.randint(1, 2)
        r, h, l = (k * t for t in pick(rng, TRIPLES))
        if rng.random() < 0.5:
            r, h = h, r
        if d == 1:
            r, h = rng.randint(1, 10), 3 * rng.randint(1, 5)
            ans = pi * r * r * h / 3
            prompt = f"კონუსის ფუძის რადიუსია {r}, სიმაღლე — {h}. იპოვე მოცულობა (π-ს საშუალებით)."
            steps = [St("კონუსის მოცულობა — ცილინდრის მესამედი:", rf"V = \frac{{1}}{{3}}\pi R^2 H = \frac{{1}}{{3}}\pi\cdot {r * r}\cdot {h} = {L(ans)}")]
            data = {"kind": "V", "r": r, "h": h}
        elif d == 2:
            ans = sp.Integer(l)
            prompt = f"კონუსის ფუძის რადიუსია {r}, სიმაღლე — {h}. იპოვე მსახველი."
            steps = [St("სიმაღლე, რადიუსი და მსახველი ქმნიან მართკუთხა სამკუთხედს:", rf"l = \sqrt{{{h}^2 + {r}^2}} = \sqrt{{{h * h + r * r}}} = {l}")]
            data = {"kind": "l", "r": r, "h": h}
        elif d == 3:
            ans = pi * r * l
            prompt = f"კონუსის ფუძის რადიუსია {r}, მსახველი — {l}. იპოვე გვერდითი ზედაპირის ფართობი (π-ს საშუალებით)."
            steps = [St("გვერდითი ზედაპირი:", rf"S_{{\text{{გვ}}}} = \pi R l = \pi\cdot {r}\cdot {l} = {L(ans)}")]
            data = {"kind": "lat", "r": r, "l": l}
        elif d == 4:
            ans = pi * r * r * h / 3
            prompt = f"კონუსის მსახველია {l}, სიმაღლე — {h}. იპოვე მოცულობა (π-ს საშუალებით)."
            steps = [St("ჯერ რადიუსი:", rf"R = \sqrt{{{l}^2 - {h}^2}} = {r}"),
                     St("მოცულობა:", rf"V = \frac{{1}}{{3}}\pi\cdot {r * r}\cdot {h} = {L(ans)}")]
            data = {"kind": "V", "r": r, "h": h}
        elif d == 5:
            ans = pi * r * (r + l)
            prompt = f"კონუსის ფუძის რადიუსია {r}, სიმაღლე — {h}. იპოვე სრული ზედაპირის ფართობი (π-ს საშუალებით)."
            steps = [St("მსახველი:", rf"l = \sqrt{{{h}^2 + {r}^2}} = {l}"),
                     St("სრული = გვერდითი + ფუძე:", rf"S = \pi R l + \pi R^2 = \pi\cdot {r}\cdot {l} + \pi\cdot {r * r} = {L(ans)}")]
            data = {"kind": "full", "r": r, "h": h}
        else:
            ang = sp.Integer(360 * r) / l
            ans = ang
            prompt = f"კონუსის ფუძის რადიუსია {r}, მსახველი — {l}. იპოვე გვერდითი ზედაპირის გაშლის (სექტორის) ცენტრალური კუთხე გრადუსებში."
            if not ang.is_Integer:
                raise ValueError("retry")
            steps = [St("გაშლა — l რადიუსის სექტორი; მისი რკალი ფუძის წრეწირის ტოლია:", r"\frac{\pi l\alpha}{180^\circ} = 2\pi R"),
                     St("ამოვხსნათ:", rf"\alpha = \frac{{360^\circ R}}{{l}} = \frac{{360\cdot {r}}}{{{l}}} = {ang}^\circ")]
            data = {"kind": "sector", "r": r, "l": l}
            return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="degrees", unit_latex=r"^\circ",
                               hint1="კონუსის გვერდითი ზედაპირი გაშლისას სექტორია.",
                               hint2="სექტორის რკალი = ფუძის წრეწირის სიგრძე.", hint2_latex=r"\frac{\pi l\alpha}{180^\circ} = 2\pi R")
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="კონუსის ღერძული კვეთა ტოლფერდა სამკუთხედია — მასში ჩანს R, H და l.",
                           hint2="ფორმულები:", hint2_latex=r"V = \frac{1}{3}\pi R^2 H,\quad l^2 = R^2 + H^2,\quad S_{\text{გვ}} = \pi R l")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        if k == "V":
            same(sp.integrate(pi * (d["r"] * z / d["h"]) ** 2, (z, 0, d["h"])), v)
        elif k == "l":
            same(sp.Point3D(0, 0, d["h"]).distance(sp.Point3D(d["r"], 0, 0)), v)
        else:
            l = d.get("l") or sp.sqrt(d["r"] ** 2 + d["h"] ** 2)
            arc = 2 * pi * d["r"]
            lateral = l * arc / 2                                   # unrolled sector: S = ½·radius·arc
            if k == "lat":
                same(lateral, v)
            elif k == "full":
                same(lateral + pi * d["r"] ** 2, v)
            else:
                same(sp.deg(arc / l), v)


@register
class Sphere(Generator):
    id = "sphere"
    topic_id = "spheres"
    title_ka = "სფერო და ბირთვი"
    skills = ("sphere-volume", "sphere-surface", "scaling")
    formula_refs = ("sphere",)

    def build(self, rng, d):
        r = rng.randint(1, 15)
        if d == 1:
            ans = 4 * pi * r * r
            prompt = f"სფეროს რადიუსია {r}. იპოვე სფეროს ფართობი (π-ს საშუალებით)."
            steps = [St("სფეროს ფართობი:", rf"S = 4\pi R^2 = 4\pi\cdot {r * r} = {L(ans)}")]
            data = {"kind": "S", "r": r}
        elif d == 2:
            ans = sp.Rational(4, 3) * pi * r ** 3
            prompt = f"ბირთვის რადიუსია {r}. იპოვე მოცულობა (π-ს საშუალებით)."
            steps = [St("ბირთვის მოცულობა:", rf"V = \frac{{4}}{{3}}\pi R^3 = \frac{{4}}{{3}}\pi\cdot {r ** 3} = {L(ans)}")]
            data = {"kind": "V", "r": r}
        elif d == 3:
            ans = sp.Rational(4, 3) * pi * r ** 3
            prompt = f"სფეროს ფართობია {4 * r * r}π. იპოვე შესაბამისი ბირთვის მოცულობა (π-ს საშუალებით)."
            steps = [St("ფართობიდან რადიუსი:", rf"4\pi R^2 = {4 * r * r}\pi \Rightarrow R^2 = {r * r} \Rightarrow R = {r}"),
                     St("მოცულობა:", rf"V = \frac{{4}}{{3}}\pi\cdot {r ** 3} = {L(ans)}")]
            data = {"kind": "V", "r": r}
        elif d == 4:
            k = rng.randint(2, 5)
            ans = sp.Integer(k ** 3)
            prompt = f"ბირთვის რადიუსი {k}-ჯერ გაზარდეს. რამდენჯერ გაიზარდა მისი მოცულობა?"
            steps = [St("მოცულობა რადიუსის კუბის პროპორციულია:", rf"\frac{{V_2}}{{V_1}} = \frac{{\frac{{4}}{{3}}\pi(kR)^3}}{{\frac{{4}}{{3}}\pi R^3}} = k^3 = {k}^3 = {k ** 3}")]
            data = {"kind": "scale", "k": k}
        elif d == 5:
            x, dd, R = pick(rng, TRIPLES)
            ans = pi * x * x
            prompt = f"ბირთვის რადიუსია {R}. ცენტრიდან {dd} მანძილზე გავლებულია სიბრტყე. იპოვე კვეთის ფართობი (π-ს საშუალებით)."
            steps = [St("კვეთა წრეა; მისი რადიუსი, მანძილი ცენტრამდე და ბირთვის რადიუსი — მართკუთხა სამკუთხედი:", rf"r = \sqrt{{{R}^2 - {dd}^2}} = {x}"),
                     St("კვეთის ფართობი:", rf"S = \pi r^2 = {L(ans)}")]
            data = {"kind": "section", "R": R, "d": dd}
        else:
            ans = sp.Rational(2, 3)
            a = rng.randint(1, 9)
            prompt = f"ბირთვი ჩახაზულია ცილინდრში (ცილინდრის ფუძის რადიუსი {a}, სიმაღლე {2 * a}). რისი ტოლია ბირთვისა და ცილინდრის მოცულობების შეფარდება?"
            steps = [St("ბირთვის რადიუსი ცილინდრის რადიუსის ტოლია, სიმაღლე — დიამეტრის:", rf"V_{{\text{{ბ}}}} = \frac{{4}}{{3}}\pi\cdot {a ** 3},\quad V_{{\text{{ც}}}} = \pi\cdot {a * a}\cdot {2 * a} = {2 * a ** 3}\pi"),
                     St("შეფარდება (არქიმედეს შედეგი):", rf"\frac{{V_{{\text{{ბ}}}}}}{{V_{{\text{{ც}}}}}} = \frac{{\frac{{4}}{{3}}\cdot {a ** 3}}}{{{2 * a ** 3}}} = \frac{{2}}{{3}}")]
            data = {"kind": "archimedes", "a": a}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data,
                           hint1="სფეროსა და ბირთვის ყველა სიდიდე მხოლოდ რადიუსზეა დამოკიდებული.",
                           hint2="ფორმულები:", hint2_latex=r"S = 4\pi R^2,\qquad V = \frac{4}{3}\pi R^3")

    def verify(self, p):
        d = p.data
        v = sp.sympify(p.answer.value)
        k = d["kind"]
        R = sp.Symbol("R", positive=True)
        ball = sp.integrate(pi * (R**2 - z**2), (z, -R, R))            # Cavalieri: slices are discs
        if k == "V":
            same(ball.subs(R, d["r"]), v)
        elif k == "S":
            same(sp.diff(ball, R).subs(R, d["r"]), v)                     # dV/dR = surface
        elif k == "scale":
            same(ball.subs(R, d["k"] * 7) / ball.subs(R, 7), v)
        elif k == "section":
            same(pi * (d["R"] ** 2 - d["d"] ** 2), v)
        else:
            a = d["a"]
            same(ball.subs(R, a) / sp.integrate(pi * a**2, (z, 0, 2 * a)), v)
