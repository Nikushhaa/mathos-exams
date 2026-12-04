"""Phase 6: explaining mistakes and writing solutions the national-exam way.

* :func:`diagnose` — when an answer is wrong, recognise a *typical* mistake
  (a misconception) and explain why it is wrong. Generator-specific catalogues
  are tried first (e.g. adding numerators and denominators of fractions), then
  generic patterns that apply to any numeric answer (wrong sign, forgotten ½,
  forgotten π, root not taken, complementary angle, one root lost …).
  A diagnosis is offered only when the student's answer *equals* the value the
  misconception produces — never as a guess.
* :func:`writeup` — the exam write-up: მოცემულია / საპოვნელია / ფორმულა /
  ამოხსნა / პასუხი, built from the problem and its solution steps.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

import sympy as sp

from mathos.generators.base import Problem
from mathos.mathcore.answers import (AnswerParseError, check_answer, normalize_text, parse_expression, parse_rational,
                                     split_list, strip_assignment)


@dataclass(frozen=True)
class Diagnosis:
    id: str
    title_ka: str
    explanation_ka: str

    def to_dict(self) -> dict[str, str]:
        return {"id": self.id, "title_ka": self.title_ka, "explanation_ka": self.explanation_ka}


Candidate = tuple[Any, Diagnosis]          # (value the misconception produces, its explanation)


# ------------------------------------------------------------------ helpers
def _value(text: str) -> sp.Expr | None:
    """The student's single answer as an exact SymPy number (None if not a number)."""
    t = strip_assignment(normalize_text(text))
    q = parse_rational(t)
    if q is not None:
        return sp.Rational(q.numerator, q.denominator)
    try:
        expr = parse_expression(t)
    except AnswerParseError:
        return None
    return expr if not expr.free_symbols else None


def _equals(a: Any, b: Any) -> bool:
    try:
        diff = complex(sp.N(sp.sympify(a) - sp.sympify(b), 30))
    except (TypeError, ValueError):
        return False
    scale = max(1.0, abs(complex(sp.N(sp.sympify(b), 30))))
    return abs(diff) < 1e-9 * scale


def _answer(p: Problem) -> sp.Expr:
    return sp.sympify(p.answer.value)


# ------------------------------------------------------- specific catalogues
def _fraction_add(p: Problem) -> list[Candidate]:
    terms = p.data.get("terms", [])
    if len(terms) < 2:
        return []
    num = sum(sgn * n for sgn, n, _ in terms)
    den = sum(sgn * d for sgn, _, d in terms)     # the same "across" operation applied to the denominators
    if den == 0:
        return []
    return [(sp.Rational(num, den), Diagnosis(
        "fractions-add-across", "მრიცხველები და მნიშვნელები ცალ-ცალკე შეკრიბე (გამოაკელი)",
        "წილადების შეკრებისას მნიშვნელები არ იკრიბება: 1/2 + 1/3 ≠ 2/5. ჯერ წილადები საერთო მნიშვნელზე "
        "მიიყვანე, შემდეგ შეკრიბე (ან გამოაკელი) მხოლოდ მრიცხველები."))]


def _percent(p: Problem) -> list[Candidate]:
    d = p.data
    out: list[Candidate] = []
    if d.get("type") == "change":
        old, new = d["old"], d["new"]
        out.append((sp.Rational(new - old, new) * 100, Diagnosis(
            "percent-wrong-base", "პროცენტი ახალი მნიშვნელობიდან გამოთვალე",
            "ცვლილების პროცენტი ყოველთვის ითვლება საწყისი (ძველი) მნიშვნელობიდან: (ახალი − ძველი) / ძველი · 100%.")))
    if d.get("type") == "chain":
        A, pp, q = d["A"], d["p"], d["q"]
        out.append((A * (1 + sp.Rational(pp + q, 100)), Diagnosis(
            "percent-add-chain", "თანმიმდევრული პროცენტები უბრალოდ შეკრიბე",
            "მეორე ცვლილება ითვლება უკვე შეცვლილი რიცხვიდან, არა საწყისიდან. ამიტომ +p% და შემდეგ +q% "
            "ნიშნავს გამრავლებას (1 + p/100)(1 + q/100)-ზე და არა (1 + (p + q)/100)-ზე.")))
    if d.get("type") == "original":
        B, pp = d["B"], d["p"]
        out.append((B * (1 - sp.Rational(pp, 100)), Diagnosis(
            "percent-reverse", "საწყისი რიცხვის პოვნისას პროცენტი გამოაკელი",
            "თუ რიცხვი p%-ით გაიზარდა, ახალი = საწყისი · (1 + p/100). საწყისის საპოვნელად ვყოფთ (1 + p/100)-ზე; "
            "ახალი რიცხვიდან p%-ის გამოკლება სხვა პასუხს იძლევა, რადგან პროცენტი სხვა რიცხვიდან ითვლება.")))
    return out


def _gcd_lcm(p: Problem) -> list[Candidate]:
    nums = p.data.get("nums", [])
    if not nums:
        return []
    other = sp.ilcm(*nums) if p.data.get("kind") == "gcd" else sp.gcd_list(nums)
    return [(other, Diagnosis("gcd-lcm-swap", "უსგ და უსჯ ერთმანეთში აგერია",
                              "უსგ — უდიდესი საერთო გამყოფი (ყველა რიცხვს ყოფს, ამიტომ არ აღემატება უმცირესს). "
                              "უსჯ — უმცირესი საერთო ჯერადი (ყველა რიცხვზე იყოფა, ამიტომ არანაკლებია უდიდესისა)."))]


def _motion(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("kind") == "avg":
        return [(sp.Rational(d["v1"] + d["v2"], 2), Diagnosis(
            "avg-speed-mean", "სიჩქარეების საშუალო არითმეტიკული აიღე",
            "საშუალო სიჩქარე = მთელი გზა / მთელი დრო. ნელი სიჩქარით მოძრაობა მეტ დროს გრძელდება, ამიტომ "
            "საშუალო სიჩქარე სიჩქარეების საშუალო არითმეტიკულზე ნაკლებია."))]
    if d.get("kind") == "towards":
        return [(sp.Rational(d["S"], abs(d["v1"] - d["v2"])) if d["v1"] != d["v2"] else None, Diagnosis(
            "towards-difference", "სიჩქარეები გამოაკელი",
            "როცა ობიექტები ერთმანეთისკენ მოძრაობენ, მათ შორის მანძილი ორივე სიჩქარით მცირდება — "
            "დაახლოების სიჩქარე სიჩქარეების ჯამია."))]
    return []


def _work(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("kind") != "together":
        return []
    a, b = d["a"], d["b"]
    return [(sp.Rational(a + b, 2), Diagnosis(
        "work-average-times", "დროების საშუალო აიღე",
        "ერთად მუშაობისას იკრიბება მწარმოებლურობები (1/t₁ + 1/t₂), არა დროები. ერთად ყოველთვის უფრო სწრაფად "
        "ამთავრებენ, ვიდრე თითოეული ცალ-ცალკე.")),
        (sp.Integer(a + b), Diagnosis(
            "work-add-times", "დროები შეკრიბე",
            "ორი მუშა ერთად ნაკლებ დროს ხარჯავს, ვიდრე ცალკე — დროების შეკრება არ შეიძლება. "
            "შეკრიბე მწარმოებლურობები: 1/t₁ + 1/t₂."))]


def _mixture(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("kind") != "mix":
        return []
    (m1, m2), (p1, p2) = d["m"], d["p"]
    if m1 == m2:
        return []
    return [(sp.Rational(p1 + p2, 2), Diagnosis(
        "mixture-mean", "კონცენტრაციების საშუალო აიღე",
        "კონცენტრაციების საშუალო არითმეტიკული სწორია მხოლოდ ტოლი მასების შემთხვევაში. ზოგადად დაითვალე "
        "სუფთა ნივთიერება თითოეულში, შეკრიბე და გაყავი ხსნარების ჯამურ მასაზე."))]


def _pythagoras(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("kind") == "leg":
        return [(sp.sqrt(d["a"] ** 2 + d["c"] ** 2), Diagnosis(
            "pyth-add-for-leg", "კათეტის პოვნისას კვადრატები შეკრიბე",
            "ჰიპოტენუზა უდიდესი გვერდია: c² = a² + b². კათეტისთვის ვაკლებთ: b² = c² − a².")),
                (sp.Integer(d["c"] - d["a"]), Diagnosis(
                    "pyth-linear", "გვერდები გამოაკელი კვადრატების გარეშე",
                    "პითაგორას თეორემა გვერდების კვადრატებს აკავშირებს: b = √(c² − a²), არა c − a."))]
    if d.get("kind") == "seg":
        (x1, y1), (x2, y2) = d["pts"]
        return [(sp.Integer(abs(x2 - x1) + abs(y2 - y1)), Diagnosis(
            "pyth-linear-sum", "გვერდები შეკრიბე კვადრატების გარეშე",
            "ჰიპოტენუზა კათეტების ჯამი არ არის (სამკუთხედის უტოლობით ის ჯამზე ნაკლებია): c = √(a² + b²)."))]
    return []


def _circle(p: Problem) -> list[Candidate]:
    d = p.data
    r = d.get("r")
    if r is None:
        return []
    if d.get("kind") == "C":
        return [(sp.pi * r * r, Diagnosis("circle-area-for-length", "წრის ფართობი გამოთვალე",
                                          "წრეწირის სიგრძე C = 2πR (ხაზის სიგრძე), ფართობი კი S = πR² (სიბრტყის ნაწილი)."))]
    if d.get("kind") == "S":
        return [(2 * sp.pi * r, Diagnosis("circle-length-for-area", "წრეწირის სიგრძე გამოთვალე",
                                          "წრის ფართობი S = πR², ხოლო 2πR წრეწირის სიგრძეა.")),
                (sp.pi * (2 * r) ** 2, Diagnosis("circle-diameter-as-radius", "დიამეტრი ჩასვი რადიუსის ნაცვლად",
                                                 "ფორმულაში S = πR² დგას რადიუსი — დიამეტრის ნახევარი."))]
    return []


def _sphere(p: Problem) -> list[Candidate]:
    d = p.data
    r = d.get("r")
    if r is None:
        return []
    if d.get("kind") == "V":
        return [(4 * sp.pi * r ** 2, Diagnosis("sphere-area-for-volume", "სფეროს ფართობი გამოთვალე",
                                              "ბირთვის მოცულობა V = 4/3·πR³, ხოლო 4πR² სფეროს ფართობია."))]
    if d.get("kind") == "S":
        return [(sp.Rational(4, 3) * sp.pi * r ** 3, Diagnosis("sphere-volume-for-area", "მოცულობა გამოთვალე",
                                                             "სფეროს ფართობი S = 4πR², ხოლო 4/3·πR³ ბირთვის მოცულობაა."))]
    return []


def _law_of_cosines(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("kind") not in ("sas", "sas2") or d.get("ang") not in (60, 120, 45, 135, 30, 150):
        return []
    a, b = d["a"], d["b"]
    cos = sp.cos(sp.rad(d["ang"]))
    wrong_sq = a * a + b * b + 2 * a * b * cos          # sign of the cosine term flipped
    plain_sq = a * a + b * b                           # cosine term forgotten
    val = (lambda s: sp.sqrt(s)) if d["kind"] == "sas" else (lambda s: s)
    return [(val(wrong_sq), Diagnosis(
        "cos-term-sign", "კოსინუსიანი წევრის ნიშანი შეგეშალა",
        "c² = a² + b² − 2ab·cos γ. ბლაგვი კუთხის კოსინუსი უარყოფითია, ამიტომ „− 2ab·cos γ“ მაშინ მატებს: "
        "მაგ. cos 120° = −½ ⇒ c² = a² + b² + ab.")),
            (val(plain_sq), Diagnosis(
                "cos-term-missing", "კოსინუსიანი წევრი დაგავიწყდა",
                "c² = a² + b² მხოლოდ მართი კუთხისთვისაა სწორი (cos 90° = 0). სხვა კუთხეებისთვის აუცილებელია − 2ab·cos γ."))]


def _probability(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("kind") == "urn2":
        r, b = d["r"], d["b"]
        return [(sp.Rational(r, r + b) ** 2, Diagnosis(
            "prob-with-replacement", "ბურთი თითქოს დააბრუნე",
            "პირველი ბურთის ამოღების შემდეგ ყუთში ერთით ნაკლები ბურთია (და ერთით ნაკლები წითელი). "
            "ალბათობა: r/n · (r − 1)/(n − 1)."))]
    if d.get("kind") == "coins":
        n = d["n"]
        return [(sp.Rational(1, 2 ** n), Diagnosis(
            "prob-complement-forgot", "საწინააღმდეგო ხდომილების ალბათობა გამოთვალე",
            "(1/2)ⁿ — ეს არის ალბათობა, რომ გერბი არცერთხელ არ მოვა. „ერთხელ მაინც“ = 1 − (1/2)ⁿ."))]
    return []


def _statistics(p: Problem) -> list[Candidate]:
    d = p.data
    xs = d.get("data", [])
    if d.get("kind") == "median" and xs:
        n = len(xs)
        unsorted = xs[n // 2] if n % 2 else sp.Rational(xs[n // 2 - 1] + xs[n // 2], 2)
        if sorted(xs) != xs:
            return [(unsorted, Diagnosis("median-unsorted", "რიცხვები არ დაალაგე",
                                         "მედიანა შუა მნიშვნელობაა ზრდადობით დალაგებულ რიგში. ჯერ დაალაგე, შემდეგ აიღე შუა ელემენტი."))]
    if d.get("kind") == "weighted" and xs:
        vals = sorted(set(xs))
        if len(vals) == 2:
            return [(sp.Rational(vals[0] + vals[1], 2), Diagnosis(
                "weighted-mean", "საშუალოები უბრალოდ გაასაშუალოე",
                "კლასები სხვადასხვა ზომისაა: საერთო საშუალო = ყველა ქულის ჯამი / ყველა მოსწავლის რაოდენობა."))]
    return []


def _vieta(p: Problem) -> list[Candidate]:
    d = p.data
    if d.get("want") == "sum":
        A, B, _ = d["coefs"]
        return [(sp.Rational(B, A), Diagnosis("vieta-sign", "ჯამს ნიშანი შეუცვალე",
                                             "ვიეტის თეორემით x₁ + x₂ = −b/a — მინუს ნიშნით, ხოლო x₁·x₂ = c/a."))]
    return []


SPECIFIC: dict[str, Callable[[Problem], list[Candidate]]] = {
    "fraction-add-sub": _fraction_add, "percent-problems": _percent, "gcd-lcm": _gcd_lcm,
    "motion-problem": _motion, "work-problem": _work, "mixture-problem": _mixture, "pythagoras": _pythagoras,
    "circle-measures": _circle, "sphere": _sphere, "law-of-cosines": _law_of_cosines,
    "probability": _probability, "statistics": _statistics, "vieta": _vieta,
}


# ------------------------------------------------------------ generic patterns
def _generic_number(p: Problem, user: sp.Expr) -> Diagnosis | None:
    ans = _answer(p)
    fmt = p.answer_format
    if ans != 0 and _equals(user, -ans):
        return Diagnosis("sign", "ნიშანი შეგეშალა",
                         "პასუხის სიდიდე სწორია, ნიშანი — არა. ხშირი მიზეზი: წევრის მეორე მხარეს გადატანისას ნიშანი "
                         "არ შეიცვალა, ან უარყოფით რიცხვზე გამრავლება/გაყოფა. გადახედე ნიშნებს ნაბიჯ-ნაბიჯ.")
    if fmt == "degrees":
        if 0 < ans < 180 and _equals(user, 180 - ans):
            return Diagnosis("supplementary", "მოსაზღვრე კუთხე იპოვე",
                             "შენი პასუხი და სწორი პასუხი ერთად 180°-ს იძლევა — ეს მოსაზღვრე კუთხეა. "
                             "ნახაზზე ზუსტად მონიშნე, რომელი კუთხეა საძიებელი.")
        if 0 < ans < 90 and _equals(user, 90 - ans):
            return Diagnosis("complementary", "დამატებითი (90°-მდე) კუთხე იპოვე",
                             "შენი პასუხი და სწორი პასუხი ერთად 90°-ს იძლევა. შეამოწმე, რომელი კუთხე ითხოვება.")
    if ans.has(sp.pi) and _equals(user, ans / sp.pi):
        return Diagnosis("pi-missing", "π დაგავიწყდა",
                         "რიცხვითი კოეფიციენტი სწორია, მაგრამ პასუხი π-ს შეიცავს: მაგ. 9π და არა 9.")
    if ans != 0 and _equals(user, 2 * ans):
        return Diagnosis("double", "პასუხი ორჯერ მეტია სწორზე",
                         "ხშირად ეს ნიშნავს, რომ დაგავიწყდა ½ (მაგ. სამკუთხედის ფართობში S = ah/2) "
                         "ან რაღაც ორჯერ ჩათვალე. გადახედე ფორმულას.")
    if ans != 0 and _equals(user, ans / 2):
        return Diagnosis("half", "პასუხი ორჯერ ნაკლებია სწორზე",
                         "შესაძლოა ზედმეტად გაყავი 2-ზე, ან დიამეტრის ნაცვლად რადიუსი (ან პირიქით) აიღე. გადახედე ფორმულას.")
    if ans.is_positive and not ans.is_Integer and ans.is_algebraic and _equals(user, ans ** 2) and not ans.has(sp.pi):
        return Diagnosis("root-not-taken", "ბოლოს ფესვი არ ამოიღე",
                         "შენ იპოვე საძიებელი სიდიდის კვადრატი (მაგ. c²). ბოლო ნაბიჯი — კვადრატული ფესვის ამოღება.")
    if ans.is_positive and ans != 1 and _equals(user, ans ** 2):
        return Diagnosis("root-not-taken", "ბოლოს ფესვი არ ამოიღე",
                         "შენი პასუხი სწორის კვადრატია: შესაძლოა იპოვე c² და ფესვი არ ამოიღე.")
    if ans not in (0, 1, -1) and _equals(user, 1 / ans):
        return Diagnosis("reciprocal", "შებრუნებული სიდიდე იპოვე",
                         "პასუხი სწორის შებრუნებულია (a/b ნაცვლად b/a). შეამოწმე, რას ყოფ რაზე — მაგ. tg = მოპირდაპირე / მიმდებარე.")
    if ans != 0 and (_equals(user, ans * 100) or _equals(user, ans / 100)):
        return Diagnosis("percent-scale", "პროცენტი და ათწილადი აგერია",
                         "პასუხი 100-ჯერ განსხვავდება სწორისგან. გახსოვდეს: 25% = 0,25 = 25/100. შეამოწმე, რა ერთეულით ითხოვება პასუხი.")
    if p.answer_format == "integer" and ans.is_Integer and (_equals(user, ans + 1) or _equals(user, ans - 1)) \
            and p.topic_id in ("inequalities", "combinatorics", "quadrilaterals", "trig-equations", "arithmetic-progression"):
        return Diagnosis("off-by-one", "ერთით აგცდა",
                         "ასეთი შეცდომა ჩვეულებრივ საზღვრებთანაა: მკაცრი (<) და არამკაცრი (≤) უტოლობა, "
                         "პირველი/ბოლო ელემენტის ჩათვლა. შეამოწმე ბოლოები ცალ-ცალკე.")
    return None


def _generic_set(p: Problem, user_text: str) -> Diagnosis | None:
    correct = [sp.sympify(v) for v in p.answer.value.split(";")]
    vals = []
    for part in split_list(user_text):
        v = _value(part)
        if v is None:
            return None
        vals.append(v)
    hit = [any(_equals(v, c) for c in correct) for v in vals]
    found = [any(_equals(v, c) for v in vals) for c in correct]
    if vals and all(hit) and not all(found):
        return Diagnosis("lost-root", "ამონახსნი დაკარგე",
                         "შენი მნიშვნელობები სწორია, მაგრამ ყველა არ არის. კვადრატულ და მოდულიან განტოლებებს ხშირად ორი "
                         "ამონახსნი აქვს (მაგ. x² = 9 ⇒ x = ±3). გადახედე ყველა შემთხვევას.")
    if vals and all(found) and not all(hit):
        return Diagnosis("extra-root", "ზედმეტი მნიშვნელობა ჩაწერე",
                         "ყველა სწორი ამონახსნი გაქვს, მაგრამ ზედმეტიც. ჩასმით შეამოწმე თითოეული — ზოგი შეიძლება "
                         "„უცხო ფესვი“ იყოს (დასაშვებ მნიშვნელობებს გარეთ ან მოდულის პირობას არ აკმაყოფილებს).")
    if vals and len(vals) == len(correct) and all(any(_equals(-v, c) for c in correct) for v in vals):
        return Diagnosis("roots-sign", "ფესვების ნიშნები შეგეშალა",
                         "მამრავლი (x − a) ნულია, როცა x = a (და არა −a). მაგ. (x − 3)(x + 2) = 0 ⇒ x = 3 ან x = −2.")
    return None


def _generic_tuple(p: Problem, user_text: str) -> Diagnosis | None:
    correct = [sp.sympify(v) for v in p.answer.value.split(";")]
    parts = split_list(user_text)
    if len(parts) != len(correct) or len(parts) != 2:
        return None
    vals = [_value(x) for x in parts]
    if None in vals:
        return None
    if _equals(vals[0], correct[1]) and _equals(vals[1], correct[0]) and not _equals(correct[0], correct[1]):
        return Diagnosis("tuple-swapped", "მნიშვნელობების რიგი აგერია",
                         "ორივე რიცხვი სწორია, მაგრამ ადგილები გაცვლილია. პასუხი ჩაწერე ზუსტად მოთხოვნილი რიგით (მაგ. x; y).")
    return None


def diagnose(p: Problem, user_text: str) -> Diagnosis | None:
    """Explain a wrong answer if it matches a known misconception (None otherwise)."""
    if check_answer(p.answer, user_text).correct:
        return None
    kind = p.answer.kind
    if kind == "set":
        return _generic_set(p, user_text)
    if kind == "tuple":
        return _generic_tuple(p, user_text)
    if kind != "number":
        return None
    user = _value(user_text)
    if user is None:
        return None
    for value, diag in SPECIFIC.get(p.generator_id, lambda _p: [])(p):
        if value is not None and not _equals(value, _answer(p)) and _equals(user, value):
            return diag
    return _generic_number(p, user)


def candidates(p: Problem) -> list[Candidate]:
    """Specific misconception values for a problem (used by tests)."""
    return [(v, d) for v, d in SPECIFIC.get(p.generator_id, lambda _p: [])(p) if v is not None]


# ---------------------------------------------------------------- write-up
_QUESTION = re.compile(r"^(იპოვე|გამოთვალე|ამოხსენი|რამდენი|რისი|რა |რომელ|რამდენ|გამოსახე|ჩაწერე|c-ს|იპოვეთ)")


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+(?=[^\s])", text.strip())
    return [s.strip() for s in parts if s.strip()]


def writeup(p: Problem) -> dict[str, Any]:
    """National-exam write-up: მოცემულია / საპოვნელია / ფორმულა / ამოხსნა / პასუხი."""
    sents = _sentences(p.prompt_ka)
    q_idx = next((i for i, s in enumerate(sents) if _QUESTION.match(s) or s.endswith("?")), len(sents) - 1)
    given_text = [s.rstrip(".") for i, s in enumerate(sents) if i != q_idx]
    question = sents[q_idx] if sents else p.prompt_ka
    q = question.rstrip(".:?").strip()
    extra = ""
    if ": " in q and _QUESTION.match(q):             # "იპოვე მედიანა: 2; 13; 9" → data after the colon
        q, extra = q.split(": ", 1)
    if q.startswith("იპოვე "):
        find = q[len("იპოვე "):]
    elif q.startswith("ამოხსენი"):
        find = {"set": "განტოლების ყველა ამონახსნი", "tuple": "სისტემის ამონახსნი (x; y)"}.get(
            p.answer.kind, "უცნობის მნიშვნელობა")
    elif q.startswith("გამოთვალე"):
        find = "გამოსახულების მნიშვნელობა"
    else:
        find = q
    if extra:
        given_text.append(extra)
    given: list[dict[str, str | None]] = [{"text_ka": t, "latex": None} for t in given_text]
    if p.prompt_latex:
        given.append({"text_ka": "", "latex": p.prompt_latex})
    if not given:
        given.append({"text_ka": question.rstrip("."), "latex": None})
    formula = p.hints[1] if len(p.hints) > 1 else None
    body = [s for s in p.steps if not s.text_ka.startswith("პასუხი")]
    return {
        "given": given,
        "find_ka": find,
        "formula": {"text_ka": formula.text_ka, "latex": formula.latex} if formula else None,
        "solution": [s.to_dict() for s in body],
        "answer_latex": p.answer_latex,
    }

