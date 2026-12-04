// Physics (Phases 34–36): home, the official 2026 program (10 topics) and the test format (stage f1, NAEC documents cited
// in the files); topic cards with formulas drawn by KaTeX and the drill generated from them (f2, written for the app);
// matching 36–37 (f3), closed questions (f4), calculation problems (f5) and questions with a figure (f6). Problems 38–41,
// the exam simulation and progress (f7–f8) are in phopen.js.

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";
import { icon } from "../icons.js";
import { mathEl, richText } from "../math.js";
import { progressLine, startPractice } from "./engrammar.js";

const PHASE_STATUS = { done: ["მზადაა", ".is-good"], next: ["შემდეგი", ".is-amber"], planned: ["", ""] };
const fmtTime = (m) => (m % 60 ? `${Math.floor(m / 60)} საათი და ${m % 60} წუთი` : `${m / 60} საათი`);

function taskBar(tasks) {
  return h("div.en-exam-bar.hi-exam-bar.ph-exam-bar", { role: "img", "aria-label": tasks.map((t) => `${t.numbers}. ${t.name_ka}: ${t.points} ქულა`).join(", ") },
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
const practiceCard = (href, ic, title, sub) => h("a.pick.hi-pick", { href }, h("span.pick-title", icon(ic), " ", title), h("span.pick-sub", sub));

// ---------------------------------------------------------------- home
export async function phHomeView(root) {
  const o = await call("ph_overview");
  append(root, [
    h("div.page-head",
      h("h1", "ფიზიკა"),
      h("p.lead", `ერთიანი ეროვნული გამოცდა, ${o.year}: ${o.exam.total_points} ქულა, ${fmtTime(o.exam.minutes)}, ${o.exam.items} დავალება.`)),
    h("div.grid-3.hi-start", { style: "margin-top:16px" },
      h("a.pick.hi-pick", { href: "#/ph/cards" }, h("span.pick-title", icon("book"), " საკითხების ბარათები"),
        h("span.pick-sub", `${o.counts.cards} საკითხი · ${o.counts.formulas} ფორმულა · ${o.counts.quantities} სიდიდე · ${o.counts.terms} ტერმინი`)),
      practiceCard("#/ph/drill", "calc", "ფორმულები, ერთეულები, ტერმინები", statLine(o.practice.drill)),
      practiceCard("#/ph/matching", "target", "შესაბამისობა (36–37)", `${o.practice.matching.items} დავალება · სრული ქულით: ${o.practice.matching.done}`),
      practiceCard("#/ph/tests", "check", "დახურული დავალებები (1–35)", statLine(o.practice.tests)),
      practiceCard("#/ph/calc", "pen", "ამოცანები", statLine(o.practice.calc)),
      practiceCard("#/ph/graphs", "chart", "გრაფიკები და ნახაზები", statLine(o.practice.graphs)),
      practiceCard("#/ph/problems", "pen", "ამოცანები 38–41", `${o.practice.problems.items} ამოცანა · ნაცადი: ${o.practice.problems.tried} · სრული ქულით: ${o.practice.problems.done}`)),
    h("div.grid-2.hi-start", { style: "margin-top:16px" },
      h("a.pick.hi-pick.ph-exam-pick", { href: o.exam_sim.open ? `#/ph/exam/${o.exam_sim.open.id}` : "#/ph/exam" },
        h("span.pick-title", icon("clock"), " გამოცდის სიმულაცია"),
        h("span.pick-sub", o.exam_sim.open ? "მიმდინარე გამოცდა — გაგრძელება"
          : o.exam_sim.history.length ? `ბოლო: ${o.exam_sim.history[0].total ?? "—"} / ${o.exam_sim.max_points} · ზღვარი ${o.exam_sim.pass}`
            : `${o.exam_sim.max_points} ქულა, 3 საათი · ზღვარი ${o.exam_sim.pass} ქულა`)),
      practiceCard("#/ph/progress", "chart", "პროგრესი", "საკითხები, ამოცანები, გამოცდები")),
    h("div.grid-2", { style: "margin-top:16px" },
      h("div.panel",
        h("div.panel-title", "გამოცდის ფორმატი"),
        h("p.prose", `${o.exam.total_points} ქულა · ${fmtTime(o.exam.minutes)}`),
        taskBar(o.exam.tasks),
        h("ul.ka-parts", o.exam.tasks.map((t) => h("li", h("span", `${t.numbers}. ${t.name_ka}`),
          h("b", `${t.points} ქულა`), h("small", `${t.items} დავალება`)))),
        o.exam.pass_ka ? h("p.ka-essay-ctx", o.exam.pass_ka) : null,
        h("a.btn", { href: "#/ph/exam-format" }, "დეტალურად")),
      h("div.panel",
        h("div.panel-title", "საგამოცდო პროგრამა"),
        h("ol.hi-sections", o.topics.map((t) => h("li", h("a", { href: `#/ph/program#${t.id}` }, t.name_ka),
          h("small", ` · ${t.items} ქვესაკითხი`)))),
        h("div.panel-title", { style: "margin-top:12px" }, "მოწმდება უნარები"),
        h("ul.ka-items", o.skills.map((x) => h("li", x.name_ka))),
        h("a.btn", { href: "#/ph/program", style: "margin-top:12px" }, "პროგრამა"))),
    h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", "ფიზიკის მომზადების გეგმა"),
      h("ol.roadmap", o.phases.map((p) => {
        const [label, cls] = PHASE_STATUS[p.status] || ["", ""];
        return h("li", { class: p.status === "done" ? "is-done" : p.status === "next" ? "is-current" : "" }, p.name_ka,
          label ? h("span.chip" + cls, label) : h("span"));
      }))),
    o.source ? h("p.hint.ka-source", "წყარო: ", o.source.title_ka, " — ", o.source.publisher_ka) : null,
  ]);
}

// ---------------------------------------------------------------- program
export async function phProgramView(root) {
  const p = await call("ph_program");
  append(root, [
    h("div.page-head", h("h1", "საგამოცდო პროგრამა"),
      h("p.lead", `${p.year} წელი · ${p.topics.length} საკითხი, ${p.topics.reduce((n, t) => n + t.items_ka.length, 0)} ქვესაკითხი. ჩამონათვალი ოფიციალური პროგრამიდანაა.`)),
    h("section.panel.panel-quiet", h("div.panel-title", "მოსწავლეს უნდა შეეძლოს"),
      h("ol.ka-items.ph-skills", p.skills.map((s) => h("li", h("b", s.name_ka), h("ul", s.items_ka.map((x) => h("li", x))))))),
    h("ol.en-grammar.hi-program.ph-program", { style: "margin-top:16px" }, p.topics.map((t) => h("li.panel", { id: t.id },
      h("div.en-grammar-head", h("b", `${t.n}. ${t.name_ka}`), h("span.chip", `${t.items_ka.length} ქვესაკითხი`)),
      h("ul.ka-items", t.items_ka.map((i) => h("li", i)))))),
    sources([p.source]),
  ]);
}

// ---------------------------------------------------------------- exam format
export async function phExamFormatView(root) {
  const f = await call("ph_exam_format");
  append(root, [
    h("div.page-head", h("h1", "გამოცდის ფორმატი"),
      h("p.lead", `${f.year} წლის ტესტი: ${f.items} დავალება, მაქსიმალური ქულა ${f.total_points}, დრო — ${fmtTime(f.minutes)}.`)),
    taskBar(f.tasks),
    f.pass_ka ? h("div.notice", { style: "margin-top:16px" }, h("div", h("strong", "ზღვარი: "), f.pass_ka)) : null,
    f.tasks.map((t) => h("section.panel.ka-part", { style: "margin-top:16px", dataset: { task: t.id } },
      h("div.ka-part-head", h("h2.panel-title", `${t.type_ka}: ${t.name_ka}`), h("span.chip.is-amber", `${t.points} ქულა`),
        h("span.chip", `დავალებები ${t.numbers}`)),
      h("p.prose", t.description_ka),
      h("p.prose", h("b", "მოწმდება: "), t.checks_ka),
      h("p.prose", h("b", "შეფასება: "), t.scoring_ka),
      t.parts ? [h("div.panel-title", { style: "margin-top:8px" }, "2025 წლის ტესტში"),
        h("table.ka-exam-table", h("tbody", t.parts.map((x) => h("tr", h("td.num", h("b", x.n)), h("td", x.what_ka),
          h("td.num", `${x.points} ქულა`)))))] : null,
      t.rules_ka ? h("ul.ka-items", t.rules_ka.map((r) => h("li", r))) : null)),
    f.notes_ka?.length ? h("ul.ka-items", { style: "margin-top:12px" }, f.notes_ka.map((n) => h("li", n))) : null,
    f.note_ka ? h("p.ka-essay-ctx", { style: "margin-top:12px" }, f.note_ka) : null,
    sources(f.sources),
  ]);
}

// ---------------------------------------------------------------- cards (f2)
export async function phCardsView(root) {
  const o = await call("ph_cards");
  append(root, [
    h("div.page-head", h("h1", "საკითხების ბარათები"),
      h("p.lead", "პროგრამის 10 საკითხი: მიმოხილვა, კანონები და მთავარი დებულებები, ფორმულები, სიდიდეები ერთეულებით, ტერმინები და მუდმივები.")),
    h("div.en-topics.hi-cards", o.cards.map((c) => h("a.pick.en-topic", { href: `#/ph/cards/${c.id}`, dataset: { card: c.id } },
      h("span.pick-title", `${c.n}. ${c.name_ka}`),
      h("span.pick-sub", `${c.formulas} ფორმულა · ${c.quantities} სიდიდე · ${c.terms} ტერმინი`),
      progressLine(c.progress)))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function phCardView(root, { params }) {
  const c = await call("ph_card", params.id);
  const p = c.progress;
  const drill = (dir) => startPractice({ scope: "topic", id: c.id, dir, count: 10 }, "ph_drill");
  append(root, [
    h("div.page-head",
      h("a.btn.btn-ghost.btn-sm", { href: "#/ph/cards" }, "← ბარათები"),
      h("h1", `${c.n}. ${c.name_ka}`),
      h("p.lead", richText(c.overview_ka))),
    h("div.result-actions",
      h("button.btn.btn-primary", { type: "button", onclick: () => drill(null) }, icon("play"), `ვარჯიში (${c.drill})`),
      h("button.btn", { type: "button", onclick: () => drill("formulas") }, "ფორმულები"),
      h("button.btn", { type: "button", onclick: () => drill("units") }, "ერთეულები"),
      h("button.btn", { type: "button", onclick: () => drill("terms") }, "ტერმინები"),
      c.tests ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "ph_tests") }, icon("check"), `ტესტები (${c.tests})`) : null,
      c.calc ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "ph_calc") }, icon("pen"), `ამოცანები (${c.calc})`) : null,
      c.graphs ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "ph_graphs") }, icon("chart"), `ნახაზები (${c.graphs})`) : null,
      p.seen > p.known ? h("span.chip.is-warn", `გასასწორებელი: ${p.seen - p.known}`) : null),
    h("section.panel", { style: "margin-top:16px", id: "facts" },
      h("div.panel-title", "კანონები და მთავარი დებულებები"), h("ul.ka-items.hi-facts", c.facts_ka.map((f) => h("li", richText(f))))),
    h("section.panel", { style: "margin-top:16px", id: "formulas" },
      h("div.panel-title", "ფორმულები"),
      h("table.ka-exam-table.ph-formulas", h("tbody", c.formulas.map((f) => h("tr", h("td.ph-tex", mathEl(f.tex)), h("td", f.what_ka)))))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", { id: "quantities" }, h("div.panel-title", "სიდიდეები და ერთეულები (SI)"),
        h("table.ka-exam-table.ph-quantities", h("tbody", c.quantities.map((q) => h("tr", h("td.ph-tex", mathEl(q.sym)), h("td", q.name_ka), h("td", q.unit_ka)))))),
      h("section.panel", { id: "terms" }, h("div.panel-title", "ტერმინები"),
        h("dl.hi-dl", c.terms.flatMap((t) => [h("dt", t.term_ka), h("dd", richText(t.def_ka))])))),
    c.constants.length ? h("section.panel", { style: "margin-top:16px", id: "constants" }, h("div.panel-title", "მუდმივები"),
      h("table.ka-exam-table.ph-formulas", h("tbody", c.constants.map((k) => h("tr", h("td.ph-tex", mathEl(k.value)), h("td", k.what_ka)))))) : null,
    c.problems.length ? h("section.panel", { style: "margin-top:16px", id: "problems" }, h("div.panel-title", "ამოცანები 38–41 ამ საკითხზე"),
      h("ul.ka-items", c.problems.map((t) => h("li", h("a", { href: `#/ph/problems/${t.id}` }, t.title_ka), ` · ${t.points} ქულა`)))) : null,
    h("details.panel.panel-quiet", { style: "margin-top:16px" },
      h("summary.panel-title", `პროგრამის ქვესაკითხები (${c.program_items_ka.length})`),
      h("ul.ka-items", c.program_items_ka.map((i) => h("li", i)))),
    h("div.result-actions", { style: "margin-top:16px" },
      c.prev ? h("a.btn.btn-ghost", { href: `#/ph/cards/${c.prev}` }, "← წინა საკითხი") : null,
      c.next ? h("a.btn.btn-ghost", { href: `#/ph/cards/${c.next}` }, "შემდეგი საკითხი →") : null),
    h("p.ka-essay-ctx", c.note_ka),
  ]);
}

// ---------------------------------------------------------------- practice setup (f2 drill, f4 tests, f5 calc, f6 graphs)
const COUNTS = [5, 10, 15, 20];
const GROUP_LABELS = [[null, "ყველაფერი"], ["formulas", "ფორმულები"], ["units", "ერთეულები"], ["terms", "ტერმინები"], ["constants", "მუდმივები"]];
const BANKS = {
  drill: { kind: "ph_drill", title: "ფორმულები, ერთეულები, ტერმინები",
    lead: (st) => `${st.exercises} კითხვა ბარათების მიხედვით: რას გამოსახავს ფორმულა და რომელი ფორმულით გამოითვლება სიდიდე, `
      + "რა არის სიდიდის ერთეული SI სისტემაში, რას ნიშნავს ტერმინი და რას უდრის მუდმივა." },
  tests: { kind: "ph_tests", title: "დახურული დავალებები",
    lead: (st) => `${st.exercises} კითხვა, ხუთი პასუხიდან ერთი სწორია — როგორც გამოცდის 1–35 დავალებებში. ყოველ პასუხს ახსნა მოსდევს.` },
  calc: { kind: "ph_calc", title: "ამოცანები",
    lead: (st) => `${st.exercises} საანგარიშო ამოცანა ყველა საკითხიდან, ხუთი პასუხით. ჯერ რვეულში ამოხსენი, მერე აირჩიე პასუხი — `
      + "ყოველ პასუხს სრული ამოხსნა მოსდევს (ფორმულა, ჩასმა, შედეგი)." },
  graphs: { kind: "ph_graphs", title: "გრაფიკები და ნახაზები",
    lead: (st) => `${st.exercises} კითხვა ნახაზით: მოძრაობისა და ძალის გრაფიკები, რხევა და ტალღა, აირის პროცესები, წრედის სქემები, ლინზა, `
      + "სარკე, ბერკეტი. რიცხვები ნახაზიდან წაიკითხე — ბადის ხაზებზეა." },
};

function segmented(label, items, current, onPick) {
  const seg = h("div.segmented", { role: "group", "aria-label": label },
    items.map(([id, text]) => h("button.seg", { type: "button", "aria-pressed": String(id === current), dataset: { value: String(id) },
      onclick: (e) => { onPick(id); for (const b of seg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); } }, text)));
  return seg;
}

export async function phPracticeView(root, { query }, bank) {
  const B = BANKS[bank];
  const o = await call("ph_practice_overview", bank);
  const st = o.stats;
  const cfg = { scope: query.scope === "mistakes" ? "mistakes" : "all", count: 10, id: null, dir: null };
  const topicSelect = h("select.select", { "aria-label": "საკითხი", onchange: (e) => { cfg.id = e.target.value || null; } },
    h("option", { value: "" }, "ყველა საკითხი"),
    o.topics.map((t) => h("option", { value: t.id }, `${t.name_en.replace("საკითხი ", "")}. ${t.title_ka} (${t.exercises})`)));
  append(root, [
    h("div.page-head", h("h1", B.title), h("p.lead", B.lead(st))),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${st.known} / ${st.exercises}`), h("span", "ნასწავლი")),
      h("div.summary-stat", h("b", String(st.seen)), h("span", "ნანახი")),
      h("div.summary-stat", h("b", String(st.mistakes)), h("span", "გასასწორებელი")),
      h("div.summary-stat", h("b", `${st.today.correct} / ${st.today.answered}`), h("span", "დღეს სწორი"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "რა ივარჯიშო"),
      segmented("რა ივარჯიშო", [["all", "ყველა"], ["new", "ჯერ უნახავი"], ["mistakes", `ჩემი შეცდომები (${st.mistakes})`]], cfg.scope, (v) => { cfg.scope = v; }),
      bank === "drill" ? [h("div.panel-title", { style: "margin-top:16px" }, "კითხვების ტიპი"),
        segmented("კითხვების ტიპი", GROUP_LABELS.map(([id, t]) => [id, id ? `${t} (${o.groups[id]})` : t]), null, (v) => { cfg.dir = v; })] : null,
      h("div.panel-title", { style: "margin-top:16px" }, "საკითხი"), topicSelect,
      h("div.panel-title", { style: "margin-top:16px" }, "რაოდენობა"),
      segmented("რაოდენობა", COUNTS.map((n) => [n, String(n)]), cfg.count, (v) => { cfg.count = v; }),
      h("div.setup-start", { style: "margin-top:16px" },
        h("button.btn.btn-primary", { type: "button", onclick: () => {
          const scope = cfg.scope === "all" && cfg.id ? "topic" : cfg.scope;
          startPractice({ scope, id: cfg.id, dir: cfg.dir, count: cfg.count }, B.kind);
        } }, icon("play"), "დაწყება"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "საკითხების მიხედვით"),
      h("div.en-topics", o.topics.map((t) => h("button.pick.en-topic", { type: "button", dataset: { topic: t.id },
        onclick: () => startPractice({ scope: "topic", id: t.id, dir: cfg.dir, count: cfg.count }, B.kind) },
        h("span.pick-title", `${t.name_en.replace("საკითხი ", "")}. ${t.title_ka}`),
        progressLine(st.topics[t.id]))))),
    h("p.ka-essay-ctx", richText(o.note_ka)),
  ]);
}

export const phDrillView = (root, ctx) => phPracticeView(root, ctx, "drill");

// ---------------------------------------------------------------- matching 36–37 (f3)
export async function phMatchingListView(root) {
  const o = await call("ph_matching_list");
  const groups = [["change", "როგორ შეიცვლება სიდიდეები"], ["units", "სიდიდეები და ერთეულები"]];
  append(root, [
    h("div.page-head", h("h1", "შესაბამისობის დავალებები (36–37)"),
      h("p.lead", `ექვსი სიდიდე (1–6) და ექვსი პასუხი (ა–ვ): ცხრილში ნიშანი დასვი. ერთ ციფრს შეიძლება ერთი, რამდენიმე ან არც ერთი ასო შეესაბამებოდეს. `
        + `ქულა = სწორი სვეტები მინუს 1 (მაქსიმუმ 5). სრული ქულით: ${o.done} / ${o.items.length}.`)),
    groups.map(([kind, title]) => h("section.geo-section", { style: "margin-top:16px", dataset: { kind } }, h("h2", title),
      h("div.en-topics.hi-maps", o.items.filter((x) => x.kind === kind).map((x) => h("a.pick.en-topic", { href: `#/ph/matching/${x.id}`, dataset: { item: x.id } },
        h("span.pick-title", x.title_ka), h("span.chip", x.topic_name_ka),
        h("span.pick-sub", x.best == null ? "5 ქულა" : `საუკეთესო: ${x.best} / 5 · ${x.attempts}-ჯერ`)))))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function phMatchingView(root, { params, onProfileChanged, router }) {
  const t = await call("ph_matching_get", params.id);
  const started = Date.now();
  const marks = t.left.map(() => new Set());
  let result = null;
  const cells = [];
  const table = h("table.ph-match-grid", h("thead", h("tr", h("th", ""), t.left.map((_, i) => h("th", String(i + 1))))),
    h("tbody", t.letters.map((L, r) => h("tr", h("th", L), t.left.map((_, c) => {
      const cell = h("button.ph-cell", { type: "button", "aria-pressed": "false", "aria-label": `${c + 1} — ${L}`, dataset: { col: String(c), letter: L },
        onclick: (e) => {
          if (result) return;
          const on = !marks[c].has(L);
          if (on) marks[c].add(L); else marks[c].delete(L);
          e.currentTarget.setAttribute("aria-pressed", String(on));
          e.currentTarget.textContent = on ? "✕" : "";
        } });
      cells.push(cell);
      return h("td", cell);
    })))));
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const summary = h("div");
  const explain = h("div");
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/ph/matching" }, "← შესაბამისობის დავალებები"),
      h("h1", t.title_ka), h("p.lead", `${t.topic_name_ka} · 5 ქულა`, t.best != null ? ` · საუკეთესო: ${t.best} / 5` : "")),
    h("section.panel", h("p.prose", richText(t.intro_ka)),
      h("div.grid-2.ph-match-lists",
        h("ol.ph-match-left", t.left.map((x) => h("li", richText(x)))),
        h("ul.ph-match-right", t.right.map((x, i) => h("li", h("b", `${t.letters[i]}. `), richText(x))))),
      h("div.ph-match-wrap", table),
      h("div.setup-start", { style: "margin-top:16px" }, submitBtn)),
    summary, explain,
    h("div.result-actions", { style: "margin-top:16px" },
      t.prev ? h("a.btn.btn-ghost", { href: `#/ph/matching/${t.prev}` }, "← წინა") : null,
      t.next ? h("a.btn.btn-ghost", { href: `#/ph/matching/${t.next}` }, "შემდეგი →") : null),
    h("p.ka-essay-ctx", t.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      result = await call("ph_matching_submit", t.id, marks.map((m) => [...m]), Date.now() - started);
    } catch (err) { toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000); submitBtn.disabled = false; return; }
    for (const cell of cells) {
      const col = result.columns[Number(cell.dataset.col)];
      const L = cell.dataset.letter;
      cell.disabled = true;
      cell.classList.toggle("is-right", col.answer.includes(L));
      cell.classList.toggle("is-wrong", col.chosen.includes(L) && !col.answer.includes(L));
    }
    play(result.score === 5 ? "correct" : "wrong");
    if (result.level?.leveled_up) celebrate(`ახალი დონე: ${result.level.level}!`, "ასე გააგრძელე", "level");
    onProfileChanged?.();
    submitBtn.replaceChildren(icon("repeat"), "თავიდან");
    submitBtn.disabled = false;
    submitBtn.onclick = () => router.resolve();
    summary.replaceChildren(h("section.panel.summary.en-reading-result", { style: "margin-top:16px" },
      h("div.summary-stats",
        h("div.summary-stat", h("b", `${result.score} / 5`), h("span", "ქულა")),
        h("div.summary-stat", h("b", `${result.right_columns} / 6`), h("span", "სწორი სვეტი")),
        h("div.summary-stat", h("b", `+${result.xp}`), h("span", "XP"))),
      h("p.summary-advice", result.advice_ka)));
    explain.replaceChildren(h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "ახსნა"),
      h("ol.ph-match-explain", result.columns.map((c) => h("li", { class: c.correct ? "is-right" : "is-wrong" },
        h("b", richText(c.item_ka)), " → ", c.answer.length ? c.answer.join(", ") : "არც ერთი", ". ", richText(c.explain_ka))))));
    summary.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
