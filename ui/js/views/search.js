// Full search results page: #/search?q=...  (grouped: formulas, then topics)

import { call } from "../bridge.js";
import { append, h } from "../dom.js";
import { mathEl } from "../math.js";

const EXAMPLES_KA = ["ვეფხისტყაოსანი", "შუშანიკის წამება", "ბარათაშვილი", "მეტაფორა", "სინტაქსი", "ვაჟა-ფშაველა"];
const EXAMPLES_EN = ["Present Perfect", "არტიკლი", "წინდებული", "ირიბი თქმა", "მოსმენა", "თხზულება"];
const EXAMPLES_HI = ["დავით აღმაშენებელი", "ჯვაროსნული ლაშქრობები", "ბიზანტია", "საფრანგეთის რევოლუცია", "ცივი ომი", "რუკის ანალიზი"];
const EXAMPLES_PH = ["კინემატიკა", "ლინზა", "ომის კანონი", "არქიმედეს კანონი", "კონდენსატორი", "ამოცანების ამოხსნა"];
const EXAMPLES_GEO = ["ატმოსფერო", "მუსონი", "ურბანიზაცია", "ეროვნული პარკი", "საქართველოს რელიეფი", "ღია დავალებები"];
const MATH_EXAMPLES = ["პითაგორას თეორემა", "sin 30", "სამკუთხედის ფართობი", "კვადრატული განტოლება", "პროცენტი", "ლოგარითმი"];

export async function searchView(root, { query, router, subject }) {
  const georgian = ["georgian", "english", "history", "geography", "physics"].includes(subject?.id);   // list-style results
  const EXAMPLES = subject?.id === "english" ? EXAMPLES_EN : subject?.id === "history" ? EXAMPLES_HI : subject?.id === "geography" ? EXAMPLES_GEO : subject?.id === "physics" ? EXAMPLES_PH : georgian ? EXAMPLES_KA : MATH_EXAMPLES;
  const q = (query.q || "").trim();
  const input = h("input.input.library-filter", { type: "search", value: q, placeholder: "რას ეძებ?", "aria-label": "ძიება" });
  const form = h("form", { onsubmit: (e) => { e.preventDefault(); router.go(`/search?q=${encodeURIComponent(input.value.trim())}`); } }, input);

  root.append(h("div.page-head", h("div", h("h1", "ძიება"))), h("div.library-controls", form));

  if (!q) {
    root.append(h("div.panel", h("div.panel-title", "სცადე, მაგალითად:"),
      h("div.filter-chips", EXAMPLES.map((ex) => h("a.chip.chip-link.filter-chip", { href: `#/search?q=${encodeURIComponent(ex)}` }, ex)))));
    input.focus();
    return;
  }

  const results = await call("search", q, 50);
  if (georgian && results.length) {
    root.append(h("div.panel", h("div.row-list", results.map((r) => h("a.row.search-hit", { href: "#" + r.route },
      h("div.row-main", h("div.row-title", r.title), h("div.row-sub", r.subtitle)))))));
    return;
  }
  const formulas = results.filter((r) => r.kind === "formula");
  const topics = results.filter((r) => r.kind === "topic");

  if (!results.length) {
    root.append(h("div.panel.panel-quiet",
      h("p", `«${q}» — ვერაფერი მოიძებნა.`),
      h("p.empty", { style: "margin-top:8px" }, georgian
        ? (subject?.id === "english" ? "სცადე გრამატიკული საკითხის სახელი ქართულად ან ინგლისურად."
          : subject?.id === "history" ? "სცადე საკითხის, პირის ან მოვლენის სახელი — მაგ. ბიზანტია." : "სცადე ნაწარმოების სათაური, ავტორის გვარი ან ტერმინი.")
        : "სცადე უფრო მოკლე სიტყვა (მაგ. „ფართობ“), ფორმულის ნაწილი (a^2+b^2) ან თემის სახელი."),
      h("div.filter-chips", { style: "margin-top:16px" }, EXAMPLES.map((ex) => h("a.chip.chip-link.filter-chip", { href: `#/search?q=${encodeURIComponent(ex)}` }, ex)))));
    return;
  }

  append(root, [
    h("p.empty", { style: "margin-bottom:16px" }, `«${q}»: ${formulas.length} ფორმულა, ${topics.length} თემა`),
    formulas.length ? h("section.search-group", h("h2", "ფორმულები"),
      h("div.panel", h("div.row-list", formulas.map((r) => h("a.row.search-hit", { href: `#/formulas/${r.id}` },
        h("div.row-main", h("div.row-title", r.title), h("div.row-sub", r.subtitle)),
        h("div.row-end", mathEl(r.item.latex))))))) : null,
    topics.length ? h("section.search-group", h("h2", "თემები"),
      h("div.panel", h("div.row-list", topics.map((r) => h("a.row.search-hit", { href: `#/learn/${r.id}` },
        h("div.row-main", h("div.row-title", r.title), h("div.row-sub", `${r.subtitle} · ${r.item.summary_ka}`))))))) : null,
  ]);
}
