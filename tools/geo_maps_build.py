"""Builds content/geography/maps/*.svg and content/geography/maps.json — the map and nomenclature task (stage g3).

Usage:  python tools/geo_maps_build.py <folder with Natural Earth shapefiles>

Uses the same renderer as the history maps (tools/hi_maps_engine.py) and the Natural Earth layers ne_10m_land,
ne_50m_land, ne_50m_lakes, ne_10m/ne_50m_rivers_lake_centerlines, ne_50m_admin_0_countries and
ne_10m_admin_1_states_provinces (public domain, https://www.naturalearthdata.com). Coasts, lakes, the big rivers,
country and Georgian region shapes are real; the smaller Georgian rivers are drawn schematically through known points
(the maps say so). Objects are marked with numbers and not named — like a contour map; every map has six closed
questions ("what is number N?" / "which number marks X?"). Written for the app; nothing is copied from NAEC tests.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

from shapely.geometry import Point

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hi_maps_engine import NE, RIVER, Map  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "content" / "geography"
GREEN, YELLOW, ORANGE, BLUE, PURPLE, RED, PINK, TEAL = ("#bfe0b0", "#f6e6a0", "#f7cfa4", "#bcd3ee", "#d9c8ec", "#f0b7ae",
                                                       "#f5cbe0", "#b5e0da")
GEO_FILL = "#f6e6a0"
WORLD = (-170.0, -56.0, 180.0, 80.0)
GEORGIA = (39.8, 40.95, 46.9, 43.7)


def M(num, name, at, note, kind="none", cat="", check=None):
    """A numbered object. check: 'land' | 'water' | 'georgia' | ('river', NE name) | ('admin1', name) | None."""
    return dict(num=num, name=name, at=at, note=note, kind=kind, cat=cat, check=check)


MAPS: list[dict] = []


def add(map_: Map, topic: str, title: str, markers: list[dict], questions: list, extra: dict | None = None) -> None:
    MAPS.append(dict(map=map_, topic=topic, title=title, markers=markers, questions=questions, extra=extra or {}))


def georgia_base(mid: str, title: str, subtitle: str) -> Map:
    m = Map(mid, GEORGIA, title, subtitle, width=1000, res="10m", rivers={"Kura": ""})
    m.regions = [dict(label="georgia", countries=["Georgia"], fill=GEO_FILL, opacity=0.9, stroke="#7a6a3a", stroke_width=1.4)]
    m.labels = [dict(at=(40.6, 42.15), text="შავი ზღვა", size=16, italic=True, spacing=2),
                dict(at=(44.2, 43.45), text="რუსეთი", size=13, color="#6b6b6b"),
                dict(at=(42.3, 41.12), text="თურქეთი", size=13, color="#6b6b6b"),
                dict(at=(44.6, 41.07), text="სომხეთი", size=13, color="#6b6b6b"),
                dict(at=(46.45, 41.02), text="აზერბაიჯანი", size=13, color="#6b6b6b")]
    m.title_at = "tr"
    return m


def river(pts):
    return dict(pts=pts, color=RIVER, width=1.8, smooth=True)


# ===================================================================== 1. continents and oceans
m = Map("world-oceans", WORLD, "მსოფლიო ოკეანე და კონტინენტები", "კონტურული რუკა: ობიექტები ციფრებითაა აღნიშნული", width=1000, simplify=2.2)
m.lines = [dict(pts=[(-170, 0), (180, 0)], color="#9aa9b6", width=1, dashed=True)]
m.labels = [dict(at=(-163, 2.5), text="ეკვატორი", size=10, color="#6b7c8c", italic=True)]
m.title_at = "bl"
add(m, "hydrosphere", "ოკეანეები და კონტინენტები", [
    M(1, "წყნარი ოკეანე", (-140, -5), "ამერიკასა და აზია-ავსტრალიას შორის — უდიდესი და ყველაზე ღრმა ოკეანე", cat="ocean", check="water"),
    M(2, "ატლანტის ოკეანე", (-32, 12), "ამერიკასა და ევროპა-აფრიკას შორის", cat="ocean", check="water"),
    M(3, "ინდოეთის ოკეანე", (78, -22), "აფრიკას, აზიასა და ავსტრალიას შორის", cat="ocean", check="water"),
    M(4, "ჩრდილოეთ ყინულოვანი ოკეანე", (165, 74.5), "ჩრდილოეთ პოლუსის გარშემო, ევრაზიისა და ჩრდილოეთ ამერიკის ჩრდილოეთით — უმცირესი ოკეანე",
      cat="ocean", check="water"),
    M(5, "ევრაზია", (95, 52), "უდიდესი კონტინენტი — ევროპა და აზია", cat="land", check="land"),
    M(6, "აფრიკა", (20, 5), "კონტინენტი, რომელსაც ეკვატორი თითქმის შუაზე კვეთს", cat="land", check="land"),
    M(7, "სამხრეთ ამერიკა", (-60, -12), "ამერიკის სამხრეთი ნაწილი, პანამის ყელის სამხრეთით", cat="land", check="land"),
    M(8, "ავსტრალია", (134, -25), "უმცირესი კონტინენტი, მთლიანად სამხრეთ ნახევარსფეროში", cat="land", check="land"),
    M(9, "ჩრდილოეთ ამერიკა", (-100, 47), "ამერიკის ჩრდილოეთი ნაწილი", cat="land", check="land"),
], [("what", 1), ("which", 3), ("what", 4), ("what", 7), ("which", 8),
    ("custom", "რომელი ოკეანე მდებარეობს რუკაზე ციფრებით 6-სა და 8-ს შორის?", "ინდოეთის ოკეანე",
     ["ატლანტის ოკეანე", "წყნარი ოკეანე", "ჩრდილოეთ ყინულოვანი ოკეანე"],
     "6 — აფრიკაა, 8 — ავსტრალია; მათ შორის ინდოეთის ოკეანეა (ციფრი 3).")])

# ===================================================================== 2. mountains
m = Map("world-mountains", WORLD, "მსოფლიოს მთიანეთები", "კონტურული რუკა: მთიანეთები ციფრებითაა აღნიშნული", width=1000, simplify=2.2)
m.title_at = "bl"
m.legend = [dict(type="peak", text="მთიანეთი (ციფრი — ნომერი)")]
m.legend_at = "br"
add(m, "lithosphere", "მსოფლიოს მთიანეთები", [
    M(1, "ჰიმალაი", (84, 28.6), "აზიაში, ინდოსტანის ჩრდილოეთით; აქაა ჯომოლუნგმა (ევერესტი)", kind="peak", cat="mt", check="land"),
    M(2, "ანდები", (-68.5, -23), "სამხრეთ ამერიკის დასავლეთ სანაპიროს გასწვრივ — ყველაზე გრძელი მთიანი სისტემა ხმელეთზე", kind="peak", cat="mt", check="land"),
    M(3, "კლდოვანი მთები", (-110, 43), "ჩრდილოეთ ამერიკის დასავლეთ ნაწილში (კორდილიერების ნაწილი)", kind="peak", cat="mt", check="land"),
    M(4, "ალპები", (10, 46.5), "ევროპის ცენტრში; უმაღლესი მწვერვალი — მონბლანი", kind="peak", cat="mt", check="land"),
    M(5, "ურალი", (59.5, 60), "ევროპისა და აზიის საზღვარზე, მერიდიანის გასწვრივ", kind="peak", cat="mt", check="land"),
    M(6, "ატლასი", (-5, 32.5), "აფრიკის ჩრდილო-დასავლეთში", kind="peak", cat="mt", check="land"),
    M(7, "კავკასიონი", (43.5, 42.9), "შავ და კასპიის ზღვებს შორის", kind="peak", cat="mt", check="land"),
    M(8, "დიდი წყალგამყოფი ქედი", (149, -29), "ავსტრალიის აღმოსავლეთ სანაპიროს გასწვრივ", kind="peak", cat="mt", check="land"),
], [("what", 2), ("which", 5), ("what", 4), ("which", 1), ("what", 8),
    ("custom", "რომელი ციფრით აღნიშნული მთები გადაჭიმულია მერიდიანის გასწვრივ — ჩრდილოეთიდან სამხრეთისკენ — ევროპისა და აზიის საზღვარზე?",
     "5", ["4", "6", "8"],
     "ურალის მთები (5) მერიდიანის გასწვრივ გადაჭიმული და ევროპისა და აზიის საზღვრის ტრადიციული ხაზია; ალპები (4) ევროპაშია, ატლასი (6) — აფრიკაში, "
     "დიდი წყალგამყოფი ქედი (8) — ავსტრალიაში.")])

# ===================================================================== 3. rivers and lakes
m = Map("world-rivers", WORLD, "მსოფლიოს დიდი მდინარეები და ტბები", "კონტურული რუკა: ობიექტები ციფრებითაა აღნიშნული", width=1000, simplify=2.2,
        rivers={"Nile": "", "Bahr el Jebel": "", "El Bahr el Abyad": "", "Amazonas": "", "Ucayali": "", "Mississippi": "", "Missouri": "",
                "Chang Jiang": "", "Yangtze": "", "Jinsha": "", "Ob": "", "Irtysh": "", "Danube": "", "Donau": "", "Congo": "",
                "Lualaba": "", "Mekong": "", "Lena": "", "Paraná": ""})
m.title_at = "bl"
add(m, "hydrosphere", "დიდი მდინარეები და ტბები", [
    M(1, "ნილოსი", (32.7, 26.0), "აფრიკის ჩრდილო-აღმოსავლეთში, ხმელთაშუა ზღვაში ჩაედინება — ყველაზე გრძელი მდინარე", cat="river",
      check=("river", ("Nile",))),
    M(2, "ამაზონი", (-60, -3.1), "სამხრეთ ამერიკაში, ეკვატორის გასწვრივ — ყველაზე წყალუხვი მდინარე", cat="river", check=("river", ("Amazonas",))),
    M(3, "მისისიპი", (-90.1, 35.0), "ჩრდილოეთ ამერიკაში, მექსიკის ყურეში ჩაედინება", cat="river", check=("river", ("Mississippi",))),
    M(4, "იანძი", (114.3, 30.6), "ჩინეთში, აღმოსავლეთ ჩინეთის ზღვაში ჩაედინება — აზიის უგრძესი მდინარე", cat="river",
      check=("river", ("Chang Jiang", "Yangtze"))),
    M(5, "ობი", (82.9, 55.0), "დასავლეთ ციმბირში, ჩრდილოეთ ყინულოვან ოკეანეში ჩაედინება", cat="river", check=("river", ("Ob",))),
    M(6, "დუნაი", (19.0, 47.5), "ევროპაში, შავ ზღვაში ჩაედინება", cat="river", check=("river", ("Danube", "Donau"))),
    M(7, "კონგო", (18.3, 0.0), "ცენტრალურ აფრიკაში — ეკვატორს ორჯერ კვეთს", cat="river", check=("river", ("Congo", "Lualaba"))),
    M(8, "ბაიკალი", (108.0, 53.6), "აღმოსავლეთ ციმბირში — ყველაზე ღრმა ტბა", cat="lake"),
    M(9, "ვიქტორია", (33.0, -1.0), "აღმოსავლეთ აფრიკაში, ეკვატორზე — აფრიკის უდიდესი ტბა, ნილოსის სათავე", cat="lake"),
], [("what", 1), ("which", 2), ("what", 5), ("which", 4), ("what", 8),
    ("custom", "რომელი ციფრით აღნიშნული მდინარე ჩაედინება შავ ზღვაში?", "6", ["1", "3", "5"],
     "შავ ზღვაში დუნაი (6) ჩაედინება; ნილოსი (1) — ხმელთაშუა ზღვაში, მისისიპი (3) — მექსიკის ყურეში, ობი (5) — ჩრდილოეთ ყინულოვან ოკეანეში.")])

# ===================================================================== 4. seas, straits, peninsulas (Europe & Middle East)
m = Map("seas-peninsulas", (-12.0, 13.0, 63.0, 71.5), "ზღვები, სრუტეები და ნახევარკუნძულები", "ევროპა და ახლო აღმოსავლეთი · კონტურული რუკა",
        width=1000, simplify=2.2)
m.title_at = "tr"
add(m, "hydrosphere", "ზღვები, სრუტეები და ნახევარკუნძულები", [
    M(1, "ხმელთაშუა ზღვა", (18.0, 34.5), "ევროპას, აზიასა და აფრიკას შორის", cat="sea", check="water"),
    M(2, "შავი ზღვა", (34.0, 43.3), "ევროპასა და მცირე აზიას შორის; ესაზღვრება საქართველო", cat="sea", check="water"),
    M(3, "წითელი ზღვა", (38.5, 20.5), "აფრიკასა და არაბეთის ნახევარკუნძულს შორის", cat="sea", check="water"),
    M(4, "კასპიის ზღვა", (50.8, 42.0), "მსოფლიოს უდიდესი ტბა, ევროპისა და აზიის საზღვარზე", cat="sea", check="water"),
    M(5, "ბალტიის ზღვა", (19.5, 57.0), "ჩრდილოეთ ევროპაში, სკანდინავიის სამხრეთ-აღმოსავლეთით", cat="sea", check="water"),
    M(6, "გიბრალტარის სრუტე", (-5.6, 35.95), "აერთებს ხმელთაშუა ზღვას ატლანტის ოკეანესთან და ყოფს ევროპას აფრიკისგან", kind="dot", cat="strait"),
    M(7, "არაბეთის ნახევარკუნძული", (45.0, 23.0), "აზიის სამხრეთ-დასავლეთში, წითელ ზღვასა და სპარსეთის ყურეს შორის — უდიდესი ნახევარკუნძული",
      cat="pen", check="land"),
    M(8, "სკანდინავიის ნახევარკუნძული", (15.5, 64.0), "ევროპის ჩრდილოეთში — ნორვეგია და შვედეთი", cat="pen", check="land"),
    M(9, "პირენეის ნახევარკუნძული", (-4.0, 40.0), "ევროპის სამხრეთ-დასავლეთში — ესპანეთი და პორტუგალია", cat="pen", check="land"),
    M(10, "სპარსეთის ყურე", (51.0, 27.0), "არაბეთის ნახევარკუნძულსა და ირანს შორის", cat="sea", check="water"),
], [("what", 3), ("which", 6), ("what", 8), ("which", 10), ("what", 4),
    ("custom", "რომელი ციფრით აღნიშნული ზღვა ესაზღვრება საქართველოს?", "2", ["1", "4", "5"],
     "საქართველო შავი ზღვის (2) აღმოსავლეთ სანაპიროზე მდებარეობს.")],
    extra={"pen": ["აპენინის ნახევარკუნძული", "ბალკანეთის ნახევარკუნძული", "მცირე აზია"], "strait": ["ბოსფორის სრუტე", "დარდანელის სრუტე"]})

# ===================================================================== 5. the largest countries
LARGEST = [("Russia", "რუსეთი", (100, 62)), ("Canada", "კანადა", (-105, 60)), ("United States of America", "აშშ", (-100, 39)),
           ("China", "ჩინეთი", (103, 34)), ("Brazil", "ბრაზილია", (-52, -10)), ("Australia", "ავსტრალია", (134, -25)),
           ("India", "ინდოეთი", (78.5, 22)), ("Argentina", "არგენტინა", (-65, -35)), ("Kazakhstan", "ყაზახეთი", (67, 48)),
           ("Algeria", "ალჟირი", (3, 28))]
m = Map("largest-countries", WORLD, "ფართობით უდიდესი ქვეყნები", "ფერით აღნიშნულია ფართობით 10 უდიდესი ქვეყანა", width=1000, simplify=2.2)
m.regions = [dict(label=en, countries=[en], fill=[GREEN, YELLOW, ORANGE, BLUE, PINK, PURPLE, TEAL, RED, YELLOW, ORANGE][i], opacity=0.95)
             for i, (en, _, _) in enumerate(LARGEST)]
m.title_at = "br"
add(m, "political-map", "ფართობით უდიდესი ქვეყნები", [
    M(i + 1, ka, at, note, cat="country", check=("country", en)) for i, ((en, ka, at), note) in enumerate(zip(LARGEST, [
        "ევრაზიის ჩრდილოეთში — ფართობით უდიდესი ქვეყანა (≈17,1 მლნ კმ²)", "ჩრდილოეთ ამერიკის ჩრდილოეთში", "ჩრდილოეთ ამერიკის შუა ნაწილში",
        "აღმოსავლეთ აზიაში", "სამხრეთ ამერიკის აღმოსავლეთში — კონტინენტის უდიდესი ქვეყანა", "მთელი კონტინენტი ერთი ქვეყანაა",
        "სამხრეთ აზიაში, ინდოსტანის ნახევარკუნძულზე", "სამხრეთ ამერიკის სამხრეთში", "ცენტრალურ აზიაში — უდიდესი ქვეყანა, რომელსაც ზღვაზე გასასვლელი არ აქვს",
        "ჩრდილოეთ აფრიკაში — აფრიკის უდიდესი ქვეყანა"]))],
    [("what", 1), ("which", 5), ("what", 9), ("which", 10), ("what", 7),
     ("custom", "რომელი ციფრით აღნიშნული ქვეყანა მდებარეობს მთლიანად სამხრეთ ნახევარსფეროში?", "8", ["5", "7", "10"],
      "არგენტინა (8) მთლიანად ეკვატორის სამხრეთითაა; ბრაზილიას (5) ჩრდილოეთ ნაწილი ეკვატორს სცდება, ინდოეთი (7) და ალჟირი (10) — ჩრდილოეთ ნახევარსფეროშია.")])

# ===================================================================== 6. Georgia: relief
RIONI = [(43.62, 42.76), (43.45, 42.57), (43.15, 42.52), (42.95, 42.45), (42.82, 42.37), (42.70, 42.27), (42.50, 42.18), (42.34, 42.15),
         (42.0, 42.18), (41.67, 42.17)]
ENGURI = [(43.08, 42.95), (42.85, 43.0), (42.60, 43.03), (42.35, 42.97), (42.10, 42.80), (42.03, 42.68), (41.85, 42.55), (41.56, 42.39)]
ALAZANI = [(45.28, 42.36), (45.27, 42.12), (45.45, 41.99), (45.75, 41.86), (46.08, 41.71), (46.35, 41.53), (46.58, 41.28), (46.78, 41.08)]
CHOROKHI = [(41.86, 40.98), (41.82, 41.18), (41.68, 41.37), (41.62, 41.5), (41.58, 41.6)]
ARAGVI = [(44.52, 42.47), (44.66, 42.3), (44.76, 42.13), (44.72, 41.96), (44.72, 41.84)]
SCHEMATIC_RIVERS = [river(p) for p in (RIONI, ENGURI, ALAZANI, CHOROKHI, ARAGVI)]

m = georgia_base("ge-relief", "საქართველოს რელიეფი", "კონტურული რუკა · ობიექტები ციფრებითაა აღნიშნული")
m.lines = list(SCHEMATIC_RIVERS)
m.legend = [dict(type="peak", text="მწვერვალი"), dict(type="fill", color=GEO_FILL, text="საქართველო")]
m.legend_at = "bl"
add(m, "ge-nature", "საქართველოს რელიეფი", [
    M(1, "შხარა", (43.11, 43.0), "დიდ კავკასიონზე, ზემო სვანეთისა და რაჭის საზღვარზე — საქართველოს უმაღლესი მწვერვალი", kind="peak", cat="peak",
      check="georgia"),
    M(2, "მყინვარწვერი", (44.52, 42.70), "დიდ კავკასიონზე, ყაზბეგის მუნიციპალიტეტში — ჩამქრალი ვულკანი", kind="peak", cat="peak", check="georgia"),
    M(3, "კოლხეთის დაბლობი", (42.05, 42.25), "დასავლეთ საქართველოში, შავი ზღვის სანაპიროზე", cat="plain", check="georgia"),
    M(4, "ლიხის ქედი", (43.52, 42.05), "აკავშირებს დიდ კავკასიონსა და სამხრეთ საქართველოს მთიანეთს; ყოფს დასავლეთ და აღმოსავლეთ საქართველოს",
      cat="ridge", check="georgia"),
    M(5, "ჯავახეთის ზეგანი", (43.6, 41.33), "სამხრეთ საქართველოში — ვულკანური ზეგანი ტბებით", cat="plain", check="georgia"),
    M(6, "ალაზნის ველი", (45.95, 41.8), "კახეთში, კავკასიონის სამხრეთ კალთის ძირას", cat="plain", check="georgia"),
    M(7, "ივრის ზეგანი", (45.55, 41.4), "აღმოსავლეთ საქართველოს სამხრეთ-აღმოსავლეთში — მშრალი ზეგანი", cat="plain", check="georgia"),
    M(8, "შიდა ქართლის ვაკე", (44.1, 41.98), "მტკვრის ზემო წელზე, ლიხის ქედის აღმოსავლეთით", cat="plain", check="georgia"),
], [("what", 1), ("which", 3), ("what", 4), ("which", 5), ("what", 6),
    ("custom", "რომელი ციფრით აღნიშნული ობიექტი ყოფს საქართველოს დასავლეთ და აღმოსავლეთ ნაწილებად?", "4", ["3", "5", "8"],
     "ლიხის ქედი (4) დიდ კავკასიონს სამხრეთ საქართველოს მთიანეთთან აკავშირებს და ჰავურ საზღვარსაც ქმნის.")],
    extra={"peak": ["უშბა", "თეთნულდი"], "ridge": ["თრიალეთის ქედი", "მესხეთის ქედი", "გომბორის ქედი"],
           "plain": ["ელდარის დაბლობი"]})

# ===================================================================== 7. Georgia: waters
m = georgia_base("ge-waters", "საქართველოს შიდა წყლები", "სქემატური რუკა: მდინარეები გამარტივებულია · ობიექტები ციფრებითაა აღნიშნული")
m.lines = list(SCHEMATIC_RIVERS)
m.legend = [dict(type="river", text="მდინარე"), dict(type="lake", text="ტბა ან წყალსაცავი")]
m.legend_at = "bl"
LAKES = dict(kind="lake")
add(m, "ge-nature", "საქართველოს შიდა წყლები", [
    M(1, "მტკვარი", (44.01, 42.03), "აღმოსავლეთ საქართველოს მთავარი მდინარე, კასპიის ზღვის აუზი", cat="river", check="georgia"),
    M(2, "რიონი", (42.62, 42.22), "დასავლეთ საქართველოს მთავარი მდინარე; ქუთაისზე გაივლის და ფოთთან შავ ზღვას ერთვის", cat="river", check="georgia"),
    M(3, "ენგური", (41.95, 42.62), "სვანეთიდან მოედინება; მასზეა ენგურჰესი", cat="river", check="georgia"),
    M(4, "ალაზანი", (45.75, 41.86), "კახეთში; მტკვრის შენაკადი — კასპიის ზღვის აუზი", cat="river", check="georgia"),
    M(5, "ფარავანი", (43.81, 41.45), "ჯავახეთის ზეგანზე — საქართველოს უდიდესი ტბა", kind="lake", cat="lake", check="georgia"),
    M(6, "რიწა", (40.54, 43.47), "აფხაზეთში, კავკასიონის კალთაზე — ღრმა მთის ტბა", kind="lake", cat="lake", check="georgia"),
    M(7, "პალიასტომი", (41.73, 42.12), "ფოთთან, კოლხეთის დაბლობზე", kind="lake", cat="lake", check="georgia"),
    M(8, "ჟინვალის წყალსაცავი", (44.76, 42.13), "მდინარე არაგვზე; თბილისს სასმელი წყლით ამარაგებს", kind="lake", cat="lake", check="georgia"),
], [("what", 2), ("which", 5), ("what", 4), ("which", 8), ("what", 6),
    ("custom", "რომელი ციფრით აღნიშნული მდინარეები მიეკუთვნება კასპიის ზღვის აუზს?", "1 და 4", ["2 და 3", "1 და 2", "3 და 4"],
     "მტკვარი (1) კასპიის ზღვაში ჩაედინება, ალაზანი (4) კი მტკვრის შენაკადია; რიონი (2) და ენგური (3) შავი ზღვის აუზს მიეკუთვნება.")],
    extra={"lake": ["ტაბაწყური", "ბაზალეთი"], "river": ["ჭოროხი", "არაგვი"]})

# ===================================================================== 8. Georgia: regions
REGIONS = [("Abkhazia", "აფხაზეთის ავტონომიური რესპუბლიკა", (41.07, 43.15), GREEN, "სოხუმი"),
           ("Samegrelo-Zemo Svaneti", "სამეგრელო-ზემო სვანეთი", (42.30, 42.60), YELLOW, "ზუგდიდი"),
           ("Guria", "გურია", (42.18, 41.96), PINK, "ოზურგეთი"),
           ("Ajaria", "აჭარის ავტონომიური რესპუბლიკა", (42.05, 41.63), BLUE, "ბათუმი"),
           ("Racha-Lechkhumi-Kvemo Svaneti", "რაჭა-ლეჩხუმი და ქვემო სვანეთი", (43.13, 42.65), PURPLE, "ამბროლაური"),
           ("Imereti", "იმერეთი", (42.95, 42.10), GREEN, "ქუთაისი"),
           ("Samtskhe-Javakheti", "სამცხე-ჯავახეთი", (43.25, 41.52), ORANGE, "ახალციხე"),
           ("Shida Kartli", "შიდა ქართლი", (44.0, 42.15), YELLOW, "გორი"),
           ("Mtskheta-Mtianeti", "მცხეთა-მთიანეთი", (44.75, 42.35), TEAL, "მცხეთა"),
           ("Kvemo Kartli", "ქვემო ქართლი", (44.45, 41.45), PINK, "რუსთავი"),
           ("Tbilisi", "თბილისი", (44.82, 41.73), RED, "თბილისი"),
           ("Kakheti", "კახეთი", (45.85, 41.68), BLUE, "თელავი")]
m = georgia_base("ge-regions", "საქართველოს ადმინისტრაციული დაყოფა", "მხარეები, ავტონომიური რესპუბლიკები და დედაქალაქი")
m.regions = [dict(label=en, admin1=("Georgia", en), fill=col, opacity=0.95, stroke="#5b5b5b", stroke_width=0.9)
             for en, _, _, col, _ in REGIONS]
add(m, "ge-regions", "საქართველოს მხარეები", [
    M(i + 1, ka, at, f"ადმინისტრაციული ცენტრი — {c}" if c != "თბილისი" else "დედაქალაქი", cat="region", check=("admin1", en))
    for i, (en, ka, at, _, c) in enumerate(REGIONS)],
    [("what", 7), ("which", 12), ("what", 5), ("which", 2),
     ("custom", "რომელი ციფრით აღნიშნული მხარის ადმინისტრაციული ცენტრია ქუთაისი?", "6", ["5", "7", "8"],
      "ქუთაისი იმერეთის (6) ცენტრია; 5 — რაჭა-ლეჩხუმი და ქვემო სვანეთი (ამბროლაური), 7 — სამცხე-ჯავახეთი (ახალციხე), 8 — შიდა ქართლი (გორი)."),
     ("custom", "რომელი ციფრებითაა აღნიშნული ავტონომიური რესპუბლიკები?", "1 და 4", ["1 და 2", "3 და 4", "4 და 11"],
      "საქართველოში ორი ავტონომიური რესპუბლიკაა: აფხაზეთი (1) და აჭარა (4); 11 — თბილისია.")])

# ===================================================================== 9. Georgia: protected areas
m = georgia_base("ge-protected", "საქართველოს დაცული ტერიტორიები", "მიახლოებითი მდებარეობა · ობიექტები ციფრებითაა აღნიშნული")
m.legend = [dict(type="special", text="დაცული ტერიტორია")]
m.legend_at = "bl"
SP = dict(kind="special")
add(m, "ge-protection", "დაცული ტერიტორიები", [
    M(1, "ლაგოდეხის დაცული ტერიტორიები", (46.27, 41.9), "კახეთის ჩრდილო-აღმოსავლეთში, კავკასიონის კალთაზე — პირველი ნაკრძალი (1912)", **SP,
      cat="pa", check="georgia"),
    M(2, "ვაშლოვანის დაცული ტერიტორიები", (46.4, 41.22), "კახეთის სამხრეთ-აღმოსავლეთში — მშრალი ნათელი ტყეები და ნახევარუდაბნო", **SP,
      cat="pa", check="georgia"),
    M(3, "ბორჯომ-ხარაგაულის ეროვნული პარკი", (43.35, 41.88), "ბორჯომისა და ხარაგაულის მიდამოებში — პირველი ეროვნული პარკი (1995)", **SP,
      cat="pa", check="georgia"),
    M(4, "თუშეთის დაცული ტერიტორიები", (45.6, 42.38), "კავკასიონის ჩრდილოეთ კალთაზე, მაღალმთიან თუშეთში", **SP, cat="pa", check="georgia"),
    M(5, "კოლხეთის ეროვნული პარკი", (41.8, 42.25), "ფოთის მიდამოებში — ჭარბტენიანი ტერიტორიები და პალიასტომის ტბა", **SP, cat="pa", check="georgia"),
    M(6, "მტირალას ეროვნული პარკი", (41.87, 41.68), "აჭარაში, ბათუმის ჩრდილო-აღმოსავლეთით — ყველაზე ნოტიო ადგილი საქართველოში", **SP,
      cat="pa", check="georgia"),
    M(7, "ყაზბეგის ეროვნული პარკი", (44.6, 42.63), "მყინვარწვერის მიდამოებში", **SP, cat="pa", check="georgia"),
    M(8, "ალგეთის ეროვნული პარკი", (44.38, 41.46), "ქვემო ქართლში, თრიალეთის ქედის კალთაზე", **SP, cat="pa", check="georgia"),
], [("which", 1), ("what", 3), ("which", 2), ("what", 5), ("which", 6),
    ("custom", "რომელი ციფრით აღნიშნულია საქართველოში პირველად შექმნილი დაცული ტერიტორია?", "1", ["2", "3", "5"],
     "ლაგოდეხის ნაკრძალი (1) 1912 წელს შეიქმნა; ბორჯომ-ხარაგაულის ეროვნული პარკი (3) — 1995 წელს.")])


# ===================================================================== build
def question(spec, markers, extra, rng):
    by_num = {mk["num"]: mk for mk in markers}
    if spec[0] == "custom":
        _, q, answer, wrong, explain = spec
        return {"q_ka": q, "answer": answer, "wrong": wrong, "explain_ka": explain}
    kind, num = spec
    mk = by_num[num]
    if kind == "what":
        same = [x["name"] for x in markers if x["cat"] == mk["cat"] and x is not mk] + list(extra.get(mk["cat"], []))
        other = [x["name"] for x in markers if x["cat"] != mk["cat"]]
        rng.shuffle(same)
        rng.shuffle(other)
        wrong = (same + other)[:3]
        return {"q_ka": f"რა არის რუკაზე აღნიშნული ციფრით {num}?", "answer": mk["name"], "wrong": wrong,
                "explain_ka": f"ციფრით {num} აღნიშნულია {mk['name']}: {mk['note']}."}
    nums = [str(x["num"]) for x in markers if x["num"] != num]
    near = sorted(nums, key=lambda n: (by_num[int(n)]["cat"] != mk["cat"], rng.random()))
    return {"q_ka": f"რომელი ციფრითაა რუკაზე აღნიშნული: {mk['name']}?", "answer": str(num), "wrong": near[:3],
            "explain_ka": f"{mk['name']} — ციფრი {num}: {mk['note']}."}


def check(ne: NE, map_: Map, mk: dict) -> None:
    c = mk["check"]
    if c is None:
        return
    p = Point(*mk["at"])
    land = ne.land("10m" if map_.res == "10m" else "50m")
    if c == "land":
        ok = land.contains(p)
    elif c == "water":
        ok = not land.contains(p)
    elif c == "georgia":
        ok = ne.country("Georgia").buffer(0.02).contains(p)
    elif c[0] == "river":
        rv = ne.rivers("50m", set(c[1]))
        ok = bool(rv) and min(g.distance(p) for g in rv.values()) < 0.6
    elif c[0] == "country":
        ok = ne.country(c[1]).contains(p)
    elif c[0] == "admin1":
        ok = ne.admin1("Georgia", c[1]).contains(p)
    else:
        raise ValueError(c)
    assert ok, f"{map_.id}: marker {mk['num']} ({mk['name']}) fails check {c}"


def main(ne_folder: str) -> None:
    ne = NE(Path(ne_folder))
    (OUT / "maps").mkdir(parents=True, exist_ok=True)
    out = []
    for spec in MAPS:
        m: Map = spec["map"]
        m.num_size = 1.4
        for mk in spec["markers"]:
            check(ne, m, mk)
            p = {"at": mk["at"], "kind": mk["kind"], "num": mk["num"]}
            if mk["kind"] == "none":
                p.update(num_dx=0, num_dy=0)
            elif mk["kind"] == "dot":
                p.update(num_dx=-18, num_dy=-8)
            m.points.append(p)
        svg = m.render(ne)
        (OUT / "maps" / f"{m.id}.svg").write_text(svg + "\n", encoding="utf-8")
        rng = random.Random(f"geo-map:{m.id}")
        qs = [question(q, spec["markers"], spec["extra"], rng) for q in spec["questions"]]
        for q in qs:
            assert len(q["wrong"]) == 3 and len({q["answer"], *q["wrong"]}) == 4, (m.id, q)
        out.append({"id": m.id, "topic": spec["topic"], "title_ka": spec["title"], "svg": f"maps/{m.id}.svg",
                    "width": m.width, "height": m.height, "questions": qs})
        print(f"{m.id}: {m.width}x{m.height}, {len(svg) // 1024} KB")
    note = ("რუკები აპისთვის არის შედგენილი Natural Earth-ის საჯარო მონაცემებით (naturalearthdata.com): სანაპიროები, ტბები, დიდი მდინარეები, "
            "ქვეყნებისა და საქართველოს მხარეების საზღვრები რეალურია; საქართველოს მცირე მდინარეები სქემატურადაა დახატული. ობიექტები ციფრებითაა "
            "აღნიშნული, როგორც კონტურულ რუკაზე. კითხვები NAEC-ის ტესტებიდან არ არის გადმოწერილი.")
    (OUT / "maps.json").write_text(json.dumps({"version": 1, "note_ka": note, "maps": out}, ensure_ascii=False, indent=1) + "\n",
                                   encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
