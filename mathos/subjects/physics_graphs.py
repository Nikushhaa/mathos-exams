"""Physics stage f6: questions with a figure — reading graphs (x(t), v(t), F(x), p(h), x(t) of an oscillation, a wave,
T(Q), p–V, I(U), Φ(t)), circuit diagrams, a lens on a grid, a lever, a mirror and force vectors, plus the type of a gas
process from its graph. Generated deterministically (seed ``ph-graph:<gen>:<attempt>``), five options, a worked
explanation. The figures are drawn by ``physics_fig``; every number in a question is readable from the figure or the text.
"""

from __future__ import annotations

import math
import random
from typing import Callable

from mathos.subjects import physics_fig as pf
from mathos.subjects.english_vocab import Exercise
from mathos.subjects.geography_gen import num
from mathos.subjects.physics_calc import _opts, tex_numbers

Gen = Callable[[random.Random], tuple[str, str, list[str], str, str]]


def _ystep(top: float) -> float:
    for s in (0.1, 0.2, 0.25, 0.5, 1, 2, 4, 5, 10, 20, 25, 50, 100, 200, 250, 500):
        if top / s <= 8:
            return s
    return 1000


def _fit(values, top: float, max_ticks: int = 10) -> float | None:
    """The largest grid step on which every key value lies (so it can be read off), with at most ``max_ticks`` lines;
    None if there is none — the generators then pick other numbers."""
    for st in (500, 250, 200, 100, 50, 25, 20, 10, 5, 4, 2.5, 2, 1, 0.5, 0.25, 0.2, 0.1):
        if top / st <= max_ticks and all(abs(v / st - round(v / st)) < 1e-9 for v in values):
            return st
    return None


# ----------------------------------------------------------------- kinematics
def _xt_speed(r):
    times = r.choice([(0, 2, 4, 6), (0, 2, 6, 8), (0, 4, 6, 10), (0, 3, 6, 9), (0, 2, 5, 8)])
    while True:
        vs = [r.choice([0, 2, 4, 5, 10, -2, -5]) for _ in range(3)]
        xs = [r.choice([0, 10, 20])]
        for i, v in enumerate(vs):
            xs.append(xs[-1] + v * (times[i + 1] - times[i]))
        if min(xs) >= 0 and max(xs) <= 60 and sum(1 for v in vs if v) >= 2 and len(set(vs)) == 3 and _fit(xs, max(xs) + 5, 12):
            break
    k = r.choice([i for i, v in enumerate(vs) if v])
    t0, t1 = times[k], times[k + 1]
    dx = xs[k + 1] - xs[k]
    v = abs(vs[k])
    st = _fit(xs, max(xs) + 5, 12)
    p = pf.Plot(times[-1], max(xs) + st, 1, st, "t, წმ", "x, მ")
    fig = pf.graph("კოორდინატის დროზე დამოკიდებულების გრაფიკი", p, [list(zip(times, xs))])
    others = [abs(w) for i, w in enumerate(vs) if i != k and w and abs(w) != v]
    ans, wr = _opts(v, [abs(dx), *others, (t1 - t0) / abs(dx), xs[k + 1] / t1 if t1 else 1], "მ/წმ")
    return (f"ნახატზე გამოსახულია წრფივად მოძრავი სხეულის კოორდინატის დროზე დამოკიდებულების გრაფიკი. რისი ტოლია სხეულის სიჩქარის მოდული "
            f"{t0}-დან {t1} წამამდე შუალედში?", ans, wr,
            f"ამ შუალედში მოძრაობა თანაბარია: $v = \\dfrac{{|\\Delta x|}}{{\\Delta t}} = \\dfrac{{|{xs[k + 1]} - {xs[k]}|}}{{{t1} - {t0}}} = {num(v)}$ მ/წმ.", fig)


def _vt_accel(r):
    while True:
        v0, a, t = r.choice([0, 2, 4, 6, 10]), r.choice([0.5, 1, 2, 3, -1, -2]), r.choice([2, 4, 5, 6])
        v1 = v0 + a * t
        if 0 <= v1 <= 24 and v1 == int(v1) and _fit([v0, v1], max(v0, v1) + 1, 12):
            break
    st = _fit([v0, v1], max(v0, v1) + 1, 12)
    p = pf.Plot(t + 1, max(v0, v1) + st, 1, st, "t, წმ", "v, მ/წმ")
    fig = pf.graph("სიჩქარის დროზე დამოკიდებულების გრაფიკი", p, [[(0, v0), (t, v1), (t + 1, v1)]])
    ans, wr = _opts(abs(a), [v1 / t if v1 else v0 / t, (v1 + v0) / t, abs(v1 - v0), abs(v1 - v0) * t], "მ/წმ²")
    return (f"ნახატზე გამოსახულია სხეულის სიჩქარის დროზე დამოკიდებულების გრაფიკი. რისი ტოლია სხეულის აჩქარების მოდული პირველი {t} წამის განმავლობაში?",
            ans, wr, f"$a = \\dfrac{{v - v_0}}{{t}} = \\dfrac{{{num(v1)} - {num(v0)}}}{{{t}}} = {num(a)}$ მ/წმ², მოდული — ${num(abs(a))}$ მ/წმ².", fig)


def _vt_path(r):
    V, t1, t2, t3 = r.choice([4, 6, 8, 10, 12]), r.choice([2, 4]), r.choice([2, 3, 4, 6]), r.choice([2, 4])
    s = V * (t1 / 2 + t2 + t3 / 2)
    T = t1 + t2 + t3
    p = pf.Plot(T + 1, V + 2, 1, _ystep(V + 2), "t, წმ", "v, მ/წმ")
    fig = pf.graph("სიჩქარის დროზე დამოკიდებულების გრაფიკი", p, [[(0, 0), (t1, V), (t1 + t2, V), (T, 0)]])
    ans, wr = _opts(s, [V * T, V * t2, V * T / 2, V * (t1 + t2)], "მ")
    return ("ნახატზე გამოსახულია სხეულის სიჩქარის დროზე დამოკიდებულების გრაფიკი. რა მანძილი გაიარა სხეულმა მთელი მოძრაობის დროს?", ans, wr,
            f"გავლილი მანძილი გრაფიკის ქვეშ მოთავსებული ფიგურის (ტრაპეციის) ფართობია: $s = \\dfrac{{{V}\\cdot {t1}}}{{2}} + {V}\\cdot {t2} + "
            f"\\dfrac{{{V}\\cdot {t3}}}{{2}} = {num(s)}$ მ.", fig)


# ----------------------------------------------------------------- dynamics
def _force_resultant(r):
    case = r.choice(["perp", "perp2", "line"])
    scale, m = r.choice([1, 2, 4]), r.choice([1, 2, 4, 5])
    if case == "perp":
        vecs, F = [(3, 0, "F₁"), (0, 4, "F₂")], 5 * scale
        wrong_sum = 7 * scale
    elif case == "perp2":
        vecs, F = [(4, 0, "F₁"), (0, -3, "F₂")], 5 * scale
        wrong_sum = 7 * scale
    else:
        vecs, F = [(5, 0, "F₁"), (-2, 0, "F₂")], 3 * scale
        wrong_sum = 7 * scale
    fig = pf.vectors_figure(vecs, note=f"1 უჯრა = {scale} ნ")
    a = F / m
    ans, wr = _opts(a, [wrong_sum / m, F * m, F, wrong_sum], "მ/წმ²")
    how = ("ძალები ურთიერთმართობულია: $F = \\sqrt{F_1^2 + F_2^2}$" if case != "line" else "ძალები საწინააღმდეგოდაა მიმართული: $F = F_1 - F_2$")
    return (f"{m} კგ მასის სხეულზე მოქმედებს ნახატზე გამოსახული ორი ძალა (ბადის ერთი უჯრა {scale} ნ-ს შეესაბამება). რისი ტოლია სხეულის აჩქარება?",
            ans, wr, f"{how} $= {num(F)}$ ნ; ნიუტონის მეორე კანონით $a = \\dfrac{{F}}{{m}} = \\dfrac{{{num(F)}}}{{{m}}} = {num(a)}$ მ/წმ².", fig)


def _spring_fx(r):
    k = r.choice([50, 100, 200, 250, 400, 500])
    xmax = r.choice([4, 5, 8, 10])
    Fmax = k * xmax / 100
    if Fmax > 60 or not _fit([Fmax], Fmax, 10):
        k, xmax, Fmax = 200, 5, 10
    st = _fit([Fmax], Fmax, 10)
    p = pf.Plot(xmax + 1, Fmax + st, 1, st, "x, სმ", "F, ნ")
    fig = pf.graph("დრეკადობის ძალის წაგრძელებაზე დამოკიდებულების გრაფიკი", p, [[(0, 0), (xmax, Fmax)]])
    if r.random() < 0.5:
        ans, wr = _opts(k, [k / 100, Fmax * xmax, k * 10, Fmax], "ნ/მ")
        return ("ნახატზე გამოსახულია ზამბარის დრეკადობის ძალის მისი წაგრძელებაზე დამოკიდებულების გრაფიკი. რისი ტოლია ზამბარის სიხისტე?", ans, wr,
                f"ჰუკის კანონით $k = \\dfrac{{F}}{{x}} = \\dfrac{{{num(Fmax)}}}{{{num(xmax / 100)}}} = {num(k)}$ ნ/მ (სანტიმეტრები მეტრებში გადაიყვანე).", fig)
    E = k * (xmax / 100) ** 2 / 2
    ans, wr = _opts(E, [k * (xmax / 100) ** 2, Fmax * xmax / 100, Fmax * xmax / 2, E * 10000], "ჯ")
    return (f"ნახატზე გამოსახულია ზამბარის დრეკადობის ძალის წაგრძელებაზე დამოკიდებულების გრაფიკი. რისი ტოლია ზამბარის პოტენციური ენერგია, როცა "
            f"წაგრძელება {xmax} სმ-ია?", ans, wr,
            f"ენერგია გრაფიკის ქვეშ სამკუთხედის ფართობია: $E = \\dfrac{{Fx}}{{2}} = \\dfrac{{{num(Fmax)}\\cdot {num(xmax / 100)}}}{{2}} = {num(E)}$ ჯ.", fig)


# ----------------------------------------------------------------- conservation
def _fx_work(r):
    F0, x1, x2 = r.choice([2, 4, 5, 6, 10]), r.choice([2, 3, 4]), 0
    x2 = x1 + r.choice([2, 4])
    A = F0 * x1 + F0 * (x2 - x1) / 2
    p = pf.Plot(x2 + 1, F0 + _ystep(F0), 1, _ystep(F0), "x, მ", "F, ნ")
    fig = pf.graph("ძალის კოორდინატაზე დამოკიდებულების გრაფიკი", p, [[(0, F0), (x1, F0), (x2, 0)]])
    ans, wr = _opts(A, [F0 * x2, F0 * x1, F0 * x2 / 2, F0 * (x2 - x1)], "ჯ")
    return ("სხეულზე მოძრაობის მიმართულებით მოქმედი ძალის კოორდინატაზე დამოკიდებულება ნახატზეა გამოსახული. რა მუშაობას შეასრულებს ეს ძალა "
            f"0-დან {x2} მ-მდე გადაადგილებისას?", ans, wr,
            f"მუშაობა გრაფიკის ქვეშ ფართობია: $A = {F0}\\cdot {x1} + \\dfrac{{{F0}\\cdot {x2 - x1}}}{{2}} = {num(A)}$ ჯ.", fig)


# ----------------------------------------------------------------- statics, hydrostatics
def _lever(r):
    while True:
        n, m = 8, r.choice([1, 2, 3, 4, 6])
        pivot = r.choice([2, 3, 4, 5])
        a = r.choice([k for k in range(1, pivot + 1)])
        b = r.choice([k for k in range(1, n - pivot + 1)])
        F = m * 10 * a / b
        if F == int(F) and a != b:
            break
    fig = pf.lever_figure(n, pivot, pivot - a, pivot + b, f"{m} კგ", "F")
    ans, wr = _opts(F, [m * 10 * b / a, m * 10, m * a / b, m * 10 * (a + b) / b], "ნ")
    return (f"უწონო ბერკეტი თანაბარ დანაყოფებადაა დაყოფილი. მასზე ჩამოკიდებულია {m} კგ მასის ტვირთი (იხ. ნახ.). რა სიდიდის F ძალა უნდა მოედოს "
            "ნაჩვენებ წერტილში, რომ ბერკეტი წონასწორობაში იყოს? ($g = 10$ მ/წმ²)", ans, wr,
            f"მომენტების წესით $mg\\cdot {a} = F\\cdot {b}$ (მხრები დანაყოფებში): $F = \\dfrac{{{m}\\cdot 10\\cdot {a}}}{{{b}}} = {num(F)}$ ნ.", fig)


def _pressure_depth(r):
    while True:
        rho = r.choice([800, 1000, 1200, 1300, 1500])
        H = r.choice([2, 4, 5])
        pmax = rho * 10 * H / 1000
        st = _fit([pmax], pmax, 10)
        if st:
            break
    p = pf.Plot(H + 1, pmax + st, 1, st, "h, მ", "p, კპა")
    fig = pf.graph("სითხის წნევის სიღრმეზე დამოკიდებულების გრაფიკი", p, [[(0, 0), (H, pmax)]])
    ans, wr = _opts(rho, [rho * 10, rho / 10, pmax, 1000 if rho != 1000 else 800], "კგ/მ³")
    return ("ნახატზე გამოსახულია სითხის ჰიდროსტატიკური წნევის სიღრმეზე დამოკიდებულების გრაფიკი. რისი ტოლია სითხის სიმკვრივე? ($g = 10$ მ/წმ²)",
            ans, wr, f"$p = \\rho gh$, ამიტომ $\\rho = \\dfrac{{p}}{{gh}} = \\dfrac{{{num(pmax * 1000)}}}{{10\\cdot {H}}} = {num(rho)}$ კგ/მ³ (კპა პასკალებში გადაიყვანე).", fig)


# ----------------------------------------------------------------- oscillations and waves
def _xt_sine(r):
    A, T = r.choice([2, 3, 4, 5]), r.choice([0.2, 0.4, 2, 4])
    p = pf.Plot(2 * T, A + 1, T / 4, 1, "t, წმ", "x, სმ", ymin=-(A + 1))
    fig = p.svg("ჰარმონიული რხევის გრაფიკი", p.curve(lambda t: A * math.sin(2 * math.pi * t / T), 0, 2 * T))
    nu = 1 / T
    what = r.choice(["A", "T", "nu"])
    q = "ნახატზე გამოსახულია ჰარმონიულად მერხევი სხეულის კოორდინატის დროზე დამოკიდებულების გრაფიკი. "
    if what == "A":
        ans, wr = _opts(A, [2 * A, A / 2, T, A + 1], "სმ")
        return (q + "რისი ტოლია რხევის ამპლიტუდა?", ans, wr, f"ამპლიტუდა წონასწორობის მდებარეობიდან უდიდესი გადახრაა: $A = {A}$ სმ (და არა ${2 * A}$ სმ — ეს გაქანების სრული სიგანეა).", fig)
    if what == "T":
        ans, wr = _opts(T, [2 * T, T / 2, nu, 4 * T], "წმ")
        return (q + "რისი ტოლია რხევის პერიოდი?", ans, wr, f"პერიოდი ერთი სრული რხევის დროა — გრაფიკი თავს ${num(T)}$ წმ-ში იმეორებს: $T = {num(T)}$ წმ.", fig)
    ans, wr = _opts(nu, [T, 2 * nu, nu / 2, 4 * nu], "ჰც")
    return (q + "რისი ტოლია რხევის სიხშირე?", ans, wr, f"გრაფიკიდან $T = {num(T)}$ წმ, ამიტომ $\\nu = \\dfrac{{1}}{{T}} = {num(nu)}$ ჰც.", fig)


def _wave(r):
    lam, v = r.choice([0.5, 1, 2, 4]), r.choice([2, 4, 5, 10, 20])
    nu = v / lam
    p = pf.Plot(2 * lam, 3, lam / 4, 1, "x, მ", "y, სმ", ymin=-3)
    fig = p.svg("ტალღის სურათი დროის მოცემულ მომენტში", p.curve(lambda x: 2 * math.sin(2 * math.pi * x / lam), 0, 2 * lam))
    ans, wr = _opts(nu, [lam / v, v * lam, v / (2 * lam), 2 * v / lam], "ჰც")
    return (f"ნახატზე გამოსახულია ტალღის ფორმა დროის მოცემულ მომენტში. ტალღის გავრცელების სიჩქარეა {v} მ/წმ. რისი ტოლია რხევის სიხშირე?",
            ans, wr, f"გრაფიკიდან ტალღის სიგრძეა $\\lambda = {num(lam)}$ მ; $\\nu = \\dfrac{{v}}{{\\lambda}} = \\dfrac{{{v}}}{{{num(lam)}}} = {num(nu)}$ ჰც.", fig)


# ----------------------------------------------------------------- optics
def _reflection(r):
    a = r.choice([20, 25, 30, 35, 40, 50, 55, 60, 70])
    fig = pf.mirror_figure(a)
    if r.random() < 0.5:
        x = 90 - a
        ans, wr = _opts(x, [a, 2 * a, 180 - 2 * a, 90 + a], "°")
        return ("ბრტყელ სარკეზე სინათლის სხივი ეცემა ისე, როგორც ნახატზეა ნაჩვენები (კუთხე აღნიშნულია სხივსა და სარკის ზედაპირს შორის). რისი ტოლია არეკვლის კუთხე?",
                ans, wr, f"დაცემისა და არეკვლის კუთხეები მართობიდან აითვლება: დაცემის კუთხე $90^\\circ - {a}^\\circ = {x}^\\circ$, არეკვლის კუთხე მისი ტოლია — ${x}^\\circ$.", fig)
    x = 180 - 2 * a
    ans, wr = _opts(x, [2 * a, 90 - a, a, 180 - a], "°")
    return ("ბრტყელ სარკეზე სინათლის სხივი ეცემა ისე, როგორც ნახატზეა ნაჩვენები. რისი ტოლია კუთხე დაცემულ და არეკლილ სხივებს შორის?", ans, wr,
            f"დაცემის კუთხე $\\alpha = 90^\\circ - {a}^\\circ = {90 - a}^\\circ$; სხივებს შორის კუთხე $2\\alpha = {x}^\\circ$.", fig)


LENS_CASES = [(30, 30), (20, 20), (60, 30), (30, 60), (15, 30), (30, 15), (40, 40), (60, 20), (20, 60), (60, 60)]


def _lens(r):
    d, f = r.choice(LENS_CASES)
    F = d * f / (d + f)
    fig = pf.lens_figure(d // 5, f // 5)
    if r.random() < 0.6:
        ans, wr = _opts(F, [d + f, (d + f) / 2, abs(d - f) or 2 * F, d * f / abs(d - f) if d != f else 4 * F], "სმ")
        return ("ნახატზე გამოსახულია შემკრები ლინზა, საგანი და მისი ნამდვილი გამოსახულება (ოპტიკური ღერძის ერთი დანაყოფი 5 სმ-ია). რისი ტოლია ლინზის ფოკუსური მანძილი?",
                ans, wr, f"ნახაზიდან $d = {d}$ სმ, $f = {f}$ სმ. ლინზის ფორმულით $\\dfrac{{1}}{{F}} = \\dfrac{{1}}{{d}} + \\dfrac{{1}}{{f}}$: "
                f"$F = \\dfrac{{df}}{{d + f}} = \\dfrac{{{d}\\cdot {f}}}{{{d + f}}} = {num(F)}$ სმ.", fig)
    G = f / d
    ans, wr = _opts(G, [d / f, (f + d) / d, 1 if G != 1 else 3, G * 3], "")
    ans, wr = ans.strip(), [w.strip() for w in wr]
    return ("ნახატზე გამოსახულია შემკრები ლინზა, საგანი და მისი გამოსახულება (ოპტიკური ღერძის ერთი დანაყოფი 5 სმ-ია). რისი ტოლია ლინზის გადიდება?",
            ans, wr, f"$\\Gamma = \\dfrac{{f}}{{d}} = \\dfrac{{{f}}}{{{d}}} = {num(G)}$ — გამოსახულების სიმაღლე საგნისაზე ${num(G)}$-ჯერ {'დიდია' if G > 1 else 'პატარაა' if G < 1 else 'ტოლია'}.", fig)


# ----------------------------------------------------------------- thermal
def _heating(r):
    m = r.choice([0.2, 0.5, 1, 2])
    T0, Tm = r.choice([(20, 80), (0, 60), (10, 50)])
    Q1 = r.choice([10, 20, 30])
    L = r.choice([30, 40, 60, 80])
    Q2 = Q1 + L
    st = _fit([T0, Tm], Tm + 10, 10)
    p = pf.Plot(Q2 + 10, Tm + 2 * st, 10, st, "Q, კჯ", "t, °C")
    fig = pf.graph("ნივთიერების ტემპერატურის მიღებულ სითბოზე დამოკიდებულება", p, [[(0, T0), (Q1, Tm), (Q2, Tm), (Q2 + 10, Tm + st)]])
    q = f"ნახატზე გამოსახულია {num(m)} კგ მასის თავდაპირველად მყარი ნივთიერების ტემპერატურის მიღებულ სითბოს რაოდენობაზე დამოკიდებულება. "
    if r.random() < 0.5:
        lam = L * 1000 / m
        ans, wr = _opts(lam, [L * 1000 * m, Q2 * 1000 / m, L * 1000, lam / 1000], "ჯ/კგ")
        return (q + "რისი ტოლია ნივთიერების დნობის კუთრი სითბო?", ans, wr,
                f"დნობისას ტემპერატურა არ იცვლება (ჰორიზონტალური მონაკვეთი): $Q = {Q2} - {Q1} = {L}$ კჯ. $\\lambda = \\dfrac{{Q}}{{m}} = \\dfrac{{{num(L * 1000)}}}{{{num(m)}}} = {num(lam)}$ ჯ/კგ.", fig)
    c = Q1 * 1000 / (m * (Tm - T0))
    ans, wr = _opts(c, [Q1 * 1000 / (Tm - T0), Q1 * 1000 / m, Q1 * 1000 * m / (Tm - T0), c / 1000], "ჯ/(კგ·°C)")
    return (q + "რისი ტოლია ნივთიერების კუთრი სითბოტევადობა მყარ მდგომარეობაში?", ans, wr,
            f"პირველ მონაკვეთზე $Q = cm\\Delta t$: $c = \\dfrac{{Q}}{{m\\Delta t}} = \\dfrac{{{num(Q1 * 1000)}}}{{{num(m)}\\cdot {Tm - T0}}} = {num(c)}$ ჯ/(კგ·°C).", fig)


def _pv_work(r):
    p0, V1 = r.choice([100, 150, 200, 300, 400]), r.choice([1, 2, 3])
    V2 = V1 + r.choice([2, 3, 4, 5])
    A = p0 * (V2 - V1)
    pl = pf.Plot(V2 + 1, p0 + _ystep(p0) * 2, 1, _ystep(p0 * 1.6), "V, ლ", "p, კპა")
    fig = pf.graph("აირის წნევის მოცულობაზე დამოკიდებულება", pl, [[(V1, p0), (V2, p0)]], [("1", V1, p0), ("2", V2, p0)])
    ans, wr = _opts(A, [p0 * V2, p0 * (V1 + V2), A * 1000, A / 1000 if A >= 1000 else A * 100], "ჯ")
    return ("იდეალური აირი გადადის 1 მდგომარეობიდან 2 მდგომარეობაში ნახატზე გამოსახული პროცესით. რა მუშაობას ასრულებს აირი?", ans, wr,
            f"პროცესი იზობარულია: $A = p\\Delta V = {p0}\\cdot 10^3\\cdot ({V2} - {V1})\\cdot 10^{{-3}} = {num(A)}$ ჯ (კპა·ლ = ჯ).", fig)


PROCESSES = ["იზობარული გაფართოება", "იზობარული შეკუმშვა", "იზოქორული გათბობა", "იზოქორული გაცივება", "იზოთერმული გაფართოება", "იზოთერმული შეკუმშვა"]
PROCESS_CASES = [  # axes (x, y), points, answer index, why
    (("V", "p"), [(2, 3), (6, 3)], 0, "წნევა მუდმივია, მოცულობა იზრდება"),
    (("V", "p"), [(6, 3), (2, 3)], 1, "წნევა მუდმივია, მოცულობა მცირდება"),
    (("V", "p"), [(3, 2), (3, 6)], 2, "მოცულობა მუდმივია, წნევა იზრდება — $\\dfrac{p}{T} = \\text{const}$, ტემპერატურაც იზრდება"),
    (("V", "p"), [(3, 6), (3, 2)], 3, "მოცულობა მუდმივია, წნევა მცირდება — ტემპერატურაც მცირდება"),
    (("V", "p"), "hyper+", 4, "გრაფიკი ჰიპერბოლაა ($pV = \\text{const}$), მოცულობა იზრდება"),
    (("V", "p"), "hyper-", 5, "გრაფიკი ჰიპერბოლაა ($pV = \\text{const}$), მოცულობა მცირდება"),
    (("T", "V"), [(2, 2), (6, 6)], 0, "$V \\sim T$ (წრფე სათავეზე გადის) — წნევა მუდმივია, მოცულობა იზრდება"),
    (("T", "V"), [(6, 6), (2, 2)], 1, "$V \\sim T$ — წნევა მუდმივია, მოცულობა მცირდება"),
    (("T", "p"), [(2, 2), (6, 6)], 2, "$p \\sim T$ (წრფე სათავეზე გადის) — მოცულობა მუდმივია, ტემპერატურა იზრდება"),
    (("T", "p"), [(6, 6), (2, 2)], 3, "$p \\sim T$ — მოცულობა მუდმივია, ტემპერატურა მცირდება"),
    (("T", "V"), [(4, 2), (4, 6)], 4, "ტემპერატურა მუდმივია, მოცულობა იზრდება"),
    (("T", "p"), [(4, 6), (4, 2)], 4, "ტემპერატურა მუდმივია, წნევა მცირდება — ე.ი. მოცულობა იზრდება ($pV = \\text{const}$)"),
    (("T", "p"), [(4, 2), (4, 6)], 5, "ტემპერატურა მუდმივია, წნევა იზრდება — მოცულობა მცირდება"),
    (("T", "V"), [(2, 4), (6, 4)], 2, "მოცულობა მუდმივია, ტემპერატურა იზრდება"),
    (("T", "p"), [(2, 4), (6, 4)], 0, "წნევა მუდმივია, ტემპერატურა იზრდება — მოცულობაც იზრდება"),
]


def _process_type(r):
    (xa, ya), pts, k, why = r.choice(PROCESS_CASES)
    p = pf.Plot(8, 8, 1, 1, xa, ya, xticks=[], yticks=[])
    body: list[str] = []
    if isinstance(pts, str):
        f = lambda v: 12 / v  # noqa: E731
        xs = (2, 6) if pts == "hyper+" else (6, 2)
        body += p.curve(f, 1.6, 7.2, pf.ACCENT)
        ends = [(xs[0], f(xs[0])), (xs[1], f(xs[1]))]
    else:
        ends = pts
        if xa == "T" and (pts[0][0] / pts[0][1] == pts[1][0] / pts[1][1]):
            body.append(pf.line(*p.P(0, 0), *p.P(*pts[0] if pts[0][0] < pts[1][0] else pts[1]), pf.MUTED, 1.2, "5 4"))
        body += p.polyline(pts, pf.ACCENT, 2.4, dots=False)
    (x1, y1), (x2, y2) = ends
    P1, P2 = p.P(x1, y1), p.P(x2, y2)
    mx, my = p.P(x1 + (x2 - x1) * 0.62, y1 + (y2 - y1) * 0.62) if not isinstance(pts, str) else p.P(*((4, 3) if pts == "hyper+" else (3, 4)))
    bx, by = p.P(x1 + (x2 - x1) * 0.45, y1 + (y2 - y1) * 0.45) if not isinstance(pts, str) else p.P(*((3.6, 12 / 3.6) if pts == "hyper+" else (3.4, 12 / 3.4)))
    if isinstance(pts, str):
        bx, by = p.P(3.4 if pts == "hyper+" else 4.4, 12 / (3.4 if pts == "hyper+" else 4.4))
        mx, my = p.P(3.9 if pts == "hyper+" else 3.9, 12 / 3.9)
    body.append(pf.arrow(bx, by, mx, my, pf.ACCENT, 2.4, 11))
    body += [f'<circle cx="{P1[0]:.1f}" cy="{P1[1]:.1f}" r="4" fill="{pf.INK}"/>', f'<circle cx="{P2[0]:.1f}" cy="{P2[1]:.1f}" r="4" fill="{pf.INK}"/>',
             pf.text(P1[0] + 8, P1[1] - 8, "1", 14, pf.INK, "start", "700"), pf.text(P2[0] + 8, P2[1] - 8, "2", 14, pf.INK, "start", "700"),
             pf.text(p.l - 8, p.b + 16, "0", 12, pf.MUTED, "end")]
    fig = p.svg("აირის პროცესის გრაფიკი", body)
    others = [x for i, x in enumerate(PROCESSES) if i != k]
    r.shuffle(others)
    return ("მუდმივი მასის იდეალური აირის მდგომარეობა იცვლება 1 → 2 ნახატზე გამოსახული გრაფიკის მიხედვით. რომელი პროცესია ეს?",
            PROCESSES[k], others[:4], f"{why}: ეს {PROCESSES[k]}ა.", fig)


# ----------------------------------------------------------------- electric
def _iu(r):
    R, Umax = r.choice([(2, 4), (2, 8), (4, 8), (4, 12), (5, 10), (5, 20), (10, 20), (10, 40), (20, 40), (25, 50), (20, 10), (40, 20)])
    Imax = Umax / R
    xs = _ystep(Umax)
    p = pf.Plot(Umax + xs, Imax + _ystep(Imax), xs, _ystep(Imax), "U, ვ", "I, ა")
    fig = pf.graph("გამტარში დენის ძალის ძაბვაზე დამოკიდებულება", p, [[(0, 0), (Umax, Imax)]])
    if r.random() < 0.6:
        ans, wr = _opts(R, [Imax / Umax, Umax * Imax, R * 2, Umax], "ომი")
        return ("ნახატზე გამოსახულია გამტარში დენის ძალის ძაბვაზე დამოკიდებულების გრაფიკი. რისი ტოლია გამტარის წინაღობა?", ans, wr,
                f"ომის კანონით $R = \\dfrac{{U}}{{I}} = \\dfrac{{{Umax}}}{{{num(Imax)}}} = {num(R)}$ ომი.", fig)
    P = Umax * Imax
    ans, wr = _opts(P, [Umax / Imax, P / 2, Imax * Imax, Umax * Umax], "ვტ")
    return (f"ნახატზე გამოსახულია გამტარში დენის ძალის ძაბვაზე დამოკიდებულების გრაფიკი. რა სიმძლავრე გამოიყოფა გამტარში {Umax} ვ ძაბვისას?", ans, wr,
            f"გრაფიკიდან $I = {num(Imax)}$ ა; $P = UI = {Umax}\\cdot {num(Imax)} = {num(P)}$ ვტ.", fig)


PARALLEL = [(2, 2), (3, 6), (4, 4), (6, 12), (10, 10), (12, 4), (6, 3), (20, 30), (10, 40)]


def _circuit_total(r):
    R1 = r.choice([1, 2, 3, 4, 5, 10])
    R2, R3 = r.choice(PARALLEL)
    Rp = R2 * R3 / (R2 + R3)
    R = R1 + Rp
    fig = pf.circuit_series_parallel(f"{R1} ომი", f"{R2} ომი", f"{R3} ომი")
    ans, wr = _opts(R, [R1 + R2 + R3, R2 + R3, Rp, (R1 + R2 + R3) / 3 if (R1 + R2 + R3) % 3 == 0 else R1 + R2], "ომი")
    return ("რისი ტოლია ნახატზე გამოსახული წრედის AB უბნის სრული წინაღობა?", ans, wr,
            f"პარალელური ნაწილი: $\\dfrac{{{R2}\\cdot {R3}}}{{{R2} + {R3}}} = {num(Rp)}$ ომი; მას მიმდევრობით უერთდება ${R1}$ ომი: $R = {R1} + {num(Rp)} = {num(R)}$ ომი.", fig)


def _ammeter(r):
    U = r.choice([6, 12, 24, 30])
    R1, R2 = r.choice([(2, 3), (3, 6), (4, 12), (6, 6), (2, 6), (3, 2), (6, 4)])
    where = r.choice([0, 2, 2])
    fig = pf.circuit_two_branches(f"{R1} ომი", f"{R2} ომი", f"{U} ვ", where)
    I1, I2 = U / R1, U / R2
    I = I1 + I2 if where == 0 else I2  # noqa: E741 — physics symbol
    if I != round(I, 2):
        return _ammeter(r)
    ans, wr = _opts(I, [I1 if where == 2 else I2, U / (R1 + R2), (I1 + I2) if where == 2 else I1, U * R2 / (R1 + R2)], "ა")
    how = (f"ორივე შტოზე ძაბვა ${U}$ ვ-ია: $I_1 = {num(I1)}$ ა, $I_2 = {num(I2)}$ ა; ამპერმეტრი საერთო სადენშია: $I = {num(I)}$ ა."
           if where == 0 else f"შტოებზე ძაბვა წყაროს ძაბვის ტოლია; ამპერმეტრი {R2} ომიან შტოშია: $I = \\dfrac{{U}}{{R}} = \\dfrac{{{U}}}{{{R2}}} = {num(I)}$ ა.")
    return ("რას აჩვენებს ამპერმეტრი ნახატზე გამოსახულ წრედში? წყარო იდეალურია, ამპერმეტრი — იდეალური.", ans, wr, how, fig)


def _voltmeter(r):
    U = r.choice([12, 24, 18, 30])
    rs = r.choice([(2, 4), (1, 2, 3), (2, 2, 2), (4, 8), (1, 5), (3, 3)])
    k = r.choice(range(len(rs)))
    I = U / sum(rs)  # noqa: E741 — physics symbol
    Uk = I * rs[k]
    if Uk != round(Uk, 2):
        return _voltmeter(r)
    fig = pf.circuit_series([f"{x} ომი" for x in rs], f"{U} ვ", k)
    ans, wr = _opts(Uk, [U, U / len(rs), U - Uk, I], "ვ")
    return ("რას აჩვენებს ვოლტმეტრი ნახატზე გამოსახულ წრედში? წყარო იდეალურია.", ans, wr,
            f"მიმდევრობით შეერთებისას $R = {' + '.join(map(str, rs))} = {sum(rs)}$ ომი, $I = \\dfrac{{U}}{{R}} = {num(I)}$ ა; "
            f"ვოლტმეტრი აჩვენებს $U = IR = {num(I)}\\cdot {rs[k]} = {num(Uk)}$ ვ.", fig)


# ----------------------------------------------------------------- magnetic
def _flux(r):
    N, F1, F2, t = r.choice([10, 20, 50, 100]), r.choice([0, 20]), r.choice([60, 80, 100]), r.choice([2, 4, 5])
    if r.random() < 0.4:
        F1, F2 = F2, F1
    eps = N * abs(F2 - F1) / 1000 / t
    top = max(F1, F2)
    p = pf.Plot(t + 1, top + 20, 1, 20, "t, წმ", "Φ, მვბ")
    fig = pf.graph("მაგნიტური ნაკადის დროზე დამოკიდებულება", p, [[(0, F1), (t, F2), (t + 1, F2)]])
    ans, wr = _opts(eps, [abs(F2 - F1) / 1000 / t, N * abs(F2 - F1) / 1000 * t, N * F2 / 1000 / t, eps * 1000], "ვ")
    return (f"{N} ხვიისგან შემდგარ კოჭას კვეთს მაგნიტური ნაკადი, რომლის დროზე დამოკიდებულება ნახატზეა გამოსახული (Φ — ერთი ხვიის ნაკადი). "
            f"რისი ტოლია კოჭაში ინდუქციის ემ ძალის მოდული პირველი {t} წამის განმავლობაში?", ans, wr,
            f"$|\\mathcal{{E}}| = N\\dfrac{{|\\Delta \\Phi|}}{{\\Delta t}} = {N}\\cdot \\dfrac{{{num(abs(F2 - F1) / 1000)}}}{{{t}}} = {num(eps)}$ ვ (მვბ ვებერებში გადაიყვანე).", fig)


GRAPHS: dict[str, tuple[str, Gen, int]] = {
    "xt_speed": ("kinematics", _xt_speed, 6), "vt_accel": ("kinematics", _vt_accel, 6), "vt_path": ("kinematics", _vt_path, 6),
    "forces": ("dynamics", _force_resultant, 6), "spring": ("dynamics", _spring_fx, 6),
    "fx_work": ("conservation", _fx_work, 6),
    "lever": ("statics", _lever, 6), "pressure": ("hydrostatics", _pressure_depth, 6),
    "xt_sine": ("oscillations", _xt_sine, 6), "wave": ("oscillations", _wave, 6),
    "mirror": ("optics", _reflection, 6), "lens": ("optics", _lens, 6),
    "heating": ("thermal", _heating, 6), "pv_work": ("thermal", _pv_work, 5), "process": ("thermal", _process_type, 8),
    "iu": ("electric", _iu, 6), "circuit": ("electric", _circuit_total, 6), "ammeter": ("electric", _ammeter, 5), "voltmeter": ("electric", _voltmeter, 5),
    "flux": ("magnetic", _flux, 6),
}


def build_graphs() -> dict[str, Exercise]:
    out: dict[str, Exercise] = {}
    for gid, (topic, gen, n) in GRAPHS.items():
        seen: set[str] = set()
        k = attempt = 0
        while k < n and attempt < 300:
            attempt += 1
            q, ans, wrong, explain, fig = gen(random.Random(f"ph-graph:{gid}:{attempt}"))
            key = q + fig
            if key in seen or len({ans, *wrong}) != 5:
                continue
            seen.add(key)
            k += 1
            eid = f"graph:{gid}:{k}"
            deg = lambda x: x.replace(" °", "°")  # noqa: E731
            out[eid] = Exercise(id=eid, topic=topic, q_en="", q_ka=tex_numbers(q), answer=deg(tex_numbers(ans)),
                                wrong=tuple(deg(tex_numbers(w)) for w in wrong), explain_ka=tex_numbers(explain), kind="graph", figure=fig)
    return out
