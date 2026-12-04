"""Physics calculation problems (stage f5), generated deterministically: one or two steps, five options (as in tasks
1–35) and a worked solution with the formula, the substitution and the result. g = 10 m/s² where needed (the problem
says so). Numbers are chosen so that results are exact. Wrong options are typical mistakes: a forgotten square, a
missing ½, a unit not converted, the wrong combination of resistors…
"""

from __future__ import annotations

import math
import random
import re
from typing import Callable

from mathos.subjects.english_vocab import Exercise
from mathos.subjects.geography_gen import num

Gen = Callable[[random.Random], tuple[str, str, list[str], str]]


def _u(x: float, unit: str) -> str:
    return f"{num(x)} {unit}"


def _opts(answer: float, wrong: list[float], unit: str) -> tuple[str, list[str]]:
    a = _u(answer, unit)
    out: list[str] = []
    for w in wrong + [answer * 2, answer / 2, answer * 10, answer * 3, answer + 1, answer * 4]:
        s = _u(w, unit)
        if s != a and s not in out and w > 0:
            out.append(s)
        if len(out) == 4:
            break
    return a, out


# ----------------------------------------------------------------- kinematics
def _accel_distance(r):
    a, t = r.choice([1, 2, 3, 4, 0.5]), r.choice([2, 4, 5, 6, 10])
    s = a * t * t / 2
    ans, wr = _opts(s, [a * t, a * t * t, a * t / 2], "მ")
    return (f"სხეული უძრაობიდან {num(a)} მ/წმ² აჩქარებით იწყებს მოძრაობას. რა მანძილს გაივლის {t} წამში?", ans, wr,
            f"$s = \\dfrac{{at^2}}{{2}} = \\dfrac{{{num(a)}\\cdot {t}^2}}{{2}} = {num(s)}$ მ.")


def _braking(r):
    v0, a = r.choice([10, 20, 30, 15]), r.choice([2, 5, 2.5])
    s = v0 * v0 / (2 * a)
    ans, wr = _opts(s, [v0 * v0 / a, v0 / a, v0 * a], "მ")
    return (f"ავტომობილი {v0} მ/წმ სიჩქარით მოძრაობდა და დაიწყო თანაბარშენელებული მოძრაობა {num(a)} მ/წმ² აჩქარებით. "
            "რა მანძილს გაივლის გაჩერებამდე?", ans, wr,
            f"$v^2 - v_0^2 = -2as$, $v = 0$: $s = \\dfrac{{v_0^2}}{{2a}} = \\dfrac{{{v0}^2}}{{2\\cdot {num(a)}}} = {num(s)}$ მ.")


def _free_fall(r):
    t = r.choice([1, 2, 3, 4])
    h = 10 * t * t / 2
    ans, wr = _opts(h, [10 * t * t, 10 * t, 5 * t], "მ")
    return (f"სხეული უსაწყისო სიჩქარით ვარდება და მიწამდე {t} წამში აღწევს. რა სიმაღლიდან ჩამოვარდა? ($g = 10$ მ/წმ², ჰაერის წინააღმდეგობის გარეშე)",
            ans, wr, f"$h = \\dfrac{{gt^2}}{{2}} = \\dfrac{{10\\cdot {t}^2}}{{2}} = {num(h)}$ მ.")


def _centripetal(r):
    v, R = r.choice([2, 4, 6, 10]), r.choice([1, 2, 4, 5])
    a = v * v / R
    ans, wr = _opts(a, [v / R, v * v * R, v * R], "მ/წმ²")
    return (f"სხეული {R} მ რადიუსის წრეწირზე {v} მ/წმ სიჩქარით თანაბრად მოძრაობს. რისი ტოლია ცენტრისკენული აჩქარება?", ans, wr,
            f"$a_{{\\text{{ც}}}} = \\dfrac{{v^2}}{{R}} = \\dfrac{{{v}^2}}{{{R}}} = {num(a)}$ მ/წმ².")


# ----------------------------------------------------------------- dynamics
def _friction_accel(r):
    m, F, mu = r.choice([2, 4, 5, 10]), r.choice([20, 30, 40, 50]), r.choice([0.1, 0.2, 0.3])
    a = (F - mu * m * 10) / m
    if a <= 0:
        mu = 0.1
        a = (F - mu * m * 10) / m
    ans, wr = _opts(a, [F / m, (F + mu * m * 10) / m, (F - mu * m) / m], "მ/წმ²")
    return (f"{m} კგ მასის ძელაკს ჰორიზონტალურ ზედაპირზე {F} ნ ჰორიზონტალური ძალით ეწევიან; ხახუნის კოეფიციენტია {num(mu)}. "
            "რისი ტოლია ძელაკის აჩქარება? ($g = 10$ მ/წმ²)", ans, wr,
            f"ხახუნის ძალა $F_{{\\text{{ხ}}}} = \\mu mg = {num(mu)}\\cdot {m}\\cdot 10 = {num(mu * m * 10)}$ ნ; "
            f"$a = \\dfrac{{F - F_{{\\text{{ხ}}}}}}{{m}} = \\dfrac{{{F} - {num(mu * m * 10)}}}{{{m}}} = {num(a)}$ მ/წმ².")


def _hooke(r):
    k, x_cm = r.choice([100, 200, 250, 400, 500]), r.choice([2, 4, 5, 10])
    F = k * x_cm / 100
    ans, wr = _opts(F, [k * x_cm, k / x_cm, k * x_cm / 10], "ნ")
    return (f"{k} ნ/მ სიხისტის ზამბარა {x_cm} სმ-ით გაჭიმეს. რისი ტოლია დრეკადობის ძალა?", ans, wr,
            f"$F = kx = {k}\\cdot {num(x_cm / 100)} = {num(F)}$ ნ (სანტიმეტრები მეტრებში: {x_cm} სმ = {num(x_cm / 100)} მ).")


def _lift(r):
    m, a = r.choice([40, 50, 60, 70]), r.choice([1, 2, 3])
    down = r.random() < 0.5
    P = m * (10 - a) if down else m * (10 + a)
    ans, wr = _opts(P, [m * (10 + a) if down else m * (10 - a), m * 10, m * a], "ნ")
    return (f"ლიფტი {'ქვევით' if down else 'ზევით'} მოძრაობს {a} მ/წმ² აჩქარებით. რისი ტოლია მასში მდგარი {m} კგ მასის ადამიანის წონა? ($g = 10$ მ/წმ²)",
            ans, wr, f"აჩქარება {'ქვევითაა' if down else 'ზევითაა'} მიმართული: $P = m(g {'-' if down else '+'} a) = {m}\\cdot {10 - a if down else 10 + a} = {num(P)}$ ნ.")


# ----------------------------------------------------------------- conservation
def _inelastic(r):
    m1, v1, m2 = r.choice([1, 2, 3, 4]), r.choice([4, 6, 8, 10]), r.choice([1, 2, 3, 4])
    v = m1 * v1 / (m1 + m2)
    ans, wr = _opts(v, [m1 * v1 / m2, v1 / 2, v1 * m2 / (m1 + m2)], "მ/წმ")
    return (f"{m1} კგ მასის ურიკა {v1} მ/წმ სიჩქარით ეჯახება უძრავ {m2} კგ მასის ურიკას და ერთად აგრძელებენ მოძრაობას. რა სიჩქარით?", ans, wr,
            f"იმპულსის მუდმივობით $m_1 v_1 = (m_1 + m_2)v$: $v = \\dfrac{{{m1}\\cdot {v1}}}{{{m1} + {m2}}} = {num(v)}$ მ/წმ.")


def _drop_speed(r):
    h = r.choice([5, 20, 45, 80, 1.8, 3.2])
    v = math.sqrt(20 * h)
    ans, wr = _opts(v, [20 * h, 10 * h, math.sqrt(10 * h)], "მ/წმ")
    return (f"სხეული {num(h)} მ სიმაღლიდან უსაწყისო სიჩქარით ვარდება. რა სიჩქარით დაეცემა მიწას? ($g = 10$ მ/წმ², ჰაერის წინააღმდეგობის გარეშე)",
            ans, wr, f"ენერგიის მუდმივობით $mgh = \\dfrac{{mv^2}}{{2}}$: $v = \\sqrt{{2gh}} = \\sqrt{{2\\cdot 10\\cdot {num(h)}}} = {num(v)}$ მ/წმ.")


def _kinetic(r):
    m, v = r.choice([2, 4, 0.5, 10, 1000]), r.choice([2, 3, 4, 10, 20])
    E = m * v * v / 2
    ans, wr = _opts(E, [m * v * v, m * v, m * v / 2], "ჯ")
    return (f"{num(m)} კგ მასის სხეული {v} მ/წმ სიჩქარით მოძრაობს. რისი ტოლია მისი კინეტიკური ენერგია?", ans, wr,
            f"$E_k = \\dfrac{{mv^2}}{{2}} = \\dfrac{{{num(m)}\\cdot {v}^2}}{{2}} = {num(E)}$ ჯ.")


def _power(r):
    m, h, t = r.choice([50, 100, 200, 500]), r.choice([5, 10, 12, 20]), r.choice([10, 20, 25, 50])
    N = m * 10 * h / t
    ans, wr = _opts(N, [m * h / t, m * 10 * h, m * 10 * h * t], "ვტ")
    return (f"ამწემ {m} კგ მასის ტვირთი {h} მ სიმაღლეზე {t} წამში თანაბრად აწია. რისი ტოლია ამწის სიმძლავრე? ($g = 10$ მ/წმ²)", ans, wr,
            f"$A = mgh = {m}\\cdot 10\\cdot {h} = {num(m * 10 * h)}$ ჯ; $N = \\dfrac{{A}}{{t}} = \\dfrac{{{num(m * 10 * h)}}}{{{t}}} = {num(N)}$ ვტ.")


# ----------------------------------------------------------------- statics, hydrostatics
def _lever(r):
    F1, l1, l2 = r.choice([10, 20, 30, 60]), r.choice([10, 20, 30, 40]), r.choice([60, 80, 120])
    F2 = F1 * l1 / l2
    ans, wr = _opts(F2, [F1 * l2 / l1, F1, F1 * l1 * l2 / 100], "ნ")
    return (f"ბერკეტის {l1} სმ სიგრძის მხარზე {F1} ნ ძალა მოქმედებს. რა ძალა უნდა მოედოს {l2} სმ სიგრძის მხარს წონასწორობისთვის?", ans, wr,
            f"$F_1 l_1 = F_2 l_2$: $F_2 = \\dfrac{{{F1}\\cdot {l1}}}{{{l2}}} = {num(F2)}$ ნ.")


def _pressure_depth(r):
    h, rho = r.choice([2, 5, 10, 20, 50]), r.choice([1000, 800, 1000])
    p = rho * 10 * h
    liquid = "წყლის" if rho == 1000 else "ნავთის"
    ans, wr = _opts(p / 1000, [rho * h / 1000, rho * 10 * h / 100, rho * 10 * h / 10000], "კპა")
    return (f"რისი ტოლია {liquid} წნევა {h} მ სიღრმეზე (ატმოსფერული წნევის გარეშე)? (სიმკვრივე {rho} კგ/მ³, $g = 10$ მ/წმ²)", ans, wr,
            f"$p = \\rho g h = {rho}\\cdot 10\\cdot {h} = {num(p)}$ პა $= {num(p / 1000)}$ კპა.")


def _archimedes(r):
    V_dm3, rho = r.choice([1, 2, 5, 10, 0.5]), r.choice([1000, 800])
    F = rho * 10 * V_dm3 / 1000
    liquid = "წყალში" if rho == 1000 else "სპირტში"
    ans, wr = _opts(F, [rho * 10 * V_dm3, rho * V_dm3 / 1000, F * 10], "ნ")
    return (f"{num(V_dm3)} დმ³ მოცულობის სხეული მთლიანად ჩაძირულია {liquid} (სიმკვრივე {rho} კგ/მ³). რისი ტოლია ამომგდები ძალა? ($g = 10$ მ/წმ²)", ans, wr,
            f"$V = {num(V_dm3)}$ დმ³ $= {num(V_dm3 / 1000)}$ მ³; $F_A = \\rho g V = {rho}\\cdot 10\\cdot {num(V_dm3 / 1000)} = {num(F)}$ ნ.")


# ----------------------------------------------------------------- oscillations, optics
def _wavelength(r):
    v, nu = r.choice([340, 1500, 330, 5000]), r.choice([170, 500, 100, 1000, 250])
    lam = v / nu
    ans, wr = _opts(lam, [v * nu, nu / v * 1000, v / nu * 2], "მ")
    return (f"ტალღა {v} მ/წმ სიჩქარით ვრცელდება, მისი სიხშირეა {nu} ჰც. რისი ტოლია ტალღის სიგრძე?", ans, wr,
            f"$\\lambda = \\dfrac{{v}}{{\\nu}} = \\dfrac{{{v}}}{{{nu}}} = {num(lam)}$ მ.")


def _spring_period(r):
    m, k = r.choice([0.1, 0.4, 0.9, 1.6]), r.choice([10, 40, 90, 160])
    T = 2 * math.sqrt(m / k)            # in units of π
    ans = f"${num(T)}\\pi$ წმ"
    wrong = [f"${num(x)}\\pi$ წმ" for x in (math.sqrt(m / k), 2 * m / k, 2 * math.sqrt(k / m), 4 * math.sqrt(m / k))]
    wrong = [w for w in dict.fromkeys(wrong) if w != ans][:4]
    while len(wrong) < 4:
        wrong.append(f"${num(T * (len(wrong) + 3))}\\pi$ წმ")
    return (f"{num(m)} კგ მასის სხეული {k} ნ/მ სიხისტის ზამბარაზე ირხევა. რისი ტოლია რხევის პერიოდი?", ans, wrong,
            f"$T = 2\\pi\\sqrt{{\\dfrac{{m}}{{k}}}} = 2\\pi\\sqrt{{\\dfrac{{{num(m)}}}{{{k}}}}} = {num(T)}\\pi$ წმ.")


def _lens(r):
    F, d = r.choice([(10, 15), (10, 30), (20, 30), (20, 60), (5, 10), (15, 20)])
    f = F * d / (d - F)
    ans, wr = _opts(f, [F * d / (d + F), d - F, d + F], "სმ")
    return (f"საგანი შემკრები ლინზიდან {d} სმ-ზეა, ლინზის ფოკუსური მანძილია {F} სმ. რა მანძილზე მიიღება გამოსახულება?", ans, wr,
            f"$\\dfrac{{1}}{{f}} = \\dfrac{{1}}{{F}} - \\dfrac{{1}}{{d}} = \\dfrac{{1}}{{{F}}} - \\dfrac{{1}}{{{d}}}$, $f = \\dfrac{{Fd}}{{d - F}} = {num(f)}$ სმ.")


def _optical_power(r):
    F_cm = r.choice([10, 20, 25, 50, 40])
    D = 100 / F_cm
    ans, wr = _opts(D, [F_cm, 1 / F_cm, F_cm / 100], "დპტრ")
    return (f"შემკრები ლინზის ფოკუსური მანძილია {F_cm} სმ. რისი ტოლია მისი ოპტიკური ძალა?", ans, wr,
            f"$D = \\dfrac{{1}}{{F}} = \\dfrac{{1}}{{{num(F_cm / 100)}\\text{{ მ}}}} = {num(D)}$ დპტრ (ფოკუსური მანძილი მეტრებში უნდა იყოს).")


# ----------------------------------------------------------------- thermal
def _heat(r):
    m, dt, (c, what) = r.choice([0.5, 1, 2, 5]), r.choice([10, 20, 40, 50]), r.choice([(4200, "წყლის"), (460, "რკინის"), (900, "ალუმინის")])
    Q = c * m * dt
    ans, wr = _opts(Q / 1000, [c * dt / 1000, c * m / 1000, Q], "კჯ")
    return (f"რამდენი სითბოა საჭირო {num(m)} კგ {what} {dt} °C-ით გასათბობად? (კუთრი სითბოტევადობა {c} ჯ/(კგ·°C))", ans, wr,
            f"$Q = cm\\Delta t = {c}\\cdot {num(m)}\\cdot {dt} = {num(Q)}$ ჯ $= {num(Q / 1000)}$ კჯ.")


def _first_law(r):
    Q, A = r.choice([300, 500, 800, 1000]), r.choice([100, 200, 300])
    dU = Q - A
    ans, wr = _opts(dU, [Q + A, A, Q], "ჯ")
    return (f"იდეალურ აირს {Q} ჯ სითბო გადასცეს, აირმა {A} ჯ მუშაობა შეასრულა. რამდენით გაიზარდა მისი შინაგანი ენერგია?", ans, wr,
            f"თერმოდინამიკის I კანონით $Q = \\Delta U + A$: $\\Delta U = {Q} - {A} = {dU}$ ჯ.")


def _gas_law(r):
    p1, T1, k = r.choice([100, 200, 150]), r.choice([300, 250, 400]), r.choice([2, 3, 4])
    p2 = p1 * k
    ans, wr = _opts(T1 * k, [T1 / k, T1 * k + 273, T1 + k], "K")
    return (f"მუდმივი მოცულობის ჭურჭელში მოთავსებული აირის წნევა {p1} კპა-დან {p2} კპა-მდე გაიზარდა. საწყისი ტემპერატურა იყო {T1} K. რისი ტოლია საბოლოო ტემპერატურა?",
            ans, wr, f"იზოქორული პროცესი: $\\dfrac{{p_1}}{{T_1}} = \\dfrac{{p_2}}{{T_2}}$, $T_2 = T_1\\dfrac{{p_2}}{{p_1}} = {T1}\\cdot {k} = {T1 * k}$ K.")


def _isobaric_work(r):
    p, V1, V2 = r.choice([100, 200, 300]), r.choice([1, 2, 3]), r.choice([4, 5, 6])
    A = p * 1000 * (V2 - V1) / 1000
    ans, wr = _opts(A, [p * V2, p * (V1 + V2), p * (V2 - V1) / 1000], "კჯ")
    return (f"აირი {p} კპა მუდმივი წნევისას გაფართოვდა {V1} მ³-დან {V2} მ³-მდე. რა მუშაობა შეასრულა აირმა?", ans, wr,
            f"$A = p\\Delta V = {num(p * 1000)}\\cdot ({V2} - {V1}) = {num(A * 1000)}$ ჯ $= {num(A)}$ კჯ.")


# ----------------------------------------------------------------- electric, magnetic
def _ohm(r):
    U, R = r.choice([6, 12, 24, 220, 9]), r.choice([2, 3, 4, 6, 10])
    I = U / R  # noqa: E741 — physics symbol
    ans, wr = _opts(I, [U * R, R / U, U + R], "ა")
    return (f"{R} ომი წინაღობის რეზისტორზე ძაბვაა {U} ვ. რისი ტოლია დენის ძალა?", ans, wr, f"ომის კანონით $I = \\dfrac{{U}}{{R}} = \\dfrac{{{U}}}{{{R}}} = {num(I)}$ ა.")


def _parallel(r):
    R1, R2 = r.choice([(2, 2), (3, 6), (4, 12), (6, 12), (10, 10), (20, 30)])
    R = R1 * R2 / (R1 + R2)
    ans, wr = _opts(R, [R1 + R2, (R1 + R2) / 2, R1 * R2], "ომი")
    return (f"{R1} ომი და {R2} ომი წინაღობის რეზისტორები პარალელურადაა შეერთებული. რისი ტოლია მათი საერთო წინაღობა?", ans, wr,
            f"$\\dfrac{{1}}{{R}} = \\dfrac{{1}}{{{R1}}} + \\dfrac{{1}}{{{R2}}}$, $R = \\dfrac{{R_1R_2}}{{R_1 + R_2}} = \\dfrac{{{R1}\\cdot {R2}}}{{{R1 + R2}}} = {num(R)}$ ომი.")


def _full_circuit(r):
    E, rr, R = r.choice([(12, 1, 5), (9, 0.5, 4), (6, 1, 2), (24, 2, 10), (4.5, 0.5, 2.5)])
    I = E / (R + rr)  # noqa: E741 — physics symbol
    ans, wr = _opts(I, [E / R, E / rr, E / (R - rr) if R > rr else E], "ა")
    return (f"წყაროს ემ ძალაა {num(E)} ვ, შიგა წინაღობა — {num(rr)} ომი. წყაროსთან {num(R)} ომი წინაღობის რეზისტორია მიერთებული. რისი ტოლია დენის ძალა?",
            ans, wr, f"ომის კანონით სრული წრედისთვის $I = \\dfrac{{\\mathcal{{E}}}}{{R + r}} = \\dfrac{{{num(E)}}}{{{num(R)} + {num(rr)}}} = {num(I)}$ ა.")


def _joule(r):
    I, R, t = r.choice([1, 2, 3, 5]), r.choice([2, 4, 5, 10]), r.choice([10, 30, 60])  # noqa: E741 — physics symbol
    Q = I * I * R * t
    ans, wr = _opts(Q, [I * R * t, I * I * R, I * R * R * t], "ჯ")
    return (f"{R} ომი წინაღობის გამტარში {I} ა დენი გადის. რამდენი სითბო გამოიყოფა {t} წამში?", ans, wr,
            f"ჯოულ-ლენცის კანონით $Q = I^2Rt = {I}^2\\cdot {R}\\cdot {t} = {num(Q)}$ ჯ.")


def _capacitor_energy(r):
    C_uF, U = r.choice([2, 4, 10, 20, 100]), r.choice([10, 20, 50, 100])
    W = C_uF * 1e-6 * U * U / 2
    ans, wr = _opts(W * 1000, [C_uF * 1e-6 * U * U * 1000, C_uF * 1e-6 * U / 2 * 1000, W], "მჯ")
    return (f"{C_uF} მკფ ტევადობის კონდენსატორი {U} ვ ძაბვამდე დამუხტეს. რისი ტოლია მისი ენერგია?", ans, wr,
            f"$W = \\dfrac{{CU^2}}{{2}} = \\dfrac{{{C_uF}\\cdot 10^{{-6}}\\cdot {U}^2}}{{2}} = {num(W)}$ ჯ $= {num(W * 1000)}$ მჯ.")


def _ampere(r):
    I, B, l = r.choice([2, 4, 5, 10]), r.choice([0.1, 0.2, 0.5]), r.choice([0.2, 0.5, 1])  # noqa: E741 — physics symbols
    F = I * B * l
    ans, wr = _opts(F, [I * B / l, B * l, I * B * l * 10], "ნ")
    return (f"{num(l)} მ სიგრძის გამტარში {I} ა დენი გადის; გამტარი {num(B)} ტლ ინდუქციის ერთგვაროვანი ველის მართობულადაა. რისი ტოლია ამპერის ძალა?",
            ans, wr, f"$F_A = IBl\\sin 90^\\circ = {I}\\cdot {num(B)}\\cdot {num(l)} = {num(F)}$ ნ.")


def _induction(r):
    dPhi, dt = r.choice([0.2, 0.5, 0.6, 1.2]), r.choice([0.1, 0.2, 0.3, 0.4])
    E = dPhi / dt
    ans, wr = _opts(E, [dPhi * dt, dt / dPhi, dPhi], "ვ")
    return (f"ხვიაში გამავალი მაგნიტური ნაკადი {num(dt)} წამში {num(dPhi)} ვბ-ით თანაბრად შეიცვალა. რისი ტოლია ინდუქციის ემ ძალის მოდული?", ans, wr,
            f"$|\\mathcal{{E}}_i| = \\dfrac{{\\Delta\\Phi}}{{\\Delta t}} = \\dfrac{{{num(dPhi)}}}{{{num(dt)}}} = {num(E)}$ ვ.")


CALC: dict[str, tuple[str, Gen, int]] = {
    "accel-distance": ("kinematics", _accel_distance, 4), "braking": ("kinematics", _braking, 4), "free-fall": ("kinematics", _free_fall, 4),
    "centripetal": ("kinematics", _centripetal, 4),
    "friction": ("dynamics", _friction_accel, 4), "hooke": ("dynamics", _hooke, 4), "lift": ("dynamics", _lift, 4),
    "inelastic": ("conservation", _inelastic, 4), "drop-speed": ("conservation", _drop_speed, 4), "kinetic": ("conservation", _kinetic, 4),
    "power": ("conservation", _power, 4),
    "lever": ("statics", _lever, 4),
    "pressure": ("hydrostatics", _pressure_depth, 4), "archimedes": ("hydrostatics", _archimedes, 4),
    "wavelength": ("oscillations", _wavelength, 4), "spring-period": ("oscillations", _spring_period, 4),
    "lens": ("optics", _lens, 4), "optical-power": ("optics", _optical_power, 4),
    "heat": ("thermal", _heat, 4), "first-law": ("thermal", _first_law, 4), "gas-law": ("thermal", _gas_law, 4), "isobaric": ("thermal", _isobaric_work, 4),
    "ohm": ("electric", _ohm, 4), "parallel": ("electric", _parallel, 4), "full-circuit": ("electric", _full_circuit, 4),
    "joule": ("electric", _joule, 4), "capacitor": ("electric", _capacitor_energy, 4),
    "ampere": ("magnetic", _ampere, 4), "induction": ("magnetic", _induction, 4),
}


_MATH = re.compile(r"\$([^$]+)\$")


def tex_numbers(text: str) -> str:
    """Inside $…$ a decimal comma must be {,} and a thousands space \\, — otherwise KaTeX spaces or drops them."""
    def fix(m: re.Match[str]) -> str:
        body = re.sub(r"(\d),(\d)", r"\1{,}\2", m.group(1)).replace("−", "-")
        body = re.sub(r"(\d) (\d{3})", r"\1\\,\2", body)
        return f"${body}$"
    return _MATH.sub(fix, text)


def build_calc() -> dict[str, Exercise]:
    out: dict[str, Exercise] = {}
    for gid, (topic, gen, n) in CALC.items():
        seen: set[str] = set()
        k = attempt = 0
        while k < n and attempt < 200:
            attempt += 1
            q, ans, wrong, explain = gen(random.Random(f"ph-calc:{gid}:{attempt}"))
            if q in seen or len({ans, *wrong}) != 5:
                continue
            seen.add(q)
            k += 1
            eid = f"calc:{gid}:{k}"
            out[eid] = Exercise(id=eid, topic=topic, q_en="", q_ka=tex_numbers(q), answer=tex_numbers(ans), wrong=tuple(tex_numbers(w) for w in wrong),
                                explain_ka=tex_numbers(explain), kind="calc")
    return out
