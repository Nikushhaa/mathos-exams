"""Geography exercises generated at start-up (stages g2, g5, g6). Every bank is deterministic (seeded by id).

* ``build_terms`` (g2) — from the topic cards: what a term means / which term fits a definition, and what a key
  number stands for. Wrong options come from other cards, preferably of the same section.
* ``build_calc`` (g5) — calculation tasks with a worked solution: map scale, distance along a meridian, local and
  zone time, temperature and pressure with altitude, river fall and slope, density, natural increase, GDP per head,
  resource years, annual amplitude, shares. Wrong options are the typical mistakes (a factor of 10, the wrong
  direction, the difference instead of the sum…).
* ``build_charts`` (g6) — an SVG figure (climate diagram, population pyramid, bar, line or pie chart) with questions
  read from it. The data are made up for practice and labelled so ("სასწავლო მონაცემები"); the climate diagrams
  follow the typical pattern of each climate type.
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable

from mathos.subjects.english_vocab import Exercise

# ===================================================================== helpers
MONTHS = ["იანვარი", "თებერვალი", "მარტი", "აპრილი", "მაისი", "ივნისი", "ივლისი", "აგვისტო", "სექტემბერი", "ოქტომბერი",
          "ნოემბერი", "დეკემბერი"]
MON_SHORT = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]


def num(x: float, digits: int = 3) -> str:
    """Georgian number style: thin groups of thousands, decimal comma, no trailing zeros; minus as '−'."""
    neg = x < 0
    x = abs(x)
    if abs(x - round(x)) < 1e-9:
        s = f"{int(round(x)):,}".replace(",", " ")
    else:
        s = f"{x:,.{digits}f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")
    return ("−" if neg else "") + s


def deg(x: float) -> str:
    return f"{'+' if x > 0 else ''}{num(x)} °C"


def _distinct(answer: str, cands: list[str], n: int = 3) -> list[str]:
    out: list[str] = []
    for c in cands:
        if c != answer and c not in out:
            out.append(c)
        if len(out) == n:
            return out
    raise ValueError(f"not enough distinct wrong options for {answer}: {cands}")


def minus(a: float, b: float) -> str:
    """'a − b' with b in brackets when negative."""
    return f"{num(a)} − {'(' + num(b) + ')' if b < 0 else num(b)}"


def _dot(s: str) -> str:
    s = s.strip()
    return s if s.endswith((".", "!", "?")) else s + "."


# ===================================================================== g2: terms and numbers from the cards
def build_terms(cards: list[dict[str, Any]]) -> dict[str, Exercise]:
    out: dict[str, Exercise] = {}
    sec_of = {c["id"]: c.get("section", "") for c in cards}
    all_terms = [(c["id"], t) for c in cards for t in c["terms"]]
    all_nums = [(c["id"], n) for c in cards for n in c.get("numbers", [])]

    def pool(items: list[tuple[str, dict[str, Any]]], cid: str, key: str, answer: str, rng: random.Random,
             twin: tuple[str, str] = ("", "")) -> list[str]:
        """Wrong options; ``twin`` = (field, value) — skip items that share it (the same term defined on two cards)."""
        ok = [(k, t) for k, t in items if t[key] != answer and not (twin[0] and t.get(twin[0]) == twin[1])]
        same = [t[key] for k, t in ok if sec_of[k] == sec_of[cid]]
        other = [t[key] for k, t in ok if sec_of[k] != sec_of[cid]]
        rng.shuffle(same)
        rng.shuffle(other)
        return _distinct(answer, same + other)

    for c in cards:
        for i, t in enumerate(c["terms"]):
            rng = random.Random(f"geo-term:{c['id']}:{i}")
            explain = _dot(f"„{t['term_ka']}“ — {t['def_ka']}")
            out[f"{c['id']}:t2d:{i}"] = Exercise(id=f"{c['id']}:t2d:{i}", topic=c["id"], q_en="", kind="terms",
                                                q_ka=f"რას ნიშნავს ტერმინი „{t['term_ka']}“?", answer=t["def_ka"],
                                                wrong=tuple(pool(all_terms, c["id"], "def_ka", t["def_ka"], rng, ("term_ka", t["term_ka"]))), explain_ka=explain)
            out[f"{c['id']}:d2t:{i}"] = Exercise(id=f"{c['id']}:d2t:{i}", topic=c["id"], q_en="", kind="terms",
                                                q_ka=f"რომელ ტერმინს შეესაბამება განმარტება: «{t['def_ka']}»?", answer=t["term_ka"],
                                                wrong=tuple(pool(all_terms, c["id"], "term_ka", t["term_ka"], rng, ("def_ka", t["def_ka"]))), explain_ka=explain)
        for i, n in enumerate(c.get("numbers", [])):
            rng = random.Random(f"geo-num:{c['id']}:{i}")
            out[f"{c['id']}:num:{i}"] = Exercise(id=f"{c['id']}:num:{i}", topic=c["id"], q_en="", kind="numbers",
                                                q_ka=f"რას შეესაბამება „{n['value_ka']}“?", answer=n["what_ka"],
                                                wrong=tuple(pool(all_nums, c["id"], "what_ka", n["what_ka"], rng)),
                                                explain_ka=_dot(f"{n['value_ka']} — {n['what_ka']}"))
    return out


# ===================================================================== g5: calculations
CALC_TOPICS: dict[str, str] = {
    "scale": "მასშტაბი და მანძილი რუკაზე",
    "coords": "კოორდინატები და მანძილი მერიდიანზე",
    "time": "ადგილობრივი და სარტყლის დრო",
    "altitude": "ტემპერატურა და წნევა სიმაღლის მიხედვით",
    "river": "მდინარის ვარდნა და ქანობი",
    "climate": "ტემპერატურის ამპლიტუდა და საშუალო",
    "demography": "მოსახლეობის მაჩვენებლები",
    "economy": "ეკონომიკური მაჩვენებლები და წილი",
}
Gen = Callable[[random.Random], tuple[str, str, list[str], str]]


def _scale_ground(r: random.Random):
    scale = r.choice([10_000, 25_000, 50_000, 100_000, 200_000, 500_000, 1_000_000])
    d = r.choice([2, 3, 4, 5, 6, 7, 8, 2.5, 3.5, 4.5])
    m_per_cm = scale / 100
    km = d * scale / 100_000
    ans = f"{num(km)} კმ"
    wrong = [f"{num(km * 10)} კმ", f"{num(km / 10)} კმ", f"{num(km * 100)} კმ", f"{num(km / 100)} კმ"]
    return (f"რუკის მასშტაბია 1:{num(scale)}. რუკაზე ორ პუნქტს შორის მანძილი {num(d)} სმ-ია. რამდენია მანძილი ადგილზე?", ans, wrong,
            f"1:{num(scale)} ნიშნავს: 1 სმ რუკაზე = {num(scale)} სმ = {num(m_per_cm)} მ ადგილზე. "
            f"{num(d)} × {num(m_per_cm)} მ = {num(d * m_per_cm)} მ = {num(km)} კმ.")


def _scale_map(r: random.Random):
    scale = r.choice([25_000, 50_000, 100_000, 200_000, 250_000, 500_000])
    cm = r.choice([2, 3, 4, 5, 6, 8, 1.5, 2.5])
    km = cm * scale / 100_000
    ans = f"{num(cm)} სმ"
    wrong = [f"{num(cm * 10)} სმ", f"{num(cm / 10)} სმ", f"{num(cm * 100)} სმ", f"{num(cm / 100)} სმ"]
    return (f"ადგილზე ორ სოფელს შორის მანძილი {num(km)} კმ-ია. რამდენი იქნება ეს მანძილი 1:{num(scale)} მასშტაბის რუკაზე?", ans, wrong,
            f"1 სმ რუკაზე = {num(scale)} სმ = {num(scale / 100_000)} კმ ადგილზე. {num(km)} კმ ÷ {num(scale / 100_000)} კმ = {num(cm)} სმ.")


def _scale_find(r: random.Random):
    scale = r.choice([20_000, 50_000, 100_000, 200_000, 250_000, 500_000, 2_000_000])
    cm = r.choice([2, 3, 4, 5, 6])
    km = cm * scale / 100_000
    ans = f"1:{num(scale)}"
    wrong = [f"1:{num(scale * 10)}", f"1:{num(scale / 10)}", f"1:{num(scale * 100)}", f"1:{num(scale / 100)}"]
    return (f"ადგილზე {num(km)} კმ რუკაზე {num(cm)} სმ-ითაა გამოსახული. რომელია რუკის მასშტაბი?", ans, wrong,
            f"{num(km)} კმ = {num(km * 100_000)} სმ. {num(km * 100_000)} ÷ {num(cm)} = {num(scale)}, ე.ი. მასშტაბია 1:{num(scale)}.")


def _meridian(r: random.Random):
    across = r.random() < 0.4
    lon = r.choice([30, 45, 60, 90, 120])
    if across:
        a, b = r.choice([5, 10, 15, 20]), r.choice([5, 10, 15, 25])
        d = (a + b) * 111
        q = f"A პუნქტის კოორდინატებია {a}° ჩ.გ., {lon}° აღ.გ., B პუნქტისა — {b}° სამხ.გ., {lon}° აღ.გ. დაახლოებით რამდენია მანძილი მათ შორის?"
        wrong = [abs(a - b) * 111, (a + b) * 60, (a + b) * 11.1, (a + b) * 1110]
        how = f"ორივე პუნქტი ერთ მერიდიანზეა, ეკვატორის სხვადასხვა მხარეს: განედების სხვაობა {a}° + {b}° = {a + b}°."
    else:
        a = r.choice([20, 30, 35, 40, 45, 50])
        b = a + r.choice([3, 4, 5, 6, 8, 10, 12])
        d = (b - a) * 111
        q = f"A პუნქტის კოორდინატებია {a}° ჩ.გ., {lon}° აღ.გ., B პუნქტისა — {b}° ჩ.გ., {lon}° აღ.გ. დაახლოებით რამდენია მანძილი მათ შორის?"
        wrong = [(a + b) * 111, (b - a) * 60, (b - a) * 11.1, (b - a) * 1110]
        how = f"ორივე პუნქტი ერთ მერიდიანზეა, ერთ ნახევარსფეროში: განედების სხვაობა {b}° − {a}° = {b - a}°."
    return (q, f"≈{num(d)} კმ", [f"≈{num(w)} კმ" for w in wrong], f"{how} მერიდიანის 1° ≈ 111 კმ, ამიტომ მანძილი ≈ {num(d / 111)} × 111 = {num(d)} კმ.")


def _hm(minutes: int) -> str:
    minutes %= 24 * 60
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _local_time(r: random.Random):
    a = r.choice([0, 15, 30, 45, 10, 20])
    b = a + r.choice([15, 30, 45, 25, 35, 50, 60, 75])
    t = r.choice([8, 9, 10, 11, 12, 13, 14]) * 60
    east_is_b = r.random() < 0.5
    diff = (b - a) * 4
    if east_is_b:
        q = f"A პუნქტი {a}° აღ.გ.-ზე მდებარეობს, B — {b}° აღ.გ.-ზე. A-ში ადგილობრივი დროით {_hm(t)}-ია. რომელი საათია B-ში ადგილობრივი დროით?"
        ans, wrong_dir = _hm(t + diff), _hm(t - diff)
        how = f"B აღმოსავლეთითაა, იქ დრო წინ უსწრებს: {_hm(t)} + {diff} წთ = {_hm(t + diff)}."
    else:
        q = f"A პუნქტი {b}° აღ.გ.-ზე მდებარეობს, B — {a}° აღ.გ.-ზე. A-ში ადგილობრივი დროით {_hm(t)}-ია. რომელი საათია B-ში ადგილობრივი დროით?"
        ans, wrong_dir = _hm(t - diff), _hm(t + diff)
        how = f"B დასავლეთითაა, იქ დრო ჩამორჩება: {_hm(t)} − {diff} წთ = {_hm(t - diff)}."
    sign = 1 if east_is_b else -1
    wrong = [wrong_dir, _hm(t + sign * (b - a)), _hm(t + sign * diff * 2), _hm(t + sign * (diff + 60)), _hm(t + sign * (diff - 30))]
    return (q, ans, wrong, f"გრძედების სხვაობა {b - a}°; 1° = 4 წუთი, ე.ი. {b - a} × 4 = {diff} წთ. {how}")


def _zone_time(r: random.Random):
    za = r.choice([0, 1, 2, 3, 4, 5])
    zb = r.choice([-8, -5, -3, 7, 8, 9, 10])
    t = r.choice([9, 10, 12, 14, 16, 18, 20, 22])
    d = zb - za
    ans = _hm((t + d) * 60)
    zs = lambda z: f"UTC{'+' if z >= 0 else '−'}{abs(z)}"  # noqa: E731
    wrong = [_hm((t - d) * 60), _hm((t + d + 1) * 60), _hm((t + zb) * 60), _hm((t + d - 1) * 60)]
    return (f"ქალაქი A {zs(za)} სასაათო სარტყელშია, ქალაქი B — {zs(zb)} სარტყელში. A-ში {t:02d}:00-ია. რომელი საათია B-ში?", ans, wrong,
            f"სარტყლებს შორის სხვაობა {num(zb)} − ({num(za)}) = {'+' if d >= 0 else '−'}{abs(d)} სთ. {t:02d}:00 {'+' if d >= 0 else '−'} {abs(d)} სთ = {ans}"
            + (" (მეორე დღე)." if t + d >= 24 else " (წინა დღე)." if t + d < 0 else "."))


def _temp_altitude(r: random.Random):
    h0 = r.choice([0, 200, 500, 800, 1000])
    dh = r.choice([1000, 1500, 2000, 2500, 3000, 3500])
    t0 = r.choice([14, 16, 18, 20, 22, 24, 26])
    t1 = t0 - 6 * dh / 1000
    wrong = [t0 + 6 * dh / 1000, t0 - dh / 1000, t0 - 10 * dh / 1000, t0 - 6 * (h0 + dh) / 1000, t1 - 3]
    return (f"მთის ძირში ({num(h0)} მ) ჰაერის ტემპერატურაა {deg(t0)}. დაახლოებით რამდენი იქნება ტემპერატურა {num(h0 + dh)} მ სიმაღლეზე?",
            deg(t1), [deg(w) for w in wrong],
            f"ტროპოსფეროში ყოველ 1 კმ-ზე ტემპერატურა ≈6 °C-ით ეცემა. სიმაღლეთა სხვაობა {num(dh)} მ = {num(dh / 1000)} კმ; "
            f"{num(dh / 1000)} × 6 = {num(6 * dh / 1000)} °C; {deg(t0)} − {num(6 * dh / 1000)} °C = {deg(t1)}.")


def _height_from_temp(r: random.Random):
    t0 = r.choice([20, 22, 24, 26, 28])
    drop = r.choice([6, 9, 12, 15, 18, 21])
    h = drop / 6 * 1000
    wrong = [drop * 100, drop / 6 * 100, drop * 1000, drop / 6 * 10_000]
    return (f"მთის ძირში ტემპერატურაა {deg(t0)}, მწვერვალზე — {deg(t0 - drop)}. დაახლოებით რამდენი მეტრია მწვერვალის შეფარდებითი სიმაღლე?",
            f"{num(h)} მ", [f"{num(w)} მ" for w in wrong],
            f"ტემპერატურა {drop} °C-ით დაეცა; ყოველ 1 კმ-ზე ≈6 °C, ე.ი. {drop} ÷ 6 = {num(drop / 6)} კმ = {num(h)} მ.")


def _pressure(r: random.Random):
    p0 = r.choice([760, 756, 750])
    dp = r.choice([20, 40, 60, 80, 100, 120])
    h = dp * 10.5
    wrong = [dp * 10, dp * 100, (p0 - dp) * 10.5, dp * 1.05]
    return (f"მთის ძირში ატმოსფერული წნევაა {p0} მმ, მწვერვალზე — {p0 - dp} მმ (ვერცხლისწყლის სვეტი). დაახლოებით რამდენია მთის "
            "შეფარდებითი სიმაღლე, თუ წნევა ყოველ 10,5 მ-ზე 1 მმ-ით მცირდება?", f"≈{num(h)} მ", [f"≈{num(w)} მ" for w in wrong],
            f"წნევის სხვაობა {p0} − {p0 - dp} = {dp} მმ; {dp} × 10,5 მ = {num(h)} მ.")


def _river(r: random.Random):
    length = r.choice([50, 80, 100, 120, 150, 200, 250, 300])
    slope = r.choice([2, 3, 4, 5, 6, 8, 10])
    fall = length * slope
    mouth = r.choice([0, 0, 20, 50, 100, 150])
    src = mouth + fall
    if r.random() < 0.5:
        return (f"მდინარის სათავე {num(src)} მ სიმაღლეზეა, შესართავი — {num(mouth)} მ-ზე, სიგრძე {num(length)} კმ-ია. რამდენია მდინარის ქანობი?",
                f"{num(slope)} მ/კმ", [f"{num(w)} მ/კმ" for w in (slope * 10, slope / 10, slope + 2, slope * 2)],
                f"ვარდნა = {num(src)} − {num(mouth)} = {num(fall)} მ; ქანობი = ვარდნა ÷ სიგრძე = {num(fall)} ÷ {num(length)} = {num(slope)} მ/კმ.")
    return (f"მდინარის სიგრძეა {num(length)} კმ, ქანობი — {num(slope)} მ/კმ, შესართავი {num(mouth)} მ სიმაღლეზეა. რა სიმაღლეზეა სათავე?",
            f"{num(src)} მ", [f"{num(w)} მ" for w in (fall, src * 10, src + mouth + 100, fall // 2 + mouth, src + 250)],
            f"ვარდნა = ქანობი × სიგრძე = {num(slope)} × {num(length)} = {num(fall)} მ; სათავე = შესართავი + ვარდნა = {num(mouth)} + {num(fall)} = {num(src)} მ.")


def _amplitude(r: random.Random):
    jan = r.choice([-18, -12, -8, -5, -3, -1, 2, 4, 6])
    jul = r.choice([18, 20, 22, 24, 26, 28])
    a = jul - jan
    if r.random() < 0.6:
        return (f"სადგურზე იანვრის საშუალო ტემპერატურაა {deg(jan)}, ივლისისა — {deg(jul)}. რამდენია ტემპერატურის წლიური ამპლიტუდა?",
                f"{num(a)} °C", [f"{num(w)} °C" for w in (jul + jan, abs(jul + jan) + 1 if abs(jul + jan) + 1 != a else a + 4, a / 2, a + 10)],
                f"ამპლიტუდა = უმაღლესი − უმდაბლესი = {minus(jul, jan)} = {num(a)} °C.")
    temps = [r.choice(range(-6, 30)) for _ in range(4)]
    mean = sum(temps) / 4
    return (f"დღე-ღამის განმავლობაში 4-ჯერ გაზომეს ჰაერის ტემპერატურა: {', '.join(deg(t) for t in temps)}. რამდენია დღე-ღამის საშუალო ტემპერატურა?",
            deg(mean), [deg(w) for w in (sum(temps) / 3, (max(temps) + min(temps)) / 2 + 1.5, sum(abs(t) for t in temps) / 4 + 0.25,
                                         mean + 2, mean - 2)],
            f"საშუალო = ჯამი ÷ რაოდენობა = ({' + '.join(num(t) for t in temps)}) ÷ 4 = {num(sum(temps))} ÷ 4 = {deg(mean)}.")


def _density(r: random.Random):
    area = r.choice([20_000, 40_000, 50_000, 70_000, 80_000, 120_000, 250_000])
    dens = r.choice([15, 25, 40, 55, 60, 85, 120, 150])
    pop = area * dens
    return (f"ქვეყნის ფართობია {num(area)} კმ², მოსახლეობა — {num(pop / 1e6)} მლნ. რამდენია მოსახლეობის საშუალო სიმჭიდროვე?",
            f"{num(dens)} კაცი/კმ²", [f"{num(w)} კაცი/კმ²" for w in (dens * 10, dens / 10, area / pop * 1000, dens * 100)],
            f"სიმჭიდროვე = მოსახლეობა ÷ ფართობი = {num(pop)} ÷ {num(area)} = {num(dens)} კაცი/კმ².")


def _increase(r: random.Random):
    pop_m = r.choice([2, 4, 5, 8, 10, 20])
    b = r.choice([9, 11, 12, 14, 18, 22, 28, 32])
    d = r.choice([7, 8, 10, 11, 12, 13, 14])
    if b == d:
        d += 1
    inc = b - d
    births, deaths = b * pop_m * 1000, d * pop_m * 1000
    return (f"ქვეყანაში {num(pop_m)} მლნ ადამიანი ცხოვრობს. წელიწადში დაიბადა {num(births)}, გარდაიცვალა {num(deaths)} ადამიანი. "
            "რამდენია ბუნებრივი მატების კოეფიციენტი?",
            f"{num(inc)}‰", [f"{num(w)}‰" for w in (b + d, inc * 10, inc / 10, -inc, b)],
            f"შობადობა = {num(births)} ÷ {num(pop_m * 1_000_000)} × 1000 = {num(b)}‰; მოკვდავობა = {num(d)}‰; "
            f"ბუნებრივი მატება = {num(b)} − {num(d)} = {num(inc)}‰" + (" (უარყოფითი — ბუნებრივი კლება)." if inc < 0 else "."))


def _gdp(r: random.Random):
    pop_m = r.choice([2, 3, 4, 5, 8, 10, 25, 40])
    per = r.choice([2_000, 4_000, 5_000, 6_000, 8_000, 12_000, 20_000, 45_000])
    gdp_b = pop_m * per / 1000
    return (f"ქვეყნის მშპ {num(gdp_b)} მლრდ დოლარია, მოსახლეობა — {num(pop_m)} მლნ. რამდენია მშპ ერთ სულ მოსახლეზე?",
            f"{num(per)} დოლარი", [f"{num(w)} დოლარი" for w in (per * 10, per / 10, per * 1000, per / 1000)],
            f"მშპ ერთ სულზე = მშპ ÷ მოსახლეობა = {num(gdp_b * 1e9)} ÷ {num(pop_m * 1e6)} = {num(per)} დოლარი.")


def _resource(r: random.Random):
    prod = r.choice([5, 8, 10, 12, 20, 25, 40])
    years = r.choice([15, 20, 25, 30, 40, 50, 60, 80])
    reserve = prod * years
    unit = r.choice(["მლნ ტ", "მლრდ მ³"])
    what = "ნავთობის" if unit == "მლნ ტ" else "ბუნებრივი აირის"
    return (f"ქვეყნის {what} დაზვერილი მარაგი {num(reserve)} {unit}-ია, წლიური მოპოვება — {num(prod)} {unit}. "
            "რამდენი წლისთვის ეყოფა მარაგი მოპოვების იმავე ტემპით?",
            f"{num(years)} წლისთვის", [f"{num(w)} წლისთვის" for w in (reserve * prod, reserve + prod, years * 10, prod)],
            f"რესურსუზრუნველყოფა = მარაგი ÷ წლიური მოპოვება = {num(reserve)} ÷ {num(prod)} = {num(years)} წელი.")


def _share(r: random.Random):
    total = r.choice([200, 400, 500, 800, 1200, 2000, 2500])
    pct = r.choice([5, 10, 12, 15, 20, 25, 30, 35, 40, 45, 60])
    part = total * pct / 100
    what, unit = r.choice([("ქვეყნის ფართობი", "ათასი კმ²"), ("ქვეყნის ექსპორტი", "მლნ დოლარი"), ("ქვეყნის მოსახლეობა", "ათასი კაცი")])
    piece = {"ქვეყნის ფართობი": "ტყით დაფარული ფართობი", "ქვეყნის ექსპორტი": "თხილის ექსპორტი",
             "ქვეყნის მოსახლეობა": "ქალაქის მოსახლეობა"}[what]
    return (f"{what}: {num(total)} {unit}; აქედან {piece}: {num(part)} {unit}. რამდენ პროცენტს შეადგენს {piece}?",
            f"{num(pct)}%", [f"{num(w)}%" for w in (pct * 10, pct / 10, 100 - pct, total / part if total / part != pct else pct + 7)],
            f"წილი = ნაწილი ÷ მთელი × 100% = {num(part)} ÷ {num(total)} × 100% = {num(pct)}%.")


CALC: dict[str, tuple[str, Gen, int]] = {          # generator id → (topic, generator, how many variants)
    "scale-ground": ("scale", _scale_ground, 5), "scale-map": ("scale", _scale_map, 4), "scale-find": ("scale", _scale_find, 4),
    "meridian": ("coords", _meridian, 6),
    "local-time": ("time", _local_time, 6), "zone-time": ("time", _zone_time, 5),
    "temp-altitude": ("altitude", _temp_altitude, 5), "height-temp": ("altitude", _height_from_temp, 4),
    "pressure": ("altitude", _pressure, 5),
    "river": ("river", _river, 6),
    "amplitude": ("climate", _amplitude, 6),
    "density": ("demography", _density, 5), "increase": ("demography", _increase, 6),
    "gdp": ("economy", _gdp, 4), "resource": ("economy", _resource, 4), "share": ("economy", _share, 4),
}


def build_calc() -> dict[str, Exercise]:
    out: dict[str, Exercise] = {}
    for gid, (topic, gen, n) in CALC.items():
        seen: set[str] = set()
        k = attempt = 0
        while k < n:
            attempt += 1
            q, ans, wrong, explain = gen(random.Random(f"geo-calc:{gid}:{attempt}"))
            if q in seen:
                continue
            seen.add(q)
            k += 1
            eid = f"calc:{gid}:{k}"
            out[eid] = Exercise(id=eid, topic=topic, q_en="", q_ka=q, answer=ans, wrong=tuple(_distinct(ans, wrong)),
                                explain_ka=explain, kind="calc")
    return out


# ===================================================================== g6: figures
CHART_TOPICS: dict[str, str] = {
    "climate": "კლიმატოგრამები",
    "pyramid": "სქესობრივ-ასაკობრივი პირამიდები",
    "bar": "სვეტოვანი დიაგრამები",
    "line": "ხაზოვანი გრაფიკები",
    "pie": "წრიული დიაგრამები",
}
INK, MUTED, GRID, BG = "#2b2b2b", "#5b6b7a", "#d9dee3", "#ffffff"
C_TEMP, C_PREC, C_MALE, C_FEMALE = "#c0392b", "#3b6fb6", "#3b6fb6", "#d0607a"
PIE_COLORS = ["#3b6fb6", "#e0a030", "#4f9d69", "#a066b8", "#c0392b"]
DATA_NOTE = "სასწავლო მონაცემები"


def _t(x: float, y: float, s: str, size: float = 12, color: str = INK, anchor: str = "middle", weight: str = "") -> str:
    w = f' font-weight="{weight}"' if weight else ""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}"{w}>{s}</text>'


def _svg(w: int, h: int, title: str, body: list[str]) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{title}" '
            f'font-family="Noto Sans Georgian, Sylfaen, sans-serif"><rect width="{w}" height="{h}" fill="{BG}"/>'
            + _t(16, 24, title, 14, INK, "start", "700") + _t(w - 12, h - 8, DATA_NOTE, 10, MUTED, "end") + "".join(body) + "</svg>")


def _nice(lo: float, hi: float, steps: int = 5) -> list[float]:
    span = hi - lo
    raw = span / steps
    mag = 10 ** math.floor(math.log10(raw))
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=10 * mag)
    start = math.floor(lo / step) * step
    ticks = []
    v = start
    while v <= hi + 1e-9:
        ticks.append(round(v, 6))
        v += step
    if ticks[-1] < hi:
        ticks.append(round(ticks[-1] + step, 6))
    return ticks


def climate_svg(name: str, temp: list[float], prec: list[float]) -> str:
    w, h, x0, x1, y0, y1 = 560, 340, 60, 500, 50, 290
    tt = _nice(min(min(temp), 0), max(temp) + 2)
    pt = _nice(0, max(prec) + 10)
    ty = lambda v: y1 - (v - tt[0]) / (tt[-1] - tt[0]) * (y1 - y0)  # noqa: E731
    py = lambda v: y1 - v / pt[-1] * (y1 - y0)  # noqa: E731
    bw = (x1 - x0) / 12
    b = []
    for v in tt:
        b.append(f'<line x1="{x0}" y1="{ty(v):.1f}" x2="{x1}" y2="{ty(v):.1f}" stroke="{GRID}" stroke-width="1"/>')
        b.append(_t(x0 - 8, ty(v) + 4, num(v), 11, C_TEMP, "end"))
    for v in pt:
        b.append(_t(x1 + 8, py(v) + 4, num(v), 11, C_PREC, "start"))
    for i, p in enumerate(prec):
        b.append(f'<rect x="{x0 + i * bw + 4:.1f}" y="{py(p):.1f}" width="{bw - 8:.1f}" height="{y1 - py(p):.1f}" fill="{C_PREC}" opacity="0.75"/>')
        b.append(_t(x0 + (i + 0.5) * bw, y1 + 16, MON_SHORT[i], 11, MUTED))
    if tt[0] < 0:
        b.append(f'<line x1="{x0}" y1="{ty(0):.1f}" x2="{x1}" y2="{ty(0):.1f}" stroke="{MUTED}" stroke-width="1.2"/>')
    pts = " ".join(f"{x0 + (i + 0.5) * bw:.1f},{ty(v):.1f}" for i, v in enumerate(temp))
    b.append(f'<polyline points="{pts}" fill="none" stroke="{C_TEMP}" stroke-width="2.6" stroke-linejoin="round"/>')
    b += [f'<circle cx="{x0 + (i + 0.5) * bw:.1f}" cy="{ty(v):.1f}" r="3" fill="{C_TEMP}"/>' for i, v in enumerate(temp)]
    b.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="{INK}"/>')
    b.append(_t(x0 - 8, y0 - 12, "°C", 11, C_TEMP, "end", "700"))
    b.append(_t(x1 + 8, y0 - 12, "მმ", 11, C_PREC, "start", "700"))
    b.append(_t(x0, h - 8, f"წლიური ნალექი: {num(sum(prec))} მმ · საშუალო წლიური ტემპ.: {num(round(sum(temp) / 12, 1))} °C", 11, MUTED, "start"))
    return _svg(w, h, f"კლიმატოგრამა: სადგური {name}", b)


def pyramid_svg(name: str, male: list[float], female: list[float], groups: list[str]) -> str:
    w, h = 560, 380
    cx, top, row = 280, 50, 17
    mx = max(max(male), max(female))
    scale = 200 / (math.ceil(mx))
    b = []
    for i, g in enumerate(groups):
        y = top + (len(groups) - 1 - i) * row
        b.append(f'<rect x="{cx - 22 - male[i] * scale:.1f}" y="{y}" width="{male[i] * scale:.1f}" height="{row - 3}" fill="{C_MALE}"/>')
        b.append(f'<rect x="{cx + 22:.1f}" y="{y}" width="{female[i] * scale:.1f}" height="{row - 3}" fill="{C_FEMALE}"/>')
        b.append(_t(cx, y + row - 6, g, 10, MUTED))
    base = top + len(groups) * row + 4
    for v in range(0, math.ceil(mx) + 1, max(1, math.ceil(mx) // 4)):
        for sgn in (-1, 1):
            x = cx + sgn * (22 + v * scale)
            b.append(f'<line x1="{x:.1f}" y1="{base}" x2="{x:.1f}" y2="{base + 4}" stroke="{INK}"/>')
            b.append(_t(x, base + 16, f"{v}%", 10, MUTED))
    b.append(_t(cx - 120, top - 8, "კაცები", 12, C_MALE, weight="700"))
    b.append(_t(cx + 120, top - 8, "ქალები", 12, C_FEMALE, weight="700"))
    b.append(_t(cx, base + 32, "წილი მთელ მოსახლეობაში, %", 11, MUTED))
    return _svg(w, h, f"სქესობრივ-ასაკობრივი პირამიდა: ქვეყანა {name}", b)


def bar_svg(title: str, labels: list[str], values: list[float], unit: str) -> str:
    w, h, x0, x1, y0, y1 = 560, 320, 60, 540, 50, 270
    ticks = _nice(0, max(values))
    bw = (x1 - x0) / len(values)
    b = []
    for v in ticks:
        y = y1 - v / ticks[-1] * (y1 - y0)
        b.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}"/>')
        b.append(_t(x0 - 8, y + 4, num(v), 11, MUTED, "end"))
    for i, (lb, v) in enumerate(zip(labels, values)):
        y = y1 - v / ticks[-1] * (y1 - y0)
        b.append(f'<rect x="{x0 + i * bw + bw * 0.2:.1f}" y="{y:.1f}" width="{bw * 0.6:.1f}" height="{y1 - y:.1f}" fill="{C_PREC}"/>')
        b.append(_t(x0 + (i + 0.5) * bw, y - 6, num(v), 11, INK))
        b.append(_t(x0 + (i + 0.5) * bw, y1 + 18, lb, 12, INK))
    b.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="{INK}"/>')
    b.append(_t(x0 - 8, y0 - 12, unit, 11, MUTED, "start"))
    return _svg(w, h, title, b)


def line_svg(title: str, years: list[int], values: list[float], unit: str) -> str:
    w, h, x0, x1, y0, y1 = 560, 320, 70, 530, 50, 270
    ticks = _nice(0, max(values))
    step = (x1 - x0) / (len(years) - 1)
    b = []
    for v in ticks:
        y = y1 - v / ticks[-1] * (y1 - y0)
        b.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}"/>')
        b.append(_t(x0 - 8, y + 4, num(v), 11, MUTED, "end"))
    pts = [(x0 + i * step, y1 - v / ticks[-1] * (y1 - y0)) for i, v in enumerate(values)]
    b.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{C_PREC}" stroke-width="2.6"/>')
    for (x, y), yr, v in zip(pts, years, values):
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="{C_PREC}"/>')
        b.append(_t(x, y - 9, num(v), 11, INK))
        b.append(_t(x, y1 + 18, str(yr), 11, MUTED))
    b.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="{INK}"/>')
    b.append(_t(x0 - 8, y0 - 12, unit, 11, MUTED, "start"))
    return _svg(w, h, title, b)


def pie_svg(title: str, labels: list[str], values: list[float]) -> str:
    w, h, cx, cy, rad = 560, 320, 170, 175, 115
    total = sum(values)
    b = []
    a0 = -math.pi / 2
    for i, v in enumerate(values):
        a1 = a0 + 2 * math.pi * v / total
        large = 1 if a1 - a0 > math.pi else 0
        x0, y0 = cx + rad * math.cos(a0), cy + rad * math.sin(a0)
        x1, y1 = cx + rad * math.cos(a1), cy + rad * math.sin(a1)
        b.append(f'<path d="M{cx},{cy} L{x0:.1f},{y0:.1f} A{rad},{rad} 0 {large} 1 {x1:.1f},{y1:.1f} Z" fill="{PIE_COLORS[i]}" '
                 f'stroke="{BG}" stroke-width="2"/>')
        am = (a0 + a1) / 2
        if v / total >= 0.06:
            b.append(_t(cx + rad * 0.62 * math.cos(am), cy + rad * 0.62 * math.sin(am) + 4, f"{num(v)}%", 12, "#ffffff", weight="700"))
        a0 = a1
    for i, lb in enumerate(labels):
        y = 90 + i * 30
        b.append(f'<rect x="320" y="{y - 12}" width="16" height="16" fill="{PIE_COLORS[i]}"/>')
        b.append(_t(344, y + 1, f"{lb} — {num(values[i])}%", 12, INK, "start"))
    return _svg(w, h, title, b)


def _climates() -> list[dict[str, Any]]:
    """Typical monthly patterns (rounded, for practice) of five climate types."""
    return [
        dict(id="eq", name="A", type="ეკვატორული", temp=[27, 27, 27, 27, 27, 26, 26, 26, 27, 27, 27, 27],
             prec=[250, 240, 290, 280, 220, 160, 150, 170, 200, 240, 260, 260],
             why="ტემპერატურა მთელი წლის განმავლობაში ≈26–27 °C-ია (ამპლიტუდა ძალიან მცირეა), ნალექი ბევრია ყოველ თვეს"),
        dict(id="med", name="B", type="ხმელთაშუაზღვიური (მშრალზაფხულიანი სუბტროპიკული)",
             temp=[10, 11, 13, 16, 20, 24, 27, 27, 24, 19, 14, 11], prec=[110, 90, 70, 40, 20, 8, 3, 6, 25, 70, 100, 120],
             why="ზაფხული ცხელი და მშრალია, ზამთარი თბილი და ნოტიო — ნალექის მაქსიმუმი ზამთარშია"),
        dict(id="mons", name="C", type="მუსონური (სუბეკვატორული)", temp=[21, 23, 27, 30, 31, 30, 28, 28, 28, 27, 24, 21],
             prec=[10, 15, 20, 40, 120, 300, 420, 380, 250, 80, 20, 10],
             why="ცხელია მთელი წელი; ნალექის უდიდესი ნაწილი ზაფხულის რამდენიმე თვეში მოდის (ზაფხულის მუსონი), ზამთარი მშრალია"),
        dict(id="cont", name="D", type="ზომიერი კონტინენტური", temp=[-16, -14, -7, 4, 12, 18, 20, 18, 11, 3, -6, -13],
             prec=[18, 15, 18, 25, 40, 60, 75, 65, 45, 35, 25, 22],
             why="ზამთარი ცივია (ტემპერატურა 0 °C-ზე დაბლაა), ზაფხული თბილი; ამპლიტუდა დიდია, ნალექი ცოტაა და ზაფხულში მეტია"),
        dict(id="south", name="E", type="ზომიერი საზღვაო (სამხრეთ ნახევარსფერო)", temp=[19, 19, 17, 14, 11, 9, 8, 9, 11, 13, 15, 17],
             prec=[70, 65, 75, 80, 95, 100, 105, 95, 80, 75, 70, 70],
             why="ყველაზე თბილი თვეები იანვარი-თებერვალია, ყველაზე ცივი — ივლისი: ეს სამხრეთ ნახევარსფეროა; ზამთარი რბილია, ნალექი თანაბარია"),
    ]


def build_charts() -> dict[str, Exercise]:
    out: dict[str, Exercise] = {}

    def add(topic: str, key: str, fig: str, q: str, ans: str, wrong: list[str], explain: str) -> None:
        eid = f"chart:{topic}:{key}"
        out[eid] = Exercise(id=eid, topic=topic, q_en="", q_ka=q, answer=ans, wrong=tuple(_distinct(ans, wrong)),
                            explain_ka=explain, kind="chart", figure=fig)

    # ---- climate diagrams
    types = [c["type"] for c in _climates()]
    for c in _climates():
        fig = climate_svg(c["name"], c["temp"], c["prec"])
        t, p = c["temp"], c["prec"]
        amp = max(t) - min(t)
        add("climate", f"{c['id']}:type", fig, f"ჰავის რომელ ტიპს შეესაბამება {c['name']} სადგურის კლიმატოგრამა?", c["type"],
            [x for x in types if x != c["type"]], _dot(f"{c['type']}: {c['why']}"))
        add("climate", f"{c['id']}:amp", fig, f"რამდენია {c['name']} სადგურზე ტემპერატურის წლიური ამპლიტუდა?", f"{num(amp)} °C",
            [f"{num(x)} °C" for x in (max(t) + min(t), max(t), amp + 6, round(sum(t) / 12), amp - 3, amp + 10)],
            f"ამპლიტუდა = ყველაზე თბილი თვე − ყველაზე ცივი თვე = {minus(max(t), min(t))} = {num(amp)} °C.")
        wet = p.index(max(p))
        if c["id"] != "eq":
            add("climate", f"{c['id']}:wet", fig, f"რომელ თვეში მოდის {c['name']} სადგურზე ყველაზე მეტი ნალექი?", MONTHS[wet],
                [MONTHS[(wet + k) % 12] for k in (6, 3, 9, 1)],
                f"ყველაზე მაღალი სვეტი (ნალექი) — {MONTHS[wet]}, {num(max(p))} მმ.")
        else:
            hot = "მთელი წლის განმავლობაში ტემპერატურა თითქმის ერთნაირია"
            add("climate", "eq:mean", fig, "რისი თქმა შეიძლება A სადგურის ტემპერატურის შესახებ?", hot,
                ["ზაფხული ცხელია, ზამთარი ცივი", "ზამთარში ტემპერატურა 0 °C-ზე დაბლა ეცემა", "ყველაზე თბილი თვე ივლისია"],
                f"წითელი ხაზი თითქმის სწორია: ტემპერატურა 26–27 °C-ია, ამპლიტუდა — {num(amp)} °C.")
    south = _climates()[4]
    add("climate", "south:hemi", climate_svg(south["name"], south["temp"], south["prec"]),
        "რომელ ნახევარსფეროში მდებარეობს E სადგური?", "სამხრეთ ნახევარსფეროში",
        ["ჩრდილოეთ ნახევარსფეროში", "ზუსტად ეკვატორზე", "ჩრდილოეთ პოლარულ წრეზე"],
        "ყველაზე თბილი თვეები იანვარი და თებერვალია, ყველაზე ცივი — ივლისი: სამხრეთ ნახევარსფეროში ზაფხული დეკემბერ-თებერვალშია.")

    # ---- population pyramids (shares of the whole population, %)
    groups = ["0–9", "10–19", "20–29", "30–39", "40–49", "50–59", "60–69", "70–79", "80+"]
    pyr = [
        dict(id="young", name="X", male=[15.0, 12.0, 9.0, 6.0, 4.0, 2.5, 1.5, 0.7, 0.2],
             female=[14.5, 11.8, 9.0, 6.2, 4.2, 2.7, 1.8, 0.9, 0.3]),
        dict(id="old", name="Y", male=[4.5, 5.0, 5.5, 6.5, 7.0, 7.0, 6.0, 4.0, 1.8],
             female=[4.3, 4.8, 5.3, 6.3, 7.0, 7.3, 6.8, 5.2, 3.2]),
    ]
    rep = {"young": "II ტიპის (მაღალი შობადობა, სწრაფი ზრდა — განვითარებადი ქვეყანა)",
           "old": "I ტიპის (დაბალი შობადობა, დაბერებული მოსახლეობა — განვითარებული ქვეყანა)"}
    for pp in pyr:
        fig = pyramid_svg(pp["name"], pp["male"], pp["female"], groups)
        other = rep["old" if pp["id"] == "young" else "young"]
        add("pyramid", f"{pp['id']}:type", fig, f"მოსახლეობის აღწარმოების რომელ ტიპს შეესაბამება {pp['name']} ქვეყნის პირამიდა?",
            rep[pp["id"]], [other, "მოსახლეობა არ იცვლება — შობადობა და მოკვდავობა ნულია", "პირამიდიდან ამის დადგენა შეუძლებელია"],
            "ფართო ფუძე და ვიწრო წვერო — ბევრი ბავშვი, მაღალი შობადობა (II ტიპი)." if pp["id"] == "young" else
            "ვიწრო ფუძე და განიერი შუა და ზედა ნაწილი — ცოტა ბავშვი, ბევრი ხანდაზმული (I ტიპი).")
        tot = [m + f for m, f in zip(pp["male"], pp["female"])]
        big = tot.index(max(tot))
        add("pyramid", f"{pp['id']}:biggest", fig, f"რომელი ასაკობრივი ჯგუფია {pp['name']} ქვეყანაში ყველაზე მრავალრიცხოვანი?",
            f"{groups[big]} წლის", [f"{groups[k]} წლის" for k in (len(groups) - 1, (big + 3) % len(groups), (big + 5) % len(groups), 0, 2)],
            f"ყველაზე გრძელი ზოლები (კაცები + ქალები) — {groups[big]} წლის ჯგუფი: {num(round(tot[big], 1))}%.")
        f80, m80 = pp["female"][-1], pp["male"][-1]
        add("pyramid", f"{pp['id']}:old", fig, f"რას გვიჩვენებს {pp['name']} ქვეყნის პირამიდის ზედა ნაწილი (80+ წლის ჯგუფი)?",
            "ხანდაზმულებში ქალები მეტია, ვიდრე კაცები", ["ხანდაზმულებში კაცები მეტია, ვიდრე ქალები", "80 წელზე უფროსი ადამიანი ქვეყანაში არ ცხოვრობს",
                                                         "კაცები და ქალები ზუსტად თანაბრად არიან"],
            f"80+ ჯგუფში ქალები {num(f80)}%-ია, კაცები — {num(m80)}%: ქალების სიცოცხლის საშუალო ხანგრძლივობა უფრო მეტია.")

    # ---- bar charts
    letters = ["A", "B", "C", "D", "E"]
    bars = [("მშპ ერთ სულ მოსახლეზე", "ათასი დოლარი"), ("ხორბლის წარმოება", "მლნ ტონა"), ("ტურისტების რაოდენობა", "მლნ კაცი"),
            ("ელექტროენერგიის წარმოება", "მლრდ კვტ·სთ"), ("ტყით დაფარული ფართობი", "ათასი კმ²")]
    for k, (what, unit) in enumerate(bars):
        r = random.Random(f"geo-chart:bar:{k}")
        vals = r.sample([4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 28, 30, 36, 40], 5)
        fig = bar_svg(f"{what} ქვეყნებში A–E", letters, vals, unit)
        hi, lo = vals.index(max(vals)), vals.index(min(vals))
        add("bar", f"{k}:max", fig, f"რომელ ქვეყანაშია მაჩვენებელი („{what}“) ყველაზე მაღალი?", f"ქვეყანა {letters[hi]}",
            [f"ქვეყანა {letters[i]}" for i in (lo, (hi + 1) % 5, (hi + 2) % 5, (hi + 3) % 5)],
            f"ყველაზე მაღალი სვეტი — {letters[hi]}: {num(vals[hi])} {unit}.")
        ratio = vals[hi] / vals[lo]
        add("bar", f"{k}:ratio", fig, "რამდენჯერ აღემატება უდიდესი მაჩვენებელი უმცირესს?", f"{num(round(ratio, 1))}-ჯერ",
            [f"{num(x)}-ჯერ" for x in (vals[hi] - vals[lo], round(ratio + 1, 1), round(ratio * 2, 1), round(max(ratio - 1, 1.5), 1))],
            f"უდიდესი — {letters[hi]} ({num(vals[hi])}), უმცირესი — {letters[lo]} ({num(vals[lo])}); {num(vals[hi])} ÷ {num(vals[lo])} {'=' if abs(ratio * 10 - round(ratio * 10)) < 1e-9 else '≈'} "
            f"{num(round(ratio, 1))}.")

    # ---- line charts (population of a town)
    years = [1960, 1970, 1980, 1990, 2000, 2010, 2020]
    for k in range(4):
        r = random.Random(f"geo-chart:line:{k}")
        v = [r.choice([20, 30, 40, 50])]
        for _ in years[1:]:
            v.append(max(10, v[-1] + r.choice([-15, -10, -5, 5, 10, 15, 20, 25, 30, 40])))
        while len({b - a for a, b in zip(v, v[1:])}) < 6 or max(b - a for a, b in zip(v, v[1:])) == sorted(b - a for a, b in zip(v, v[1:]))[-2]:
            v[r.randrange(1, len(v))] += 5
        fig = line_svg(f"ქალაქ {['K', 'L', 'M', 'N'][k]}-ს მოსახლეობა", years, v, "ათასი კაცი")
        d = [b - a for a, b in zip(v, v[1:])]
        best = d.index(max(d))
        per = lambda i: f"{years[i]}–{years[i + 1]}"  # noqa: E731
        add("line", f"{k}:fast", fig, "რომელ ათწლეულში გაიზარდა მოსახლეობა ყველაზე მეტად?", per(best),
            [per(i) for i in sorted(range(6), key=lambda i: d[i]) if i != best],
            f"ზრდა ყველაზე დიდია {per(best)} წლებში: {num(v[best])} → {num(v[best + 1])} ათასი (+{num(d[best])} ათასი).")
        tot = v[-1] - v[0]
        add("line", f"{k}:total", fig, "რამდენით შეიცვალა ქალაქის მოსახლეობა 1960 წლიდან 2020 წლამდე?",
            f"{'+' if tot > 0 else '−' if tot < 0 else ''}{num(abs(tot))} ათასით",
            [f"{'+' if x > 0 else '−'}{num(abs(x))} ათასით" for x in (v[-1], v[-1] + v[0], tot + 10 if tot + 10 else 15, -tot if tot else 5, tot - 10 if tot - 10 else -5)],
            f"2020 წელს — {num(v[-1])} ათასი, 1960 წელს — {num(v[0])} ათასი: {num(v[-1])} − {num(v[0])} = {num(tot)} ათასი.")

    # ---- pie charts (employment by sector)
    pies = [("P", [3, 20, 77]), ("Q", [45, 20, 35]), ("R", [12, 30, 58]), ("S", [62, 12, 26])]
    labels = ["პირველადი სექტორი", "მეორეული სექტორი", "მესამეული სექტორი"]
    for name, vals in pies:
        fig = pie_svg(f"დასაქმებულთა განაწილება სექტორების მიხედვით: ქვეყანა {name}", labels, vals)
        developed = vals[2] >= 55 and vals[0] <= 15
        add("pie", f"{name}:type", fig, f"დიაგრამის მიხედვით, რომელი ქვეყანაა სავარაუდოდ {name}?",
            "განვითარებული ქვეყანა" if developed else "განვითარებადი, აგრარული ქვეყანა",
            ["განვითარებადი, აგრარული ქვეყანა" if developed else "განვითარებული ქვეყანა", "ნავთობის მომპოვებელი ქვეყანა, რომელსაც მომსახურება არ აქვს",
             "ქვეყანა, სადაც მრეწველობა საერთოდ არ არის"],
            f"მომსახურებაში (მესამეული სექტორი) დასაქმებულია {vals[2]}%, სოფლის მეურნეობაში (პირველადი) — {vals[0]}%: "
            + ("მომსახურების დიდი და სოფლის მეურნეობის მცირე წილი განვითარებული ქვეყნის ნიშანია." if developed else
               "სოფლის მეურნეობის დიდი წილი განვითარებადი, აგრარული ქვეყნის ნიშანია."))
        add("pie", f"{name}:sum", fig, f"დასაქმებულთა რა წილი მოდის {name} ქვეყანაში მრეწველობასა და მომსახურებაზე ერთად?",
            f"{vals[1] + vals[2]}%", [f"{x}%" for x in (vals[0] + vals[1], vals[0] + vals[2], 100, vals[2] - vals[1] if vals[2] != vals[1] else 7)],
            f"მეორეული + მესამეული = {vals[1]}% + {vals[2]}% = {vals[1] + vals[2]}% (ანუ 100% − {vals[0]}%).")
    return out
