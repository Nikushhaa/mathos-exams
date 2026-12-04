"""Builds content/physics/program.json from NAEC's "2026 წლის ერთიანი ეროვნული გამოცდების პროგრამა ფიზიკაში".

Usage:  python tools/ph_program_build.py <program.txt>   (the PDF converted with `pdftotext -layout`)

Text is kept as in the document; items are its sentences, and "its unit" sentences are joined to the item before.
"""
import sys
import json
import re
from pathlib import Path
raw = Path(sys.argv[1]).read_text(encoding="utf-8")
# topic labels as they appear in the left column (possibly over several lines) and the ids we give them
TOPICS = [("kinematics", "კინემატიკა"), ("dynamics", "ნიუტონის კანონები და ბუნების ძალები"), ("conservation", "მუდმივობის კანონები მექანიკაში"),
          ("statics", "სტატიკა"), ("hydrostatics", "ჰიდრო და აეროსტატიკა"), ("oscillations", "მექანიკური რხევები და ტალღები"),
          ("optics", "გეომეტრიული ოპტიკა"), ("thermal", "სითბური მოვლენები"), ("electric", "ელექტრული მოვლენები"), ("magnetic", "მაგნიტური მოვლენები")]
body = raw[raw.index("საკითხთა დაზუსტება"):]
lines = [ln for ln in body.splitlines()[1:] if ln.strip() and not re.fullmatch(r"\s*\d+\s*", ln)]
LEFT = {"კინემატიკა", "ნიუტონის", "კანონები და", "ბუნების", "ძალები", "მუდმივობის", "კანონები", "მექანიკაში", "სტატიკა", "ჰიდრო და",
        "აეროსტატიკა", "მექანიკური", "რხევები და", "ტალღები", "გეომეტრიული", "ოპტიკა", "სითბური", "მოვლენები", "ელექტრული", "მაგნიტური"}
# block boundaries: the first words of each topic's text
STARTS = ["მექანიკური მოძრაობა.", "ნიუტონის I კანონი.", "სხეულის იმპულსი.", "ძალის მომენტი.", "წნევა. წნევის", "რხევითი მოძრაობა.",
          "სინათლის გავრცელება", "ნივთიერების აგებულება.", "სხეულთა დაელექტროება.", "მაგნიტური ველი, დენიანი"]
text = []
for ln in lines:
    if len(ln) - len(ln.lstrip()) < 4:           # a left-column label, maybe followed by text after a wide gap
        parts = re.split(r"\s{3,}", ln.strip(), maxsplit=1)
        if len(parts) < 2:
            continue
        s = parts[1].strip()
    else:
        s = ln.strip()
    text.append(s)
joined = " ".join(text)
joined = re.sub(r"\s+", " ", joined).replace("ელექტრომაგნიტური რხევები რხევით", "ელექტრომაგნიტური რხევები რხევით")
pos = [joined.index(s) for s in STARTS]
topics = []
for i, (tid, name) in enumerate(TOPICS):
    chunk = joined[pos[i]: pos[i + 1] if i + 1 < len(pos) else len(joined)].strip()
    chunk = chunk.replace("მ.ქ.კ.", "მ§ქ§კ§")
    items = [x.strip().replace("§", ".") for x in re.split(r"(?<=\.)\s+", chunk) if x.strip()]
    items = [x[:-1] if x.endswith(".") and not x.endswith("მ.ქ.კ.") else x for x in items]
    fixed = []
    for x in items:
        if x == "სინათლის ბუნებრივი და ხელოვნური სინათლის არეკვლა":     # "წყაროები" sits on the label's line in the PDF
            fixed += ["სინათლის ბუნებრივი და ხელოვნური წყაროები", "სინათლის არეკვლა"]
        elif fixed and (x.startswith(("მისი ", "მათი ")) or x == "კავშირი მათ შორის"):
            fixed[-1] += ", " + x          # "… Its unit" belongs to the previous item
        else:
            fixed.append(x)
    topics.append({"id": tid, "n": i + 1, "name_ka": name, "items_ka": fixed})
skills = ["ცოდნა, გაგება და გამოყენება", "მონაცემების წაკითხვა და ორგანიზება", "მონაცემების ანალიზი და შეფასება", "პრობლემის გადაჭრა"]
skill_details = [["ძირითადი ცნებების, ფაქტების, კანონების ცოდნა, შესაბამისი ტერმინოლოგიით ახსნა - განმარტება, მათი ადეკვატური და პრაქტიკული გამოყენება"],
                 ["სხვადასხვა ტექსტიდან, ნახატიდან, გრაფიკიდან, სქემიდან, ცხრილიდან და დიაგრამიდან საჭირო ინფორმაციის წაკითხვა",
                  "მონაცემების გადაყვანა ერთი სახიდან მეორეში (მაგ. ცხრილების გრაფიკებში და სხვა)"],
                 ["ფიზიკურ სიდიდეებს შორის ზოგადი კანონზომიერებებისა და რაოდენობრივი კავშირების დადგენა", "მონაცემთა ინტერპრეტაცია, ანალიზი და დასკვნის გამოტანა",
                  "მონაცემთა კლასიფიცირება", "მოვლენათა მიზეზების ახსნა. მიზეზ-შედეგობრივი კავშირების დადგენა"],
                 ["პრობლემის გადაჭრის გზების შერჩევა", "პრობლემის გადაჭრის ეტაპების განსაზღვრა"]]
out = {"version": 1, "year": 2026, "source": {"title_ka": "2026 წლის ერთიანი ეროვნული გამოცდების პროგრამა ფიზიკაში",
       "publisher_ka": "შეფასებისა და გამოცდების ეროვნული ცენტრი", "url": "https://naec.ge/uploads/postData/2026/პროგრამები/ფიზიკის მიმართულება.pdf"},
       "skills": [{"n": i + 1, "name_ka": s, "items_ka": d} for i, (s, d) in enumerate(zip(skills, skill_details))],
       "topics": topics}
(Path(__file__).resolve().parents[1] / "content" / "physics" / "program.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(len(topics), "topics,", sum(len(t["items_ka"]) for t in topics), "items")
