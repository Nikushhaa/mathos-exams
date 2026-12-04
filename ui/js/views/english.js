// English (Phase 21 = English stage e1): home, the official 2026 program (B1) and the test format.
// The other stages live in engrammar.js, envocab.js, enreading.js, enuse.js, enessay.js and enexam.js.
// Content comes only from content/english/*.json (NAEC documents, cited in the files).

import { call } from "../bridge.js";
import { append, h } from "../dom.js";

const PHASE_STATUS = { done: ["მზადაა", ".is-good"], next: ["შემდეგი", ".is-amber"], planned: ["", ""],
  skipped: ["გამოტოვებული", ".is-warn"] };

function taskBar(tasks) {
  return h("div.en-exam-bar", { role: "img", "aria-label": tasks.map((t) => `${t.n}. ${t.name_ka}: ${t.points} ქულა`).join(", ") },
    tasks.map((t) => h("div.en-exam-seg", { dataset: { task: t.id }, style: `flex:${t.points}`, title: t.name_ka },
      h("b", String(t.points)), h("span", `${t.n}. ${t.skill_ka}`))));
}

function sources(list) {
  return h("div.panel.panel-quiet", { style: "margin-top:16px" },
    h("div.panel-title", "წყაროები"),
    h("ul.ka-items", list.filter(Boolean).map((s) => h("li", s.title_ka))));
}

// ---------------------------------------------------------------- home
export async function enHomeView(root) {
  const o = await call("en_overview");
  append(root, [
    h("div.page-head",
      h("h1", "ინგლისური ენა"),
      h("p.lead", `ერთიანი ეროვნული გამოცდა, ${o.year} — დონე ${o.level}; ${o.exam.total_points} ქულა, `
        + `${Math.floor(o.exam.minutes / 60)} საათი და ${o.exam.minutes % 60} წუთი, ${o.exam.tasks.length} დავალება.`)),
    h("div.notice", h("div",
      h("strong", "ინგლისური მზადაა. "),
      "პროგრამა და ფორმატი, გრამატიკა, ლექსიკა და ტესტის მე-2–მე-7 დავალებები, თხზულება და გამოცდის სიმულაცია. ",
      "მოსმენა (1-ლი დავალება, 8 ქულა) აპში არ არის — ის ოფლაინია და ჩანაწერები არ აქვს.")),
    h("div.result-actions", { style: "margin-top:12px" },
      h("a.btn.btn-primary", { href: "#/en/exam" }, "გამოცდის სიმულაცია"),
      h("a.btn", { href: "#/en/essay" }, "თხზულება"),
      h("a.btn", { href: "#/en/progress" }, "პროგრესი")),
    h("div.grid-2", { style: "margin-top:16px" },
      h("div.panel",
        h("div.panel-title", "გამოცდის ფორმატი"),
        h("p.prose", `${o.exam.total_points} ქულა · ${o.exam.items} კითხვა · ${o.exam.minutes} წუთი`),
        taskBar(o.exam.tasks),
        h("ul.ka-parts", o.exam.tasks.map((t) => h("li", h("span", `${t.n}. ${t.name_ka}`),
          h("b", `${t.points} ქულა`), h("small", t.type === "open" ? "ღია დავალება" : `${t.items} კითხვა`)))),
        h("a.btn", { href: "#/en/exam-format" }, "დეტალურად")),
      h("div.panel",
        h("div.panel-title", "საგამოცდო პროგრამა"),
        h("div.ka-stats",
          h("a.ka-stat", { href: "#/en/program" }, h("b", o.level), h("span", "დონე")),
          h("a.ka-stat", { href: "#/en/program" }, h("b", String(o.counts.skills)), h("span", "უნარი")),
          h("a.ka-stat", { href: "#/en/program#grammar" }, h("b", String(o.counts.grammar_groups)), h("span", "გრამატიკული საკითხი"))),
        h("a.btn", { href: "#/en/program", style: "margin-top:12px" }, "პროგრამა")),
      h("div.panel",
        h("div.panel-title", "გრამატიკა"),
        h("div.ka-stats",
          h("a.ka-stat", { href: "#/en/grammar" }, h("b", String(o.counts.grammar_topics)), h("span", "საკითხი")),
          h("a.ka-stat", { href: "#/en/grammar" }, h("b", `${o.grammar.known} / ${o.grammar.exercises}`), h("span", "ნასწავლი სავარჯიშო")),
          h("a.ka-stat", { href: "#/en/grammar?scope=mistakes" }, h("b", String(o.grammar.mistakes)), h("span", "გასასწორებელი"))),
        h("a.btn.btn-primary", { href: "#/en/grammar", style: "margin-top:12px" }, "ვარჯიში")),
      h("div.panel",
        h("div.panel-title", "ლექსიკა"),
        h("div.ka-stats",
          h("a.ka-stat", { href: "#/en/vocabulary" }, h("b", String(o.counts.vocab_words)), h("span", "სიტყვა")),
          h("a.ka-stat", { href: "#/en/vocabulary" }, h("b", `${o.vocab.known} / ${o.vocab.exercises}`), h("span", "ნასწავლი სავარჯიშო")),
          h("a.ka-stat", { href: "#/en/vocabulary" }, h("b", `${o.vocab.texts.done} / ${o.vocab.texts.texts}`), h("span", "მე-4 დავალების ტექსტი"))),
        h("a.btn.btn-primary", { href: "#/en/vocabulary", style: "margin-top:12px" }, "ვარჯიში")),
      h("div.panel",
        h("div.panel-title", "კითხვა"),
        h("div.ka-stats",
          h("a.ka-stat", { href: "#/en/reading" }, h("b", String(o.counts.reading_texts)), h("span", "ტექსტი")),
          h("a.ka-stat", { href: "#/en/reading" }, h("b", String(o.reading.tried)), h("span", "ნაცადი")),
          h("a.ka-stat", { href: "#/en/reading" }, h("b", String(o.reading.done)), h("span", "უშეცდომოდ"))),
        h("a.btn.btn-primary", { href: "#/en/reading", style: "margin-top:12px" }, "ვარჯიში")),
      h("div.panel",
        h("div.panel-title", "გრამატიკული ტექსტი და დიალოგი"),
        h("div.ka-stats",
          h("a.ka-stat", { href: "#/en/use" }, h("b", `${o.counts.cloze_texts} + ${o.counts.dialogues}`), h("span", "ტექსტი + დიალოგი")),
          h("a.ka-stat", { href: "#/en/use" }, h("b", String(o.use.tried)), h("span", "ნაცადი")),
          h("a.ka-stat", { href: "#/en/use" }, h("b", String(o.use.done)), h("span", "უშეცდომოდ"))),
        h("a.btn.btn-primary", { href: "#/en/use", style: "margin-top:12px" }, "ვარჯიში")),
      h("div.panel",
        h("div.panel-title", "თხზულება"),
        h("div.ka-stats",
          h("a.ka-stat", { href: "#/en/essay" }, h("b", String(o.counts.essay_prompts)), h("span", "თემა")),
          h("a.ka-stat", { href: "#/en/essay" }, h("b", String(o.essay.submitted)), h("span", "ჩაბარებული")),
          h("a.ka-stat", { href: "#/en/essay" }, h("b", String(o.essay.assessed)), h("span", "შეფასებული"))),
        h("a.btn.btn-primary", { href: "#/en/essay", style: "margin-top:12px" }, "წერა"))),
    h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", "ინგლისურის მომზადების გეგმა"),
      h("ol.roadmap", o.phases.map((p) => {
        const [label, cls] = PHASE_STATUS[p.status] || ["", ""];
        return h("li", { class: p.status === "done" ? "is-done" : p.status === "next" ? "is-current" : "" }, p.name_ka,
          label ? h("span.chip" + cls, label) : h("span"));
      }))),
    o.source ? h("p.hint.ka-source", "წყარო: ", o.source.title_ka, " — ", o.source.publisher_ka) : null,
  ]);
}

// ---------------------------------------------------------------- program
export async function enProgramView(root) {
  const p = await call("en_program");
  append(root, [
    h("div.page-head", h("h1", "საგამოცდო პროგრამა"),
      h("p.lead", `${p.year} წელი · დონე ${p.level}. ჩამონათვალი ოფიციალური პროგრამიდანაა; წესები და სავარჯიშოები — „გრამატიკის“ გვერდზე.`)),
    h("div.grid-2",
      p.skills.map((s) => h("section.panel", { id: s.id },
        h("div.panel-title", s.name_ka),
        h("ul.ka-items", s.items_ka.map((i) => h("li", i)))))),
    h("section.panel#grammar", { style: "margin-top:16px" },
      h("div.panel-title", "გრამატიკული საკითხების ჩამონათვალი — ინგლისური"),
      h("ol.en-grammar", p.grammar.map((g) => h("li", { id: g.id },
        h("div.en-grammar-head", h("b", g.name_ka), h("span.chip", g.name_en),
          h("a.btn.btn-sm.btn-ghost", { href: `#/en/grammar/${g.id}` }, "წესი და სავარჯიშოები →")),
        h("ul.ka-items", g.items_ka.map((i) => h("li", i))))))),
    p.notes_ka?.length ? h("div.notice", { style: "margin-top:16px" }, h("div", p.notes_ka.join(" "))) : null,
    sources([p.source]),
  ]);
}

// ---------------------------------------------------------------- exam format
export async function enExamFormatView(root) {
  const f = await call("en_exam_format");
  const e = f.essay;
  append(root, [
    h("div.page-head", h("h1", "გამოცდის ფორმატი"),
      h("p.lead", `${f.year} წლის ტესტი: ${f.tasks.length} დავალება, ${f.items} კითხვა, მაქსიმალური ქულა ${f.total_points}, `
        + `დრო — ${Math.floor(f.minutes / 60)} საათი და ${f.minutes % 60} წუთი. ${f.pass_ka}`)),
    taskBar(f.tasks),
    f.tasks.map((t) => h("section.panel.ka-part", { style: "margin-top:16px", dataset: { task: t.id } },
      h("div.ka-part-head", h("h2.panel-title", `${t.n}. ${t.name_ka}`), h("span.chip.is-amber", `${t.points} ქულა`),
        h("span.chip", t.type === "open" ? "ღია დავალება" : `${t.items} კითხვა · თითო 1 ქულა`)),
      h("p.prose", t.description_ka),
      t.example_prompt_en ? h("blockquote.ka-quote", h("small", "ნიმუში (NAEC-ის კრებული):"), h("p", { lang: "en" }, t.example_prompt_en)) : null)),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", `თხზულების შეფასება — ${e.criteria.reduce((n, c) => n + c.max, 0)} ქულა (${e.words_min}–${e.words_max} სიტყვა)`),
      h("div.grid-2", e.criteria.map((c) => h("div",
        h("h3.en-crit-title", `${c.name_ka} — ${c.max} ქულა`),
        h("table.ka-exam-table", h("tbody", c.bands.map((b) => h("tr", h("td.num", h("b", b.range)), h("td", b.text_ka)))))))),
      h("div.panel-title", { style: "margin-top:16px" }, "წესები"),
      h("ul.ka-items", e.rules_ka.map((r) => h("li", r))),
      h("p.ka-essay-ctx", e.note_ka)),
    sources(f.sources),
  ]);
}

// ---------------------------------------------------------------- later stages
// Old placeholder links: the parts that exist now open directly; listening explains why it is missing.
const MOVED = { grammar: "/en/grammar", vocabulary: "/en/vocabulary", reading: "/en/reading", "use-of-english": "/en/use",
  essay: "/en/essay", exam: "/en/exam" };

export function enSoonView(root, { params }) {
  if (MOVED[params.what]) { location.hash = "#" + MOVED[params.what]; return; }
  if (params.what !== "listening") { location.hash = "#/en"; return; }
  append(root, [h("div.panel.planned",
    h("span.chip.is-warn.phase-badge", "ინგლისური — ეტაპი e6, გამოტოვებული"),
    h("h1", "მოსმენა"),
    h("p", "ტესტის 1-ლი დავალება (8 ქულა) აპში არ არის: აპი ოფლაინ მუშაობს და გამოცდის ტიპის ჩანაწერები არ აქვს. "
      + "გამოცდის სიმულაცია ამიტომ 62 ქულიანია. მოსმენისთვის გამოიყენე NAEC-ის ოფიციალური კრებულების ჩანაწერები."))]);
}
