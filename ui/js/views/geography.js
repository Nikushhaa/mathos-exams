// Geography: home, the official 2026 program (4 sections, 20 topics) and the test format (stage g1, NAEC documents
// cited in the files); topic cards and term practice (g2), contour maps (g3), closed questions (g4), calculations (g5)
// and figures (g6) — written for the app (content/geography/*.json, generated banks). The player is shared.
// Open tasks, regions, exam and progress (g7–g8) are in geoopen.js.

import { call } from "../bridge.js";
import { append, h } from "../dom.js";
import { icon } from "../icons.js";
import { progressLine, startPractice } from "./engrammar.js";
import { mapListView, mapTaskView } from "./history.js";

const PHASE_STATUS = { done: ["მზადაა", ".is-good"], next: ["შემდეგი", ".is-amber"], planned: ["", ""] };
const fmtTime = (m) => `${Math.floor(m / 60)} საათი და ${m % 60} წუთი`;

function taskBar(tasks) {
  return h("div.en-exam-bar.hi-exam-bar.geo-exam-bar", { role: "img", "aria-label": tasks.map((t) => `${t.numbers}. ${t.name_ka}: ${t.points} ქულა`).join(", ") },
    tasks.map((t) => h("div.en-exam-seg", { dataset: { task: t.id }, style: `flex:${t.points}`, title: t.name_ka },
      h("b", String(t.points)), h("span", `${t.numbers}. ${t.name_ka}`))));
}

function sources(list) {
  return h("div.panel.panel-quiet", { style: "margin-top:16px" },
    h("div.panel-title", "წყაროები"),
    h("ul.ka-items", list.filter(Boolean).map((s) => h("li", s.title_ka, s.publisher_ka ? ` — ${s.publisher_ka}` : ""))));
}

const statLine = (p) => `${p.exercises} კითხვა · ნასწავლი ${p.known}` + (p.mistakes ? ` · გასასწორებელი ${p.mistakes}` : "")
  + (p.today.answered ? ` · დღეს ${p.today.correct}/${p.today.answered}` : "");

function practiceCard(href, ic, title, sub) {
  return h("a.pick.hi-pick", { href }, h("span.pick-title", icon(ic), " ", title), h("span.pick-sub", sub));
}

// ---------------------------------------------------------------- home
export async function geoHomeView(root) {
  const o = await call("geo_overview");
  const p = o.practice;
  append(root, [
    h("div.page-head",
      h("h1", "გეოგრაფია"),
      h("p.lead", `ერთიანი ეროვნული გამოცდა, ${o.year}: ${o.exam.total_points} ქულა, ${fmtTime(o.exam.minutes)}, ${o.exam.items} დავალება.`)),
    h("div.grid-3.hi-start", { style: "margin-top:16px" },
      practiceCard("#/geo/cards", "book", "საკითხების ბარათები",
        `${o.counts.cards} საკითხი · ${o.counts.facts} ფაქტი · ${o.counts.terms} ტერმინი`),
      practiceCard("#/geo/terms", "clock", "ტერმინები და რიცხვები", statLine(p.terms)),
      practiceCard("#/geo/map", "eye", "რუკა და ნომენკლატურა", `${p.maps.maps} რუკა, თითოში 6 კითხვა · უშეცდომოდ: ${p.maps.done}`),
      practiceCard("#/geo/tests", "check", "დახურული დავალებები (1–27)", statLine(p.tests)),
      practiceCard("#/geo/calc", "calc", "გამოთვლები", statLine(p.calc)),
      practiceCard("#/geo/charts", "chart", "თვალსაჩინოებები", statLine(p.charts)),
      practiceCard("#/geo/open", "pen", "ღია დავალებები (28–37)", `${p.open.items} დავალება · ნაცადი: ${p.open.tried}`),
      practiceCard("#/geo/regions", "book", "საქართველოს რეგიონები", `${o.counts.regions} ერთეული: მონაცემები და დახასიათება`),
      practiceCard("#/geo/exam", "clock", "გამოცდის სიმულაცია",
        o.exam_sim.last ? `ბოლო: ${o.exam_sim.last.total} / ${o.exam_sim.last.max_points}` : `${o.exam_sim.max_points} ქულა · ${fmtTime(o.exam_sim.minutes)}`)),
    o.exam_sim.open ? h("div.notice", { style: "margin-top:16px" }, h("div", h("strong", "გამოცდა მიმდინარეობს. "),
      h("a", { href: `#/geo/exam/${o.exam_sim.open.id}` }, "გაგრძელება"))) : null,
    h("div.grid-2", { style: "margin-top:16px" },
      h("div.panel",
        h("div.panel-title", "გამოცდის ფორმატი"),
        h("p.prose", `${o.exam.total_points} ქულა · ${fmtTime(o.exam.minutes)}`),
        taskBar(o.exam.tasks),
        h("ul.ka-parts", o.exam.tasks.map((t) => h("li", h("span", `${t.numbers}. ${t.name_ka}`),
          h("b", `${t.points} ქულა`), h("small", `${t.items} დავალება`)))),
        h("a.btn", { href: "#/geo/exam-format" }, "დეტალურად")),
      h("div.panel",
        h("div.panel-title", "საგამოცდო პროგრამა"),
        h("ol.hi-sections", o.sections.map((s) => h("li", h("a", { href: `#/geo/program#${s.id}` }, s.name_ka),
          h("small", ` · ${s.topics.length} საკითხი`)))),
        h("div.panel-title", { style: "margin-top:12px" }, "მოწმდება უნარები"),
        h("ul.ka-items", o.skills_ka.map((x) => h("li", x))),
        h("a.btn", { href: "#/geo/program", style: "margin-top:12px" }, "პროგრამა"))),
    h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", "გეოგრაფიის მომზადების გეგმა"),
      h("ol.roadmap", o.phases.map((ph) => {
        const [label, cls] = PHASE_STATUS[ph.status] || ["", ""];
        return h("li", { class: ph.status === "done" ? "is-done" : ph.status === "next" ? "is-current" : "" }, ph.name_ka,
          label ? h("span.chip" + cls, label) : h("span"));
      }))),
    o.source ? h("p.hint.ka-source", "წყარო: ", o.source.title_ka, " — ", o.source.publisher_ka) : null,
  ]);
}

// ---------------------------------------------------------------- program
export async function geoProgramView(root) {
  const p = await call("geo_program");
  append(root, [
    h("div.page-head", h("h1", "საგამოცდო პროგრამა"),
      h("p.lead", `${p.year} წელი · ${p.sections.length} ნაწილი, ${p.sections.reduce((n, s) => n + s.topics.length, 0)} საკითხი. ჩამონათვალი ოფიციალური პროგრამიდანაა.`)),
    h("section.panel.panel-quiet", h("div.panel-title", "გამოცდაზე მოწმდება შემდეგი უნარები"), h("ul.ka-items", p.skills_ka.map((x) => h("li", x)))),
    p.sections.map((s) => h("section.geo-section", { id: s.id, style: "margin-top:16px" },
      h("h2", `${s.n}. ${s.name_ka}`),
      h("ol.en-grammar.hi-program", s.topics.map((t) => h("li.panel", { id: t.id },
        h("div.en-grammar-head", h("b", t.name_ka), h("span.chip", `${t.items_ka.length} ქვესაკითხი`)),
        h("ul.ka-items", t.items_ka.map((i) => h("li", i)))))))),
    p.notes_ka?.length ? h("div.notice", { style: "margin-top:16px" }, h("div", p.notes_ka.join(" "))) : null,
    sources([p.source]),
  ]);
}

// ---------------------------------------------------------------- exam format
export async function geoExamFormatView(root) {
  const f = await call("geo_exam_format");
  append(root, [
    h("div.page-head", h("h1", "გამოცდის ფორმატი"),
      h("p.lead", `${f.year} წლის ტესტი: ${f.items} დავალება, მაქსიმალური ქულა ${f.total_points}, დრო — ${fmtTime(f.minutes)}.`)),
    taskBar(f.tasks),
    f.tasks.map((t) => h("section.panel.ka-part", { style: "margin-top:16px", dataset: { task: t.id } },
      h("div.ka-part-head", h("h2.panel-title", `${t.type_ka}: ${t.name_ka}`), h("span.chip.is-amber", `${t.points} ქულა`),
        h("span.chip", `დავალებები ${t.numbers}`), h("span.chip", t.type === "open" ? "ღია" : "დახურული")),
      h("p.prose", t.description_ka),
      h("p.prose", h("b", "მოწმდება: "), t.checks_ka),
      h("p.prose", h("b", "შეფასება: "), t.scoring_ka),
      t.parts ? [h("div.panel-title", { style: "margin-top:8px" }, "2025 წლის ტესტის ღია დავალებები"),
        h("table.ka-exam-table", h("tbody", t.parts.map((x) => h("tr", h("td.num", h("b", x.n)), h("td", x.what_ka),
          h("td.num", `${x.points} ქულა`)))))] : null,
      t.rules_ka ? h("ul.ka-items", t.rules_ka.map((r) => h("li", r))) : null,
      t.note_ka ? h("p.ka-essay-ctx", t.note_ka) : null)),
    f.note_ka ? h("p.ka-essay-ctx", { style: "margin-top:12px" }, f.note_ka) : null,
    sources(f.sources),
  ]);
}

// ---------------------------------------------------------------- cards (g2)
function bySection(cards) {
  const out = [];
  for (const c of cards) {
    if (!out.length || out[out.length - 1].id !== c.section) out.push({ id: c.section, n: c.section_n, name: c.section_name_ka, cards: [] });
    out[out.length - 1].cards.push(c);
  }
  return out;
}

export async function geoCardsView(root) {
  const o = await call("geo_cards");
  append(root, [
    h("div.page-head", h("h1", "საკითხების ბარათები"),
      h("p.lead", "პროგრამის 20 საკითხი: მოკლე მიმოხილვა, მთავარი ფაქტები, ტერმინები და მნიშვნელოვანი რიცხვები. ",
        "ბარათიდან შეგიძლია პირდაპირ ივარჯიშო.")),
    bySection(o.cards).map((sec) => h("section.geo-section", { style: "margin-top:16px", dataset: { section: sec.id } },
      h("h2", `${sec.n}. ${sec.name}`),
      h("div.en-topics.hi-cards", sec.cards.map((c) => h("a.pick.en-topic", { href: `#/geo/cards/${c.id}`, dataset: { card: c.id } },
        h("span.pick-title", `${c.n}. ${c.name_ka}`),
        h("span.pick-sub", `${c.facts} ფაქტი · ${c.terms} ტერმინი · ${c.numbers} რიცხვი · ${c.tests} კითხვა` + (c.maps ? ` · ${c.maps} რუკა` : "")),
        progressLine({ total: c.progress.terms.total + c.progress.tests.total, known: c.progress.terms.known + c.progress.tests.known,
          seen: c.progress.terms.seen + c.progress.tests.seen })))))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function geoCardView(root, { params }) {
  const c = await call("geo_card", params.id);
  const pd = c.progress.terms, pt = c.progress.tests;
  append(root, [
    h("div.page-head",
      h("a.btn.btn-ghost.btn-sm", { href: "#/geo/cards" }, "← ბარათები"),
      h("h1", `${c.n}. ${c.name_ka}`),
      h("p.lead", c.overview_ka)),
    h("div.result-actions",
      h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "geo_terms") },
        icon("play"), `ტერმინები და რიცხვები (${c.drill})`),
      c.tests ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "geo_tests") },
        icon("check"), `დახურული კითხვები (${c.tests})`) : null,
      c.maps.map((m) => h("a.btn", { href: `#/geo/map/${m.id}` }, icon("eye"), m.title_ka)),
      pd.seen > pd.known || pt.seen > pt.known ? h("span.chip.is-warn", `გასასწორებელი: ${pd.seen - pd.known + pt.seen - pt.known}`) : null),
    h("section.panel", { style: "margin-top:16px", id: "facts" },
      h("div.panel-title", "მთავარი ფაქტები"), h("ul.ka-items.hi-facts", c.facts_ka.map((f) => h("li", f)))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", { id: "terms" }, h("div.panel-title", "ტერმინები"),
        h("dl.hi-dl", c.terms.flatMap((t) => [h("dt", t.term_ka), h("dd", t.def_ka)]))),
      c.numbers.length ? h("section.panel", { id: "numbers" }, h("div.panel-title", "მნიშვნელოვანი რიცხვები"),
        h("table.ka-exam-table.geo-numbers", h("tbody", c.numbers.map((n) => h("tr", h("td.hi-when", h("b", n.value_ka)), h("td", n.what_ka))))))
        : null),
    c.program_items_ka.length ? h("details.panel.panel-quiet", { style: "margin-top:16px" },
      h("summary.panel-title", `პროგრამის ქვესაკითხები (${c.program_items_ka.length})`),
      h("ul.ka-items", c.program_items_ka.map((i) => h("li", i)))) : null,
    h("div.result-actions", { style: "margin-top:16px" },
      c.prev ? h("a.btn.btn-ghost", { href: `#/geo/cards/${c.prev}` }, "← წინა საკითხი") : null,
      c.next ? h("a.btn.btn-ghost", { href: `#/geo/cards/${c.next}` }, "შემდეგი საკითხი →") : null),
    h("p.ka-essay-ctx", c.note_ka),
  ]);
}

// ---------------------------------------------------------------- practice setup (g2, g4, g5, g6)
const COUNTS = [5, 10, 15, 20];
const BANKS = {
  terms: { kind: "geo_terms", title: "ტერმინები და რიცხვები", byTopic: "საკითხების მიხედვით",
    lead: (st) => `${st.exercises} კითხვა ბარათების მიხედვით: რას ნიშნავს ტერმინი, რომელი ტერმინი შეესაბამება განმარტებას და რას აღნიშნავს მნიშვნელოვანი რიცხვი.` },
  tests: { kind: "geo_tests", title: "დახურული დავალებები", byTopic: "საკითხების მიხედვით",
    lead: (st) => `${st.exercises} დახურული კითხვა (ოთხი პასუხიდან ერთი სწორია) — როგორც გამოცდის 1–27 დავალებებში. ყოველ პასუხს ახსნა მოსდევს.` },
  calc: { kind: "geo_calc", title: "გამოთვლები", byTopic: "გამოთვლის ტიპები",
    lead: (st) => `${st.exercises} ამოცანა: მასშტაბი, მანძილი მერიდიანზე, დრო, ტემპერატურა და წნევა სიმაღლის მიხედვით, მდინარის ქანობი, `
      + "მოსახლეობისა და ეკონომიკის მაჩვენებლები. ყოველ პასუხს ამოხსნა მოსდევს." },
  charts: { kind: "geo_charts", title: "თვალსაჩინოებები", byTopic: "თვალსაჩინოების ტიპები",
    lead: (st) => `${st.exercises} კითხვა დიაგრამებზე: კლიმატოგრამა, სქესობრივ-ასაკობრივი პირამიდა, სვეტოვანი, ხაზოვანი და წრიული დიაგრამები. `
      + "პასუხი დიაგრამიდან უნდა ამოიკითხო." },
};
const GROUP_LABELS = [[null, "ყველაფერი"], ["terms", "ტერმინები"], ["numbers", "რიცხვები"]];

function segmented(label, items, current, onPick) {
  const seg = h("div.segmented", { role: "group", "aria-label": label },
    items.map(([id, text]) => h("button.seg", { type: "button", "aria-pressed": String(id === current), dataset: { value: String(id) },
      onclick: (e) => { onPick(id); for (const b of seg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); } }, text)));
  return seg;
}

export async function geoPracticeView(root, { query }, bank) {
  const B = BANKS[bank];
  const o = await call("geo_practice_overview", bank);
  const st = o.stats;
  const cfg = { scope: query.scope === "mistakes" ? "mistakes" : "all", count: 10, id: null, dir: null };
  const numbered = bank === "terms" || bank === "tests";
  const label = (t) => numbered ? `${t.name_en.replace("საკითხი ", "")}. ${t.title_ka}` : t.title_ka;
  const topicSelect = h("select.select", { "aria-label": "საკითხი", onchange: (e) => { cfg.id = e.target.value || null; } },
    h("option", { value: "" }, numbered ? "ყველა საკითხი" : "ყველა ტიპი"),
    o.topics.map((t) => h("option", { value: t.id }, `${label(t)} (${t.exercises})`)));
  append(root, [
    h("div.page-head", h("h1", B.title), h("p.lead", B.lead(st))),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${st.known} / ${st.exercises}`), h("span", "ნასწავლი")),
      h("div.summary-stat", h("b", String(st.seen)), h("span", "ნანახი")),
      h("div.summary-stat", h("b", String(st.mistakes)), h("span", "გასასწორებელი")),
      h("div.summary-stat", h("b", `${st.today.correct} / ${st.today.answered}`), h("span", "დღეს სწორი"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "რა ივარჯიშო"),
      segmented("რა ივარჯიშო", [["all", "ყველა"], ["new", "ჯერ უნახავი"], ["mistakes", `ჩემი შეცდომები (${st.mistakes})`]], cfg.scope,
        (v) => { cfg.scope = v; }),
      bank === "terms" ? [h("div.panel-title", { style: "margin-top:16px" }, "კითხვების ტიპი"),
        segmented("კითხვების ტიპი", GROUP_LABELS.map(([id, t]) => [id, id ? `${t} (${o.groups[id]})` : t]), null, (v) => { cfg.dir = v; })] : null,
      h("div.panel-title", { style: "margin-top:16px" }, numbered ? "საკითხი" : "ტიპი"), topicSelect,
      h("div.panel-title", { style: "margin-top:16px" }, "რაოდენობა"),
      segmented("რაოდენობა", COUNTS.map((n) => [n, String(n)]), cfg.count, (v) => { cfg.count = v; }),
      h("div.setup-start", { style: "margin-top:16px" },
        h("button.btn.btn-primary", { type: "button", onclick: () => {
          const scope = cfg.scope === "all" && cfg.id ? "topic" : cfg.scope;
          startPractice({ scope, id: cfg.id, dir: cfg.dir, count: cfg.count }, B.kind);
        } }, icon("play"), "დაწყება"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", B.byTopic),
      h("div.en-topics", o.topics.map((t) => h("button.pick.en-topic", { type: "button", dataset: { topic: t.id },
        onclick: () => startPractice({ scope: "topic", id: t.id, dir: cfg.dir, count: cfg.count }, B.kind) },
        h("span.pick-title", label(t)),
        progressLine(st.topics[t.id]))))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

// ---------------------------------------------------------------- maps (g3)
const GEO_MAP = {
  list: "geo_map_list", get: "geo_map", submit: "geo_map_submit", base: "/geo/map", title: "რუკა და ნომენკლატურა", back: "← რუკები",
  chip: "რუკა და ნომენკლატურა", qn: "", section: (m) => m.section_name_ka,
  lead: (o) => `კონტურული რუკები: ობიექტები ციფრებითაა აღნიშნული, სახელები არ წერია. თითო რუკაზე ექვსი კითხვა — „რა არის ციფრით N?“ `
    + `და „რომელი ციფრითაა აღნიშნული…?“. ${o.maps.length} რუკა; უშეცდომოდ შესრულებული: ${o.done} / ${o.maps.length}.`,
  how: ["ჯერ ორიენტირები იპოვე — კონტინენტები, ზღვები, ეკვატორი, საქართველოს საზღვრები, დიდი მდინარეები. ",
    "მერე თითოეული ციფრის ადგილი მათთან შეადარე: რომელ კონტინენტზეა, რომელი ზღვის ახლოს, ჩრდილოეთით თუ სამხრეთით."],
  taskLead: (m) => `${m.section_name_ka}. იპოვე ციფრები რუკაზე და თითო კითხვაზე ოთხი პასუხიდან აირჩიე სწორი.`,
};
export const geoMapListView = (root) => mapListView(root, GEO_MAP);
export const geoMapView = (root, ctx) => mapTaskView(root, ctx, GEO_MAP);

// ---------------------------------------------------------------- old links
export function geoSoonView() { location.hash = "#/geo"; }
