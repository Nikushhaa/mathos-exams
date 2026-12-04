// History: home, the official 2026 program (11 exam topics) and the test format (stage h1, NAEC documents cited
// in the files); topic cards (h2); chronology/persons practice (h3) and closed questions (h4) — the last three
// written for the app (content/history/cards.json, questions.json). The exercise player is shared with English.

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";
import { progressLine, startPractice } from "./engrammar.js";
import { svgNode } from "../svg.js";

const PHASE_STATUS = { done: ["მზადაა", ".is-good"], next: ["შემდეგი", ".is-amber"], planned: ["", ""], skipped: ["გამოტოვებული", ".is-warn"] };
const fmtTime = (m) => `${Math.floor(m / 60)} საათი და ${m % 60} წუთი`;

function taskBar(tasks) {
  return h("div.en-exam-bar.hi-exam-bar", { role: "img", "aria-label": tasks.map((t) => `${t.numbers}. ${t.name_ka}: ${t.points} ქულა`).join(", ") },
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
export async function hiHomeView(root) {
  const o = await call("hi_overview");
  append(root, [
    h("div.page-head",
      h("h1", "ისტორია"),
      h("p.lead", `ერთიანი ეროვნული გამოცდა, ${o.year}: ${o.exam.total_points} ქულა, ${fmtTime(o.exam.minutes)}, `
        + `${o.exam.items} დავალება (ოთხი ტიპის).`)),
    o.exam_sim.open ? h("div.notice", h("div", h("strong", "გამოცდა მიმდინარეობს. "), h("a", { href: `#/hi/exam/${o.exam_sim.open.id}` }, "გაგრძელება"))) : null,
    h("div.grid-3.hi-start", { style: "margin-top:16px" },
      practiceCard("#/hi/cards", "book", "საკითხების ბარათები",
        `${o.counts.cards} საკითხი · ${o.counts.dates} თარიღი · ${o.counts.persons} პიროვნება · ${o.counts.terms} ტერმინი`),
      practiceCard("#/hi/chronology", "clock", "ქრონოლოგია და პირები", statLine(o.practice.chrono)),
      practiceCard("#/hi/tests", "check", "დახურული დავალებები (1–35)", statLine(o.practice.tests)),
      practiceCard("#/hi/map", "eye", "ისტორიული რუკა (36)",
        `${o.practice.maps.maps} რუკა, თითოში 6 კითხვა · უშეცდომოდ: ${o.practice.maps.done}`),
      practiceCard("#/hi/event", "pen", "მოვლენის ანალიზი (37)", `${o.practice.events.items} მოვლენა · ნაცადი: ${o.practice.events.tried}`),
      practiceCard("#/hi/source", "book", "წყაროს ანალიზი (38)", `${o.practice.sources.items} წყარო · ნაცადი: ${o.practice.sources.tried}`),
      practiceCard("#/hi/exam", "clock", "გამოცდის სიმულაცია",
        o.exam_sim.last ? `ბოლო: ${o.exam_sim.last.total} / ${o.exam_sim.last.max_points}` : `${o.exam_sim.max_points} ქულა · ${fmtTime(o.exam_sim.minutes)}`),
      practiceCard("#/hi/progress", "chart", "პროგრესი", "საკითხები, დავალებები, გამოცდები")),
    h("div.grid-2", { style: "margin-top:16px" },
      h("div.panel",
        h("div.panel-title", "გამოცდის ფორმატი"),
        h("p.prose", `${o.exam.total_points} ქულა · ${fmtTime(o.exam.minutes)}`),
        taskBar(o.exam.tasks),
        h("ul.ka-parts", o.exam.tasks.map((t) => h("li", h("span", `${t.numbers}. ${t.name_ka}`),
          h("b", `${t.points} ქულა`), h("small", t.type === "open" ? "ღია დავალება" : `${t.items} კითხვა`)))),
        h("a.btn", { href: "#/hi/exam-format" }, "დეტალურად")),
      h("div.panel",
        h("div.panel-title", "საგამოცდო პროგრამა"),
        h("ol.hi-sections", o.sections.map((s) => h("li", h("a", { href: `#/hi/program#${s.id}` }, s.name_ka),
          h("small", ` · ${s.items}`)))),
        h("a.btn", { href: "#/hi/program", style: "margin-top:12px" }, "პროგრამა"))),
    h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", "ისტორიის მომზადების გეგმა"),
      h("ol.roadmap", o.phases.map((p) => {
        const [label, cls] = PHASE_STATUS[p.status] || ["", ""];
        return h("li", { class: p.status === "done" ? "is-done" : p.status === "next" ? "is-current" : "" }, p.name_ka,
          label ? h("span.chip" + cls, label) : h("span"));
      }))),
    o.source ? h("p.hint.ka-source", "წყარო: ", o.source.title_ka, " — ", o.source.publisher_ka) : null,
  ]);
}

// ---------------------------------------------------------------- program
export async function hiProgramView(root) {
  const p = await call("hi_program");
  append(root, [
    h("div.page-head", h("h1", "საგამოცდო პროგრამა"),
      h("p.lead", `${p.year} წელი · ${p.sections.length} საგამოცდო საკითხი. ჩამონათვალი ოფიციალური პროგრამიდანაა; `
        + "თითოეულ საკითხს აქვს ბარათი მთავარი ფაქტებით, თარიღებით, პირებითა და ტერმინებით.")),
    h("ol.en-grammar.hi-program", p.sections.map((s) => h("li.panel", { id: s.id },
      h("div.en-grammar-head", h("b", s.name_ka), h("span.chip", `${s.items_ka.length} ქვესაკითხი`),
        h("a.btn.btn-sm", { href: `#/hi/cards/${s.id}` }, "ბარათი")),
      h("ul.ka-items", s.items_ka.map((i) => h("li", i)))))),
    p.notes_ka?.length ? h("div.notice", { style: "margin-top:16px" }, h("div", p.notes_ka.join(" "))) : null,
    sources([p.source]),
  ]);
}

// ---------------------------------------------------------------- exam format
export async function hiExamFormatView(root) {
  const f = await call("hi_exam_format");
  append(root, [
    h("div.page-head", h("h1", "გამოცდის ფორმატი"),
      h("p.lead", `${f.year} წლის ტესტი: ${f.items} დავალება, მაქსიმალური ქულა ${f.total_points}, დრო — ${fmtTime(f.minutes)}. ${f.pass_ka}`)),
    taskBar(f.tasks),
    f.tasks.map((t) => h("section.panel.ka-part", { style: "margin-top:16px", dataset: { task: t.id } },
      h("div.ka-part-head", h("h2.panel-title", `${t.type_ka}: ${t.name_ka}`), h("span.chip.is-amber", `${t.points} ქულა`),
        h("span.chip", `დავალება ${t.numbers}`), h("span.chip", t.type === "open" ? "ღია" : "დახურული")),
      h("p.prose", t.description_ka),
      h("p.prose", h("b", "მოწმდება: "), t.checks_ka),
      h("p.prose", h("b", "შეფასება: "), t.scoring_ka),
      t.parts ? h("table.ka-exam-table", h("tbody", t.parts.map((x) => h("tr", h("td.num", h("b", x.n)), h("td", x.what_ka),
        h("td.num", `${x.points} ქულა`))))) : null,
      t.rules_ka ? h("ul.ka-items", t.rules_ka.map((r) => h("li", r))) : null,
      t.example_ka ? h("blockquote.ka-quote", h("small", "ნიმუში (2025 წლის ტესტი):"), h("p", t.example_ka)) : null,
      t.note_ka ? h("p.ka-essay-ctx", t.note_ka) : null)),
    f.note_ka ? h("p.ka-essay-ctx", { style: "margin-top:12px" }, f.note_ka) : null,
    sources(f.sources),
  ]);
}

// ---------------------------------------------------------------- cards (h2)
export async function hiCardsView(root) {
  const o = await call("hi_cards");
  append(root, [
    h("div.page-head", h("h1", "საკითხების ბარათები"),
      h("p.lead", "პროგრამის 11 საკითხი: მოკლე მიმოხილვა, მთავარი ფაქტები, თარიღები, პიროვნებები და ტერმინები. ",
        "ბარათიდან შეგიძლია პირდაპირ ივარჯიშო.")),
    h("div.en-topics.hi-cards", o.cards.map((c) => h("a.pick.en-topic", { href: `#/hi/cards/${c.id}`, dataset: { card: c.id } },
      h("span.pick-title", `${c.n}. ${c.name_ka}`),
      h("span.pick-sub", `${c.facts} ფაქტი · ${c.dates} თარიღი · ${c.persons} პიროვნება · ${c.terms} ტერმინი`),
      progressLine({ ...c.progress.chrono, total: c.progress.chrono.total + c.progress.tests.total,
        known: c.progress.chrono.known + c.progress.tests.known, seen: c.progress.chrono.seen + c.progress.tests.seen })))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function hiCardView(root, { params }) {
  const c = await call("hi_card", params.id);
  const pc = c.progress.chrono, pt = c.progress.tests;
  append(root, [
    h("div.page-head",
      h("a.btn.btn-ghost.btn-sm", { href: "#/hi/cards" }, "← ბარათები"),
      h("h1", `${c.n}. ${c.name_ka}`),
      h("p.lead", c.overview_ka)),
    h("div.result-actions",
      h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "chrono") },
        icon("play"), `ქრონოლოგია და პირები (${c.chrono})`),
      h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: c.id, count: 10 }, "tests") },
        icon("check"), `დახურული კითხვები (${c.tests})`),
      pc.seen > pc.known || pt.seen > pt.known ? h("span.chip.is-warn", `გასასწორებელი: ${pc.seen - pc.known + pt.seen - pt.known}`) : null),
    h("section.panel", { style: "margin-top:16px", id: "facts" },
      h("div.panel-title", "მთავარი ფაქტები"), h("ul.ka-items.hi-facts", c.facts_ka.map((f) => h("li", f)))),
    h("section.panel", { style: "margin-top:16px", id: "dates" },
      h("div.panel-title", "თარიღები"),
      h("table.ka-exam-table.hi-dates", h("tbody", c.dates.map((d) => h("tr",
        h("td.hi-when", h("b", d.when_ka), d.approx ? h("small", " (მიახლ.)") : null), h("td", d.event_ka)))))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", { id: "persons" }, h("div.panel-title", "პიროვნებები"),
        h("dl.hi-dl", c.persons.flatMap((p) => [h("dt", p.name_ka), h("dd", p.about_ka)]))),
      h("section.panel", { id: "terms" }, h("div.panel-title", "ტერმინები"),
        h("dl.hi-dl", c.terms.flatMap((t) => [h("dt", t.term_ka), h("dd", t.def_ka)])))),
    c.program_items_ka.length ? h("details.panel.panel-quiet", { style: "margin-top:16px" },
      h("summary.panel-title", `პროგრამის ქვესაკითხები (${c.program_items_ka.length})`),
      h("ul.ka-items", c.program_items_ka.map((i) => h("li", i)))) : null,
    h("div.result-actions", { style: "margin-top:16px" },
      c.prev ? h("a.btn.btn-ghost", { href: `#/hi/cards/${c.prev}` }, "← წინა საკითხი") : null,
      c.next ? h("a.btn.btn-ghost", { href: `#/hi/cards/${c.next}` }, "შემდეგი საკითხი →") : null),
    h("p.ka-essay-ctx", c.note_ka),
  ]);
}

// ---------------------------------------------------------------- practice setup (h3, h4)
const COUNTS = [5, 10, 15, 20];
const GROUP_LABELS = [[null, "ყველაფერი"], ["dates", "თარიღები და თანმიმდევრობა"], ["persons", "პიროვნებები"], ["terms", "ტერმინები"]];

function segmented(label, items, current, onPick) {
  const seg = h("div.segmented", { role: "group", "aria-label": label },
    items.map(([id, text]) => h("button.seg", { type: "button", "aria-pressed": String(id === current), dataset: { value: String(id) },
      onclick: (e) => { onPick(id); for (const b of seg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); } }, text)));
  return seg;
}

async function practiceSetup(root, query, kind) {
  const o = await call(kind === "chrono" ? "hi_chrono_overview" : "hi_tests_overview");
  const st = o.stats;
  const cfg = { scope: query.scope === "mistakes" ? "mistakes" : "all", count: 10, id: null, dir: null };
  const topicSelect = h("select.select", { "aria-label": "საკითხი", onchange: (e) => { cfg.id = e.target.value || null; } },
    h("option", { value: "" }, "ყველა საკითხი"),
    o.topics.map((t) => h("option", { value: t.id }, `${t.name_en.replace("საკითხი ", "")}. ${t.title_ka} (${t.exercises})`)));
  const isChrono = kind === "chrono";
  append(root, [
    h("div.page-head", h("h1", isChrono ? "ქრონოლოგია და პირები" : "დახურული დავალებები"),
      h("p.lead", isChrono
        ? `${st.exercises} კითხვა ბარათების მიხედვით: რა როდის მოხდა, რა მოხდა ადრე, მოვლენების თანმიმდევრობა, ვინ იყო ესა თუ ის პიროვნება და რას ნიშნავს ტერმინი.`
        : `${st.exercises} დახურული კითხვა (ოთხი პასუხიდან ერთი სწორია) — როგორც გამოცდის 1–35 დავალებებში. ყოველ პასუხს ახსნა მოსდევს.`)),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${st.known} / ${st.exercises}`), h("span", "ნასწავლი")),
      h("div.summary-stat", h("b", String(st.seen)), h("span", "ნანახი")),
      h("div.summary-stat", h("b", String(st.mistakes)), h("span", "გასასწორებელი")),
      h("div.summary-stat", h("b", `${st.today.correct} / ${st.today.answered}`), h("span", "დღეს სწორი"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "რა ივარჯიშო"),
      segmented("რა ივარჯიშო", [["all", "ყველა"], ["new", "ჯერ უნახავი"], ["mistakes", `ჩემი შეცდომები (${st.mistakes})`]], cfg.scope,
        (v) => { cfg.scope = v; }),
      isChrono ? [h("div.panel-title", { style: "margin-top:16px" }, "კითხვების ტიპი"),
        segmented("კითხვების ტიპი", GROUP_LABELS.map(([id, t]) => [id, id ? `${t} (${o.groups[id]})` : t]), null, (v) => { cfg.dir = v; })] : null,
      h("div.panel-title", { style: "margin-top:16px" }, "საკითხი"), topicSelect,
      h("div.panel-title", { style: "margin-top:16px" }, "რაოდენობა"),
      segmented("რაოდენობა", COUNTS.map((n) => [n, String(n)]), cfg.count, (v) => { cfg.count = v; }),
      h("div.setup-start", { style: "margin-top:16px" },
        h("button.btn.btn-primary", { type: "button", onclick: () => {
          const scope = cfg.scope === "all" && cfg.id ? "topic" : cfg.scope;
          startPractice({ scope, id: cfg.id, dir: cfg.dir, count: cfg.count }, kind);
        } }, icon("play"), "დაწყება"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "საკითხების მიხედვით"),
      h("div.en-topics", o.topics.map((t) => h("button.pick.en-topic", { type: "button", dataset: { topic: t.id },
        onclick: () => startPractice({ scope: "topic", id: t.id, dir: cfg.dir, count: cfg.count }, kind) },
        h("span.pick-title", `${t.name_en.replace("საკითხი ", "")}. ${t.title_ka}`),
        progressLine(st.topics[t.id]))))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export const hiChronoView = (root, { query }) => practiceSetup(root, query, "chrono");
export const hiTestsView = (root, { query }) => practiceSetup(root, query, "tests");

// ---------------------------------------------------------------- historical map (h5, exam task 36)
const MC = ["ა", "ბ", "გ", "დ"];

// The map task is shared with geography (stage g3): the same page, other texts and endpoints.
const HI_MAP = {
  list: "hi_map_list", get: "hi_map", submit: "hi_map_submit", base: "/hi/map", title: "ისტორიული რუკა", back: "← ისტორიული რუკები",
  chip: "36-ე დავალება", qn: "36.", section: (m) => `საკითხი ${m.section_n}`,
  lead: (o) => `გამოცდის 36-ე დავალების ფორმატი: რუკა და ექვსი დახურული კითხვა (თითო — 1 ქულა). ${o.maps.length} რუკა; `
    + `უშეცდომოდ შესრულებული: ${o.done} / ${o.maps.length}.`,
  how: ["ჯერ სათაური და პირობითი ნიშნები წაიკითხე — რას ნიშნავს თითოეული ფერი, ისარი და ნიშანი. კითხვების უმეტესობაზე ",
    "პასუხი თვითონ რუკაზეა; ზოგი კითხვა კი მოვლენის ისტორიულ კონტექსტსაც მოითხოვს."],
  taskLead: (m) => `36-ე დავალება · ${m.section_name_ka}. დააკვირდი რუკას და თითო კითხვაზე ოთხი პასუხიდან აირჩიე სწორი.`,
};

export async function mapListView(root, cfg) {
  const o = await call(cfg.list);
  append(root, [
    h("div.page-head", h("h1", cfg.title), h("p.lead", cfg.lead(o))),
    h("div.notice", h("div", h("strong", "როგორ მუშაობ რუკასთან: "), ...cfg.how)),
    h("div.en-topics.hi-maps", { style: "margin-top:16px" }, o.maps.map((m) => h("a.pick.en-topic", { href: `#${cfg.base}/${m.id}`, dataset: { map: m.id } },
      h("span.pick-title", m.title_ka),
      h("span.chip", cfg.section(m)),
      h("span.pick-sub", m.best == null ? `${m.questions} კითხვა` : `საუკეთესო: ${m.best} / ${m.questions} · ${m.attempts}-ჯერ`)))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export const hiMapListView = (root) => mapListView(root, HI_MAP);
export const hiMapView = (root, ctx) => mapTaskView(root, ctx, HI_MAP);

export async function mapTaskView(root, { params, onProfileChanged, router }, cfg) {
  const m = await call(cfg.get, params.id);
  const started = Date.now();
  const answers = new Array(m.questions.length).fill(null);
  let result = null;
  const count = h("span.chip", `0 / ${answers.length}`);

  const qEls = m.questions.map((q, i) => {
    const btns = q.options.map((label, k) => h("button.en-opt", { type: "button", "aria-pressed": "false", dataset: { value: String(k) },
      onclick: (e) => {
        if (result) return;
        answers[i] = k;
        for (const b of e.currentTarget.parentElement.children) b.setAttribute("aria-pressed", String(b === e.currentTarget));
        count.textContent = `${answers.filter((a) => a !== null).length} / ${answers.length}`;
      } }, h("b", MC[k]), h("span", label)));
    const res = h("div.en-q-result");
    const el = h("div.en-rq", { dataset: { n: String(q.n) } },
      h("div.en-rq-head", h("span.en-rq-n", `${cfg.qn}${q.n}`), h("span", q.q_ka)),
      h("div.en-mc", { role: "group", "aria-label": `კითხვა ${cfg.qn}${q.n}` }, btns), res);
    return { el, res, btns };
  });

  const mapBox = h("div.hi-map-box", { role: "img", "aria-label": m.title_ka }, svgNode(m.svg));
  const zoom = h("button.btn.btn-ghost.btn-sm.hi-map-zoom", { type: "button", "aria-pressed": "false", onclick: () => {
    const on = mapView.classList.toggle("is-wide");
    zoom.setAttribute("aria-pressed", String(on));
    zoom.lastChild.textContent = on ? "კითხვები გვერდით" : "რუკა მთელ სიგანეზე";
  } }, icon("eye"), h("span", "რუკა მთელ სიგანეზე"));
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const summary = h("div");
  const mapView = h("div.hi-map-task",
    h("section.panel.hi-map-panel", h("div.hi-map-tools", h("span.chip", cfg.chip), zoom), mapBox),
    h("section.panel.en-reading-qs", qEls.map((x) => x.el),
      h("div.setup-start", { style: "margin-top:16px" }, submitBtn, count)));
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: `#${cfg.base}` }, cfg.back),
      h("h1", m.title_ka),
      h("p.lead", cfg.taskLead(m),
        m.best != null ? ` საუკეთესო შედეგი: ${m.best} / ${m.questions.length}.` : "")),
    summary,
    mapView,
    h("div.result-actions", { style: "margin-top:16px" },
      m.prev ? h("a.btn.btn-ghost", { href: `#${cfg.base}/${m.prev}` }, "← წინა რუკა") : null,
      m.next ? h("a.btn.btn-ghost", { href: `#${cfg.base}/${m.next}` }, "შემდეგი რუკა →") : null),
    h("p.ka-essay-ctx", m.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      result = await call(cfg.submit, m.id, answers, Date.now() - started);
    } catch (err) {
      toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000);
      submitBtn.disabled = false;
      return;
    }
    result.questions.forEach((r, i) => {
      const q = qEls[i];
      for (const b of q.btns) {
        const v = Number(b.dataset.value);
        b.disabled = true;
        b.classList.toggle("is-right", v === r.answer);
        b.classList.toggle("is-wrong", v === r.chosen && !r.correct);
      }
      q.el.classList.add(r.correct ? "is-right" : "is-wrong");
      q.res.replaceChildren(h("b", r.correct ? "სწორია. " : r.chosen === null ? "პასუხი არ აგირჩევია. " : "არასწორია. "), r.explain_ka);
    });
    play(result.score === result.total ? "correct" : "wrong");
    if (result.level?.leveled_up) celebrate(`ახალი დონე: ${result.level.level}!`, "ასე გააგრძელე", "level");
    onProfileChanged?.();
    submitBtn.disabled = false;
    submitBtn.replaceChildren(icon("repeat"), "თავიდან");
    submitBtn.onclick = () => router.resolve();
    summary.replaceChildren(h("section.panel.summary.en-reading-result",
      h("div.summary-stats",
        h("div.summary-stat", h("b", `${result.score} / ${result.total}`), h("span", "ქულა")),
        h("div.summary-stat", h("b", `+${result.xp}`), h("span", "XP"))),
      h("p.summary-advice", result.advice_ka)));
    summary.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

// ---------------------------------------------------------------- later stages
const SOON = {
};

export function hiSoonView(root, { params }) {
  const item = SOON[params.what];
  if (!item) { location.hash = "#/hi"; return; }
  const [title, stage, features] = item;
  append(root, [h("div.panel.planned",
    h("span.chip.is-amber.phase-badge", `ისტორია — ეტაპი ${stage}`),
    h("h1", title),
    h("p", "ეს ნაწილი ჯერ მზადდება და მომდევნო ეტაპებზე დაემატება:"),
    h("ul", features.map((f) => h("li", f))))]);
}
