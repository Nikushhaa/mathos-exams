"""Generators: word problems (motion, joint work, mixtures). Each problem's data
holds the physical quantities; ``verify`` re-solves the model with SymPy."""

from __future__ import annotations

from fractions import Fraction

import sympy as sp

from mathos.generators.base import Generator, St, check, ltx, pick, same
from mathos.generators.registry import register

t, v, x = sp.symbols("t v x", positive=True)


def dtx(q) -> str:
    """Plain-text number (Georgian decimal comma)."""
    q = Fraction(q)
    if q.denominator == 1:
        return str(q.numerator)
    if 10**6 % q.denominator == 0 or q.denominator in (2, 4, 5, 8, 20, 25, 40, 50):
        return str(float(q)).replace(".", ",")
    return f"{q.numerator}/{q.denominator}"


@register
class MotionProblem(Generator):
    id = "motion-problem"
    topic_id = "motion-problems"
    title_ka = "მოძრაობის ამოცანები"
    skills = ("s-vt", "towards", "catch-up", "river", "average-speed")
    formula_refs = ("motion-formula",)

    def build(self, rng, d):
        if d == 1:
            sp_, tm = rng.randint(4, 20) * 5, rng.randint(2, 6)
            ans = sp_ * tm
            prompt = f"ავტომობილი {sp_} კმ/სთ სიჩქარით მოძრაობს. რა მანძილს გაივლის {tm} საათში (კმ)?"
            steps = [St("მანძილი = სიჩქარე × დრო:", rf"s = vt = {sp_}\cdot {tm} = {ans}")]
            data = {"kind": "s", "v": sp_, "t": tm}
        elif d == 2:
            v1, v2 = rng.randint(4, 18) * 5, rng.randint(4, 18) * 5
            tm = Fraction(pick(rng, [1, 2, 3, 4, 5, 6, 3, 5]), pick(rng, [1, 1, 2]))
            S = (v1 + v2) * tm
            if S.denominator != 1:
                raise ValueError("retry")
            ans = tm
            prompt = (f"ორი ქალაქიდან, რომელთა შორის მანძილი {S} კმ-ია, ერთდროულად ერთმანეთის შესახვედრად გამოვიდა ორი ავტომობილი "
                      f"{v1} კმ/სთ და {v2} კმ/სთ სიჩქარით. რამდენ საათში შეხვდებიან?")
            steps = [St("ერთმანეთისკენ მოძრაობისას დაახლოების სიჩქარე სიჩქარეების ჯამია:", rf"v = {v1} + {v2} = {v1 + v2}\ \text{{კმ/სთ}}"),
                     St("შეხვედრის დრო:", rf"t = \frac{{{S}}}{{{v1 + v2}}} = {ltx(tm)}\ \text{{სთ}}")]
            data = {"kind": "towards", "S": int(S), "v1": v1, "v2": v2}
        elif d == 3:
            v1 = rng.randint(8, 16) * 5
            v2 = v1 + rng.randint(1, 6) * 5
            head = rng.randint(1, 3)
            ans = Fraction(v1 * head, v2 - v1)
            if ans.denominator not in (1, 2, 4):
                raise ValueError("retry")
            prompt = (f"A პუნქტიდან გავიდა ავტობუსი {v1} კმ/სთ სიჩქარით. {head} საათის შემდეგ იმავე პუნქტიდან, იმავე მიმართულებით გავიდა ავტომობილი "
                      f"{v2} კმ/სთ სიჩქარით. რამდენ საათში დაეწევა ავტომობილი ავტობუსს (ავტომობილის გასვლიდან)?")
            steps = [St(f"{head} სთ-ში ავტობუსმა გაიარა:", rf"{v1}\cdot {head} = {v1 * head}\ \text{{კმ}}"),
                     St("დაწევის სიჩქარე — სიჩქარეების სხვაობა:", rf"{v2} - {v1} = {v2 - v1}\ \text{{კმ/სთ}}"),
                     St("დრო:", rf"t = \frac{{{v1 * head}}}{{{v2 - v1}}} = {ltx(ans)}\ \text{{სთ}}")]
            data = {"kind": "catch", "v1": v1, "v2": v2, "head": head}
        elif d == 4:
            own, cur = rng.randint(8, 25), rng.randint(1, 5)
            tdown = rng.randint(2, 5)
            S = (own + cur) * tdown
            tup = Fraction(S, own - cur)
            ans = tup
            if tup.denominator not in (1, 2, 4, 5):
                raise ValueError("retry")
            prompt = (f"ნავის საკუთარი სიჩქარეა {own} კმ/სთ, დინების სიჩქარე — {cur} კმ/სთ. დინების მიმართულებით ნავმა {S} კმ გაიარა. "
                      "რამდენ საათს მოანდომებს იგივე მანძილის დინების საწინააღმდეგოდ გავლას?")
            steps = [St("დინების საწინააღმდეგოდ სიჩქარე — საკუთარს მინუს დინება:", rf"{own} - {cur} = {own - cur}\ \text{{კმ/სთ}}"),
                     St("დრო:", rf"t = \frac{{{S}}}{{{own - cur}}} = {ltx(tup)}\ \text{{სთ}}")]
            data = {"kind": "river", "own": own, "cur": cur, "S": S}
        elif d == 5:
            v1, v2 = pick(rng, [(40, 60), (30, 60), (60, 90), (20, 30), (45, 90), (36, 45), (60, 80), (70, 105)])
            ans = Fraction(2 * v1 * v2, v1 + v2)
            prompt = (f"ავტომობილმა A-დან B-მდე {v1} კმ/სთ სიჩქარით იმოძრავა, უკან კი — {v2} კმ/სთ სიჩქარით. "
                      "იპოვე საშუალო სიჩქარე მთელ გზაზე (კმ/სთ).")
            steps = [St("საშუალო სიჩქარე ≠ სიჩქარეების საშუალო! აღვნიშნოთ მანძილი AB = s. მთელი გზა 2s, მთელი დრო:", rf"t = \frac{{s}}{{{v1}}} + \frac{{s}}{{{v2}}} = {ltx(Fraction(v1 + v2, v1 * v2))}s"),
                     St("საშუალო სიჩქარე — მთელი გზა / მთელი დრო:", rf"v_{{\text{{საშ}}}} = \frac{{2s}}{{t}} = \frac{{2}}{{{ltx(Fraction(v1 + v2, v1 * v2))}}} = {ltx(ans)}")]
            data = {"kind": "avg", "v1": v1, "v2": v2}
        else:
            # find speed: S km; second car is k km/h faster and arrives h hours earlier
            v0 = rng.randint(6, 18) * 5
            k = rng.randint(1, 4) * 5
            S = rng.randint(2, 6) * 60
            dt = Fraction(S, v0) - Fraction(S, v0 + k)
            if dt.denominator not in (1, 2, 3, 4, 5, 6) or dt <= 0:
                raise ValueError("retry")
            ans = Fraction(v0)
            prompt = (f"ორი ავტომობილი ერთდროულად გავიდა {S} კმ-ის მანძილზე. პირველის სიჩქარე მეორისაზე {k} კმ/სთ-ით მეტია, "
                      f"ამიტომ ის {dtx(dt)} საათით ადრე ჩავიდა. იპოვე მეორე ავტომობილის სიჩქარე (კმ/სთ).")
            steps = [St("აღვნიშნოთ მეორის სიჩქარე v; პირველის — v + " + f"{k}. დროების სხვაობა:", rf"\frac{{{S}}}{{v}} - \frac{{{S}}}{{v + {k}}} = {ltx(dt)}"),
                     St("საერთო მნიშვნელზე მიყვანით:", rf"\frac{{{S}\cdot {k}}}{{v(v + {k})}} = {ltx(dt)} \Rightarrow v(v + {k}) = {ltx(Fraction(S * k) / dt)}"),
                     St("კვადრატული განტოლება:", rf"v^2 + {k}v - {ltx(Fraction(S * k) / dt)} = 0"),
                     St("დადებითი ფესვი (სიჩქარე უარყოფითი ვერ იქნება):", rf"v = {v0}")]
            data = {"kind": "speed", "S": S, "k": k, "dt": str(dt)}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="number",
                           hint1="ჩაწერე, რა არის ცნობილი: სიჩქარე, დრო, მანძილი — და რომელი ორით შეიძლება მესამის პოვნა.",
                           hint2="ძირითადი კავშირი:", hint2_latex=r"s = vt,\quad v_{\text{შეხვ.}} = v_1 + v_2,\quad v_{\text{დაწევ.}} = v_2 - v_1")

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "s":
            sol = d["v"] * d["t"]
        elif k == "towards":
            sol = sp.solve(d["v1"] * t + d["v2"] * t - d["S"], t)[0]
        elif k == "catch":
            sol = sp.solve(d["v1"] * (t + d["head"]) - d["v2"] * t, t)[0]
        elif k == "river":
            tdown = sp.Rational(d["S"], d["own"] + d["cur"])
            check(tdown > 0, "downstream time")
            sol = sp.solve((d["own"] - d["cur"]) * t - d["S"], t)[0]
        elif k == "avg":
            s = 1
            sol = sp.Rational(2 * s) / (sp.Rational(s, d["v1"]) + sp.Rational(s, d["v2"]))
        else:
            sols = sp.solve(d["S"] / v - d["S"] / (v + d["k"]) - sp.Rational(d["dt"]), v)
            check(len(sols) == 1, "one positive speed")
            sol = sols[0]
        same(sol, sp.sympify(p.answer.value))


@register
class WorkProblem(Generator):
    id = "work-problem"
    topic_id = "work-problems"
    title_ka = "ერთობლივი სამუშაოს ამოცანები"
    skills = ("work-rate", "together", "pipes", "remaining-work")
    formula_refs = ("work-problems",)

    PAIRS = [(2, 3), (3, 6), (4, 12), (6, 12), (10, 15), (12, 24), (20, 30), (5, 20), (6, 3), (12, 4), (15, 10), (8, 24), (9, 18), (6, 30)]

    def build(self, rng, d):
        a, b = pick(rng, self.PAIRS)
        together = Fraction(a * b, a + b)
        if d == 1:
            n = rng.randint(2, 9)
            ans = Fraction(1, n)
            prompt = f"ოსტატი სამუშაოს {n} დღეში ასრულებს. სამუშაოს რა ნაწილს ასრულებს ერთ დღეში?"
            steps = [St("მთელი სამუშაო = 1. მწარმოებლურობა — ერთ დღეში შესრულებული ნაწილი:", rf"\frac{{1}}{{{n}}}")]
            data = {"kind": "rate", "n": n}
        elif d in (2, 3):
            ans = together
            who = ("ორი ოსტატი", "პირველი ოსტატი", "მეორე ოსტატი", "საათში") if d == 2 else ("ორი მილი", "პირველი მილი", "მეორე მილი", "საათში")
            noun = "სამუშაოს" if d == 2 else "აუზს"
            verb = "ასრულებს" if d == 2 else "ავსებს"
            together_verb = "შეასრულებენ სამუშაოს" if d == 2 else "აავსებენ აუზს"
            prompt = f"{who[1]} {noun} {a} საათში {verb}, {who[2]} — {b} საათში. რამდენ საათში {together_verb} ერთად?"
            steps = [St("მწარმოებლურობები (საათში):", rf"\frac{{1}}{{{a}}}\ \text{{და}}\ \frac{{1}}{{{b}}}"),
                     St("ერთად (საათში):", rf"\frac{{1}}{{{a}}} + \frac{{1}}{{{b}}} = {ltx(1 / together)}"),
                     St("დრო = 1 / ერთობლივი მწარმოებლურობა:", rf"t = 1 : {ltx(1 / together)} = {ltx(together)}")]
            data = {"kind": "together", "a": a, "b": b}
        elif d == 4:
            lo, hi = sorted((a, b))
            if lo == hi:
                raise ValueError("retry")
            ans = Fraction(lo * hi, hi - lo)
            prompt = f"პირველი მილი ცარიელ აუზს {lo} საათში ავსებს, მეორე მილი კი სავსე აუზს {hi} საათში ცლის. თუ ორივე მილი ერთდროულად ჩაირთო, რამდენ საათში აივსება ცარიელი აუზი?"
            steps = [St("ავსება დადებითია, ცლა — უარყოფითი (საათში):", rf"\frac{{1}}{{{lo}}} - \frac{{1}}{{{hi}}} = {ltx(1 / ans)}"),
                     St("დრო:", rf"t = 1 : {ltx(1 / ans)} = {ltx(ans)}")]
            data = {"kind": "fill-drain", "a": lo, "b": hi}
        elif d == 5:
            ans = Fraction(b)
            prompt = f"ორი ოსტატი ერთად სამუშაოს {dtx(together)} საათში ასრულებს. პირველი მარტო — {a} საათში. რამდენ საათში შეასრულებს მეორე მარტო?"
            steps = [St("ერთად 1 საათში ასრულებენ სამუშაოს ნაწილს:", rf"1 : {ltx(together)} = {ltx(1 / together)}"),
                     St("მეორის მწარმოებლურობა — სხვაობა:", rf"{ltx(1 / together)} - \frac{{1}}{{{a}}} = {ltx(1 / together - Fraction(1, a))}"),
                     St("დრო:", rf"t_2 = {ltx(1 / (1 / together - Fraction(1, a)))}")]
            data = {"kind": "second", "together": str(together), "a": a}
        else:
            h = rng.randint(1, max(1, min(a, b) - 1))
            rest = 1 - Fraction(h, a) - Fraction(h, b)
            if rest <= 0:
                raise ValueError("retry")
            ans = rest * b
            prompt = (f"პირველი ოსტატი სამუშაოს {a} საათში ასრულებს, მეორე — {b} საათში. ისინი {h} საათი მუშაობდნენ ერთად, "
                      "შემდეგ პირველი წავიდა. რამდენ საათში დაასრულებს მეორე დარჩენილ სამუშაოს?")
            steps = [St(f"{h} საათში ერთად შეასრულეს:", rf"{h}\left(\frac{{1}}{{{a}}} + \frac{{1}}{{{b}}}\right) = {ltx(1 - rest)}"),
                     St("დარჩა:", rf"1 - {ltx(1 - rest)} = {ltx(rest)}"),
                     St("მეორე ამას შეასრულებს:", rf"{ltx(rest)} : \frac{{1}}{{{b}}} = {ltx(ans)}")]
            data = {"kind": "rest", "a": a, "b": b, "h": h}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="number",
                           hint1="მთელი სამუშაო აიღე 1-ად; მწარმოებლურობა = 1 / დრო.",
                           hint2="ერთად მუშაობისას მწარმოებლურობები იკრიბება:", hint2_latex=r"\frac{1}{t} = \frac{1}{t_1} + \frac{1}{t_2}")

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "rate":
            sol = sp.Rational(1, d["n"])
        elif k == "together":
            sol = sp.solve(t / d["a"] + t / d["b"] - 1, t)[0]
        elif k == "fill-drain":
            sol = sp.solve(t / d["a"] - t / d["b"] - 1, t)[0]
        elif k == "second":
            sol = sp.solve(sp.Rational(d["together"]) / d["a"] + sp.Rational(d["together"]) / x - 1, x)[0]
        else:
            sol = sp.solve(sp.Rational(d["h"], d["a"]) + (d["h"] + t) / d["b"] - 1, t)[0]
        same(sol, sp.sympify(p.answer.value))


@register
class MixtureProblem(Generator):
    id = "mixture-problem"
    topic_id = "mixture-percent-problems"
    title_ka = "ნარევები და ხსნარები"
    skills = ("concentration", "mixing", "dilution", "evaporation")
    formula_refs = ("mixture-concentration",)

    def build(self, rng, d):
        if d == 1:
            m, p_ = rng.randint(2, 20) * 10, pick(rng, [5, 10, 15, 20, 25, 30, 40])
            ans = Fraction(m * p_, 100)
            prompt = f"{m} გ ხსნარში მარილის კონცენტრაცია {p_}%-ია. რამდენი გრამი მარილია ხსნარში?"
            steps = [St("ნივთიერების მასა = ხსნარის მასა × კონცენტრაცია:", rf"{m}\cdot\frac{{{p_}}}{{100}} = {ltx(ans)}\ \text{{გ}}")]
            data = {"kind": "amount", "m": m, "p": p_}
        elif d == 2:
            m = rng.randint(2, 20) * 10
            salt = Fraction(m * pick(rng, [5, 10, 15, 20, 25, 30, 40]), 100)
            ans = salt / m * 100
            prompt = f"{m} გ ხსნარში {dtx(salt)} გ შაქარია. იპოვე კონცენტრაცია (%)."
            steps = [St("კონცენტრაცია = ნივთიერება / ხსნარი × 100%:", rf"\frac{{{ltx(salt)}}}{{{m}}}\cdot 100\% = {ltx(ans)}\%")]
            data = {"kind": "conc", "m": m, "salt": str(salt)}
        elif d == 3:
            m1, m2 = rng.randint(1, 8) * 50, rng.randint(1, 8) * 50
            p1, p2 = rng.sample([5, 10, 15, 20, 25, 30, 40, 50, 60], 2)
            ans = Fraction(m1 * p1 + m2 * p2, m1 + m2)
            if ans.denominator > 4:
                raise ValueError("retry")
            prompt = f"შეურიეს {m1} გ {p1}%-იანი და {m2} გ {p2}%-იანი ხსნარი. იპოვე მიღებული ხსნარის კონცენტრაცია (%)."
            steps = [St("ნივთიერება პირველში და მეორეში:", rf"{m1}\cdot {ltx(Fraction(p1, 100))} = {ltx(Fraction(m1 * p1, 100))},\quad {m2}\cdot {ltx(Fraction(p2, 100))} = {ltx(Fraction(m2 * p2, 100))}"),
                     St("სულ ნივთიერება და სულ ხსნარი:", rf"{ltx(Fraction(m1 * p1 + m2 * p2, 100))}\ \text{{გ}},\quad {m1 + m2}\ \text{{გ}}"),
                     St("კონცენტრაცია:", rf"\frac{{{ltx(Fraction(m1 * p1 + m2 * p2, 100))}}}{{{m1 + m2}}}\cdot 100\% = {ltx(ans)}\%")]
            data = {"kind": "mix", "m": [m1, m2], "p": [p1, p2]}
        elif d == 4:
            m, p_ = rng.randint(2, 10) * 50, pick(rng, [10, 20, 30, 40, 50])
            q = pick(rng, [qq for qq in [5, 8, 10, 15, 20, 25] if qq < p_])
            w = Fraction(m * p_, q) - m
            if w.denominator != 1:
                raise ValueError("retry")
            ans = w
            prompt = f"{m} გ {p_}%-იან ხსნარს რამდენი გრამი წყალი უნდა დავამატოთ, რომ მივიღოთ {q}%-იანი ხსნარი?"
            steps = [St("ნივთიერების რაოდენობა არ იცვლება:", rf"{m}\cdot {ltx(Fraction(p_, 100))} = {ltx(Fraction(m * p_, 100))}\ \text{{გ}}"),
                     St(f"ახალი ხსნარის მასა (ეს ნივთიერება {q}% უნდა იყოს):", rf"{ltx(Fraction(m * p_, 100))} : {ltx(Fraction(q, 100))} = {ltx(Fraction(m * p_, q))}\ \text{{გ}}"),
                     St("დასამატებელი წყალი:", rf"{ltx(Fraction(m * p_, q))} - {m} = {ltx(w)}\ \text{{გ}}")]
            data = {"kind": "dilute", "m": m, "p": p_, "q": q}
        elif d == 5:
            m = rng.randint(2, 10) * 100
            p_ = pick(rng, [60, 70, 80, 90, 95, 99])
            q = pick(rng, [qq for qq in [20, 40, 50, 60, 75, 80, 90] if qq < p_])
            dry = Fraction(m * (100 - p_), 100)
            new_m = dry / Fraction(100 - q, 100)
            ans = new_m
            if new_m.denominator != 1:
                raise ValueError("retry")
            prompt = f"ახალი სოკოს {p_}% წყალია. {m} გ სოკო გააშრეს და წყლის შემცველობა {q}%-მდე შემცირდა. რამდენს იწონის გამხმარი სოკო (გ)?"
            steps = [St("მშრალი ნივთიერება არ იცვლება:", rf"{m}\cdot {ltx(Fraction(100 - p_, 100))} = {ltx(dry)}\ \text{{გ}}"),
                     St(f"გამხმარში მშრალი ნივთიერება {100 - q}%-ია:", rf"{ltx(dry)} : {ltx(Fraction(100 - q, 100))} = {ltx(new_m)}\ \text{{გ}}")]
            data = {"kind": "dry", "m": m, "p": p_, "q": q}
        else:
            p1, p2 = sorted(rng.sample([10, 20, 25, 30, 40, 50, 60, 70], 2))
            target = rng.randint(p1 + 1, p2 - 1)
            M = rng.randint(2, 10) * 100
            m1 = Fraction(M * (p2 - target), p2 - p1)
            if m1.denominator != 1:
                raise ValueError("retry")
            ans = m1
            prompt = f"{p1}%-იანი და {p2}%-იანი ხსნარებიდან უნდა მივიღოთ {M} გ {target}%-იანი ხსნარი. რამდენი გრამი {p1}%-იანი ხსნარი უნდა ავიღოთ?"
            steps = [St(f"აღვნიშნოთ x — {p1}%-იანის მასა, მაშინ {p2}%-იანის მასაა {M} − x. ნივთიერების ბალანსი:",
                        rf"{ltx(Fraction(p1, 100))}x + {ltx(Fraction(p2, 100))}({M} - x) = {ltx(Fraction(target, 100))}\cdot {M}"),
                     St("გავამრავლოთ 100-ზე და ამოვხსნათ:", rf"{p1}x + {p2 * M} - {p2}x = {target * M} \Rightarrow {p2 - p1}x = {(p2 - target) * M}"),
                     St("ამოვხსნათ x:", rf"x = {ltx(m1)}\ \text{{გ}}")]
            data = {"kind": "target", "p": [p1, p2], "target": target, "M": M}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="number",
                           hint1="ხსნარის ამოცანებში მთავარია: რამდენი გრამია სუფთა ნივთიერება — ის ხშირად არ იცვლება.",
                           hint2="კონცენტრაცია:", hint2_latex=r"p = \frac{m_{\text{ნივთ.}}}{m_{\text{ხსნ.}}}\cdot 100\%")

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "amount":
            sol = sp.Rational(d["m"] * d["p"], 100)
        elif k == "conc":
            sol = sp.solve(d["m"] * x / 100 - sp.Rational(d["salt"]), x)[0]
        elif k == "mix":
            (m1, m2), (p1, p2) = d["m"], d["p"]
            sol = sp.solve((m1 + m2) * x / 100 - (m1 * sp.Rational(p1, 100) + m2 * sp.Rational(p2, 100)), x)[0]
        elif k == "dilute":
            sol = sp.solve((d["m"] + x) * sp.Rational(d["q"], 100) - d["m"] * sp.Rational(d["p"], 100), x)[0]
        elif k == "dry":
            water0 = d["m"] * sp.Rational(d["p"], 100)
            # evaporate w grams of water: (water0 - w) / (m - w) = q%
            w = sp.solve((water0 - x) - sp.Rational(d["q"], 100) * (d["m"] - x), x)[0]
            sol = d["m"] - w
        else:
            (p1, p2), tg, M = d["p"], d["target"], d["M"]
            sol = sp.solve(p1 * x + p2 * (M - x) - tg * M, x)[0]
        same(sol, sp.sympify(p.answer.value))
