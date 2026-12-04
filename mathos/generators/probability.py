"""Generators: combinatorics, probability, statistics. Verification is by brute-force
enumeration (itertools) or Python's ``statistics`` module — never the formula used
in the solution."""

from __future__ import annotations

import itertools
import math
import statistics
from fractions import Fraction

import sympy as sp

from mathos.generators.base import Generator, St, ltx, pick, same
from mathos.generators.registry import register

NAMES = ["ანა", "ბექა", "გიო", "დათო", "ელენე", "ზურა", "თეა", "ია", "კოტე", "ლიკა"]


@register
class Combinatorics(Generator):
    id = "combinatorics"
    topic_id = "combinatorics"
    title_ka = "კომბინატორიკა"
    skills = ("permutations", "arrangements", "combinations", "product-rule")
    formula_refs = ("permutations", "arrangements", "combinations")

    def build(self, rng, d):
        if d == 1:
            n = rng.randint(3, 7)
            ans = math.factorial(n)
            prompt = f"რამდენი სხვადასხვა გზით შეიძლება {n} წიგნის თაროზე ერთ რიგად დალაგება?"
            prod = r" \cdot ".join(str(i) for i in range(n, 0, -1))
            steps = [St("ყველა წიგნი მონაწილეობს და რიგს აქვს მნიშვნელობა — გადანაცვლებებია:", rf"P_{{{n}}} = {n}! = {prod} = {ans}")]
            data = {"kind": "perm", "n": n}
        elif d == 2:
            n, k = rng.randint(5, 10), rng.randint(2, 3)
            ans = math.perm(n, k)
            prompt = f"კლასში {n} მოსწავლეა. რამდენი გზით შეიძლება ავირჩიოთ {['', '', 'კლასის თავმჯდომარე და მოადგილე', 'თავმჯდომარე, მოადგილე და მდივანი'][k]}?"
            prod = r" \cdot ".join(str(n - i) for i in range(k))
            steps = [St("ვირჩევთ რამდენიმეს და როლები განსხვავებულია (რიგს აქვს მნიშვნელობა) — წყობებია:", rf"A_{{{n}}}^{{{k}}} = \frac{{{n}!}}{{({n} - {k})!}} = {prod} = {ans}")]
            data = {"kind": "arr", "n": n, "k": k}
        elif d in (3, 4):
            n = rng.randint(5, 12)
            k = 2 if d == 4 else rng.randint(2, 4)
            ans = math.comb(n, k)
            if d == 4:
                prompt = f"შეხვედრაზე {n} ადამიანი მივიდა და თითოეული ყველას ერთხელ ჩამოართვა ხელი. სულ რამდენი ხელის ჩამორთმევა მოხდა?"
                steps = [St("ხელის ჩამორთმევა — 2 ადამიანის წყვილი, რიგი არ არის მნიშვნელოვანი:", rf"C_{{{n}}}^{{2}} = \frac{{{n}\cdot {n - 1}}}{{2}} = {ans}")]
            else:
                prompt = f"{n} მოსწავლიდან უნდა შეირჩეს {k} კაციანი გუნდი. რამდენი გზით შეიძლება ამის გაკეთება?"
                steps = [St("გუნდის წევრებს შორის რიგი არ არის მნიშვნელოვანი — ჯუფთებებია:", rf"C_{{{n}}}^{{{k}}} = \frac{{{n}!}}{{{k}!\,({n} - {k})!}} = {ans}")]
            data = {"kind": "comb", "n": n, "k": k}
        elif d == 5:
            a, b, c = rng.randint(2, 6), rng.randint(2, 6), rng.randint(2, 5)
            ans = a * b * c
            prompt = f"კაფეში არის {a} სახის სალათი, {b} ძირითადი კერძი და {c} დესერტი. რამდენი სხვადასხვა სადილის შედგენა შეიძლება (თითო თითოეულიდან)?"
            steps = [St("ნამრავლის წესი: თითოეული არჩევანი დამოუკიდებელია, ვარიანტები მრავლდება:", rf"{a}\cdot {b}\cdot {c} = {ans}")]
            data = {"kind": "product", "s": [a, b, c]}
        else:
            boys, girls = rng.randint(4, 8), rng.randint(3, 7)
            i, j = rng.randint(1, 3), rng.randint(1, 2)
            ans = math.comb(boys, i) * math.comb(girls, j)
            prompt = f"ჯგუფში {boys} ბიჭი და {girls} გოგოა. რამდენი გზით შეიძლება შევადგინოთ დელეგაცია, რომელშიც {i} ბიჭი და {j} გოგოა?"
            steps = [St("ბიჭების არჩევა:", rf"C_{{{boys}}}^{{{i}}} = {math.comb(boys, i)}"),
                     St("გოგოების არჩევა:", rf"C_{{{girls}}}^{{{j}}} = {math.comb(girls, j)}"),
                     St("ნამრავლის წესი:", rf"{math.comb(boys, i)}\cdot {math.comb(girls, j)} = {ans}")]
            data = {"kind": "mixed", "boys": boys, "girls": girls, "i": i, "j": j}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="integer",
                           hint1="ჰკითხე საკუთარ თავს: ყველა ელემენტი მონაწილეობს? რიგს აქვს მნიშვნელობა?",
                           hint2="ფორმულები:", hint2_latex=r"P_n = n!,\quad A_n^k = \frac{n!}{(n-k)!},\quad C_n^k = \frac{n!}{k!(n-k)!}")

    def verify(self, p):
        d = p.data
        k = d["kind"]
        if k == "perm":
            v = sum(1 for _ in itertools.permutations(range(d["n"])))
        elif k == "arr":
            v = sum(1 for _ in itertools.permutations(range(d["n"]), d["k"]))
        elif k == "comb":
            v = sum(1 for _ in itertools.combinations(range(d["n"]), d["k"]))
        elif k == "product":
            v = sum(1 for _ in itertools.product(*[range(s) for s in d["s"]]))
        else:
            people = [("b", x) for x in range(d["boys"])] + [("g", x) for x in range(d["girls"])]
            v = sum(1 for grp in itertools.combinations(people, d["i"] + d["j"])
                    if sum(1 for t, _ in grp if t == "b") == d["i"])
        same(v, sp.sympify(p.answer.value))


@register
class Probability(Generator):
    id = "probability"
    topic_id = "probability"
    title_ka = "ალბათობა"
    skills = ("classical-probability", "two-dice", "without-replacement", "complement")
    formula_refs = ("classical-probability", "combinations")

    def build(self, rng, d):
        if d == 1:
            ev = pick(rng, [("ლუწი რიცხვი", [2, 4, 6]), ("3-ზე მეტი", [4, 5, 6]), ("3-ის ჯერადი", [3, 6]), ("მარტივი რიცხვი", [2, 3, 5]), ("6", [6]), ("5-ზე ნაკლები", [1, 2, 3, 4])])
            name, good = ev
            ans = Fraction(len(good), 6)
            prompt = f"აგდებენ სათამაშო კამათელს. რისი ტოლია ალბათობა, რომ მოვა {name}?"
            steps = [St("ყველა თანაბრად შესაძლო შედეგი: 1, 2, 3, 4, 5, 6 — სულ 6.", None),
                     St("ხელსაყრელი შედეგები:", ",\\ ".join(map(str, good)) + rf"\quad (m = {len(good)})"),
                     St("კლასიკური ალბათობა:", rf"P = \frac{{m}}{{n}} = \frac{{{len(good)}}}{{6}} = {ltx(ans)}")]
            data = {"kind": "die", "good": good}
        elif d == 2:
            s = rng.randint(2, 12)
            m = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s)
            ans = Fraction(m, 36)
            prompt = f"ერთდროულად აგდებენ ორ კამათელს. რისი ტოლია ალბათობა, რომ მოსული ქულების ჯამი {s} იქნება?"
            pairs = [f"({a};{s - a})" for a in range(1, 7) if 1 <= s - a <= 6]
            steps = [St("შედეგი — ქულების წყვილი; სულ 6·6 = 36 თანაბრად შესაძლო წყვილი.", None),
                     St(f"ხელსაყრელი წყვილები (ჯამი {s}):", ",\\ ".join(pairs) + rf"\quad (m = {m})"),
                     St("ალბათობა:", rf"P = \frac{{{m}}}{{36}} = {ltx(ans)}")]
            data = {"kind": "dice-sum", "s": s}
        elif d == 3:
            r, b, g = rng.randint(1, 8), rng.randint(1, 8), rng.randint(0, 6)
            ans = Fraction(r, r + b + g)
            extra = f", {g} მწვანე" if g else ""
            prompt = f"ყუთში {r} წითელი, {b} ლურჯი{extra} ბურთია. შემთხვევით იღებენ ერთ ბურთს. რისი ტოლია ალბათობა, რომ ის წითელი იქნება?"
            steps = [St("სულ ბურთები:", rf"n = {r} + {b}{' + ' + str(g) if g else ''} = {r + b + g}"),
                     St("ხელსაყრელი (წითელი):", rf"m = {r}"),
                     St("ალბათობა:", rf"P = \frac{{{r}}}{{{r + b + g}}} = {ltx(ans)}")]
            data = {"kind": "urn1", "balls": [r, b, g]}
        elif d == 4:
            r, b = rng.randint(2, 7), rng.randint(1, 7)
            n = r + b
            ans = Fraction(r * (r - 1), n * (n - 1))
            prompt = f"ყუთში {r} წითელი და {b} ლურჯი ბურთია. შემთხვევით (დაბრუნების გარეშე) იღებენ 2 ბურთს. რისი ტოლია ალბათობა, რომ ორივე წითელი იქნება?"
            steps = [St("ყველა შესაძლო წყვილი:", rf"C_{{{n}}}^{{2}} = {math.comb(n, 2)}"),
                     St("ორივე წითელი:", rf"C_{{{r}}}^{{2}} = {math.comb(r, 2)}"),
                     St("ალბათობა:", rf"P = \frac{{{math.comb(r, 2)}}}{{{math.comb(n, 2)}}} = {ltx(ans)}")]
            data = {"kind": "urn2", "r": r, "b": b}
        elif d == 5:
            n = rng.randint(2, 5)
            ans = 1 - Fraction(1, 2 ** n)
            prompt = f"მონეტას აგდებენ {n}-ჯერ. რისი ტოლია ალბათობა, რომ ერთხელ მაინც მოვა გერბი?"
            steps = [St("საწინააღმდეგო ხდომილება: გერბი არცერთხელ (ყველა — საფასური):", rf"P(\bar A) = \left(\frac{{1}}{{2}}\right)^{{{n}}} = \frac{{1}}{{{2 ** n}}}"),
                     St("„ერთხელ მაინც“ — საწინააღმდეგოს დამატება 1-მდე:", rf"P(A) = 1 - \frac{{1}}{{{2 ** n}}} = {ltx(ans)}")]
            data = {"kind": "coins", "n": n}
        else:
            N = pick(rng, [20, 30, 40, 50, 60, 100])
            a, b = rng.sample([2, 3, 4, 5, 6, 7], 2)
            cnt = N // a + N // b - N // (a * b // math.gcd(a, b))
            ans = Fraction(cnt, N)
            lcm = a * b // math.gcd(a, b)
            prompt = f"1-დან {N}-მდე რიცხვებიდან შემთხვევით ირჩევენ ერთს. რისი ტოლია ალბათობა, რომ ის {a}-ზე ან {b}-ზე იყოფა?"
            steps = [St(f"{a}-ის ჯერადები: {N // a}; {b}-ის ჯერადები: {N // b}.", None),
                     St(f"ორივეზე იყოფა (უსჯ = {lcm}) — ისინი ორჯერ დავთვალეთ:", rf"\left\lfloor\frac{{{N}}}{{{lcm}}}\right\rfloor = {N // lcm}"),
                     St("ჩართვა-გამორიცხვა:", rf"m = {N // a} + {N // b} - {N // lcm} = {cnt}"),
                     St("ალბათობა:", rf"P = \frac{{{cnt}}}{{{N}}} = {ltx(ans)}")]
            data = {"kind": "divisible", "N": N, "a": a, "b": b}
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data=data, answer_format="fraction",
                           hint1="ჯერ დათვალე ყველა თანაბრად შესაძლო შედეგი, შემდეგ — ხელსაყრელი.",
                           hint2="კლასიკური ალბათობა:", hint2_latex=r"P(A) = \frac{m}{n},\qquad P(\bar A) = 1 - P(A)")

    def verify(self, p):
        d = p.data
        k = d["kind"]

        def prob(space, event):
            space = list(space)
            return Fraction(sum(1 for w in space if event(w)), len(space))

        if k == "die":
            v = prob(range(1, 7), lambda w: w in d["good"])
        elif k == "dice-sum":
            v = prob(itertools.product(range(1, 7), repeat=2), lambda w: sum(w) == d["s"])
        elif k == "urn1":
            balls = ["r"] * d["balls"][0] + ["b"] * d["balls"][1] + ["g"] * d["balls"][2]
            v = prob(balls, lambda w: w == "r")
        elif k == "urn2":
            balls = ["r"] * d["r"] + ["b"] * d["b"]
            v = prob(itertools.permutations(range(len(balls)), 2), lambda w: all(balls[i] == "r" for i in w))
        elif k == "coins":
            v = prob(itertools.product("HT", repeat=d["n"]), lambda w: "H" in w)
        else:
            v = prob(range(1, d["N"] + 1), lambda w: w % d["a"] == 0 or w % d["b"] == 0)
        same(sp.Rational(v.numerator, v.denominator), sp.sympify(p.answer.value))


@register
class Statistics(Generator):
    id = "statistics"
    topic_id = "statistics"
    title_ka = "სტატისტიკა"
    skills = ("mean", "median", "mode", "range", "missing-value")
    formula_refs = ("arithmetic-mean", "median-mode-range")

    def build(self, rng, d):
        n = rng.randint(5, 9)
        data_ = [rng.randint(1, 30) for _ in range(n)]
        shown = "; ".join(map(str, data_))
        srt = sorted(data_)
        if d == 1:
            ans = Fraction(sum(data_), n)
            prompt = f"იპოვე რიცხვების საშუალო არითმეტიკული: {shown}."
            steps = [St("ჯამი:", " + ".join(map(str, data_)) + f" = {sum(data_)}"),
                     St(f"გავყოთ რაოდენობაზე ({n}):", rf"\bar x = \frac{{{sum(data_)}}}{{{n}}} = {ltx(ans)}")]
            kind = "mean"
        elif d == 2:
            ans = Fraction(max(data_) - min(data_))
            prompt = f"იპოვე მონაცემების გაბნევის დიაპაზონი (უდიდესისა და უმცირესის სხვაობა): {shown}."
            steps = [St("უდიდესი და უმცირესი:", rf"\max = {max(data_)},\quad \min = {min(data_)}"),
                     St("დიაპაზონი:", rf"{max(data_)} - {min(data_)} = {ans}")]
            kind = "range"
        elif d == 3:
            med = statistics.median(data_)
            ans = Fraction(med).limit_denominator()
            prompt = f"იპოვე მედიანა: {shown}."
            mid = (f"შუა ელემენტი ({(n + 1) // 2}-ე)" if n % 2 else f"ორი შუა ელემენტის ({n // 2}-ე და {n // 2 + 1}-ე) საშუალო")
            steps = [St("დავალაგოთ ზრდადობით:", r";\ ".join(map(str, srt))),
                     St(f"n = {n} — {'კენტია' if n % 2 else 'ლუწია'}, მედიანა — {mid}:", ltx(ans))]
            kind = "median"
        elif d == 4:
            m = rng.randint(1, 30)
            data_ = data_[:n - 2] + [m, m, m]
            rng.shuffle(data_)
            if statistics.multimode(data_) != [m]:
                raise ValueError("retry")
            shown = "; ".join(map(str, data_))
            ans = Fraction(m)
            prompt = f"იპოვე მონაცემების მოდა (ყველაზე ხშირად შეხვედრილი მნიშვნელობა): {shown}."
            steps = [St("დავითვალოთ, რამდენჯერ გვხვდება თითოეული რიცხვი:", rf"{m}\ —\ {data_.count(m)}\text{{-ჯერ (ყველაზე ხშირად)}}")]
            kind = "mode"
        elif d == 5:
            mean = rng.randint(5, 25)
            missing = mean * (n + 1) - sum(data_)
            if not 1 <= missing <= 60:
                raise ValueError("retry")
            ans = Fraction(missing)
            prompt = f"რიცხვები {shown} და კიდევ ერთი რიცხვი x. ყველა {n + 1} რიცხვის საშუალო {mean}-ია. იპოვე x."
            steps = [St("საშუალოდან ჯამი:", rf"S = {mean}\cdot {n + 1} = {mean * (n + 1)}"),
                     St("ცნობილი რიცხვების ჯამი:", rf"{sum(data_)}"),
                     St("უცნობი რიცხვი — სხვაობა:", rf"x = {mean * (n + 1)} - {sum(data_)} = {missing}")]
            kind = "missing"
            data_ = data_ + [mean]          # last item = the stated mean
        else:
            n1, n2 = rng.randint(10, 30), rng.randint(10, 30)
            m1, m2 = rng.randint(60, 95), rng.randint(60, 95)
            ans = Fraction(n1 * m1 + n2 * m2, n1 + n2)
            prompt = (f"პირველ კლასში {n1} მოსწავლეა, ტესტის საშუალო ქულაა {m1}. მეორე კლასში {n2} მოსწავლეა, საშუალო — {m2}. "
                      "იპოვე ორივე კლასის საერთო საშუალო ქულა.")
            steps = [St("საშუალოები ვერ გავასაშუალოებთ პირდაპირ — კლასები სხვადასხვა ზომისაა. ჯამური ქულები:", rf"{n1}\cdot {m1} + {n2}\cdot {m2} = {n1 * m1 + n2 * m2}"),
                     St("გავყოთ მოსწავლეთა საერთო რაოდენობაზე:", rf"\frac{{{n1 * m1 + n2 * m2}}}{{{n1 + n2}}} = {ltx(ans)}")]
            kind = "weighted"
            data_ = [m1] * n1 + [m2] * n2
        return self.finish(prompt_ka=prompt, ans=ans, steps=steps, data={"kind": kind, "data": data_},
                           answer_format="number",
                           hint1="საშუალო — ჯამი/რაოდენობა; მედიანა — შუა მნიშვნელობა დალაგებულ რიგში; მოდა — ყველაზე ხშირი.",
                           hint2="ფორმულა:", hint2_latex=r"\bar x = \frac{x_1 + x_2 + \dots + x_n}{n}")

    def verify(self, p):
        d = p.data
        xs = d["data"]
        k = d["kind"]
        if k in ("mean", "weighted"):
            v = Fraction(statistics.fmean(xs)).limit_denominator(10**6)
        elif k == "missing":
            known, mean = xs[:-1], xs[-1]
            x = sp.Symbol("x")
            v = sp.solve(sp.Rational(1, len(known) + 1) * (sum(known) + x) - mean, x)[0]
            v = Fraction(int(v))
        elif k == "range":
            v = Fraction(max(xs) - min(xs))
        elif k == "median":
            v = Fraction(statistics.median(xs)).limit_denominator()
        else:
            v = Fraction(statistics.mode(xs))
        same(sp.Rational(v.numerator, v.denominator), sp.sympify(p.answer.value))
