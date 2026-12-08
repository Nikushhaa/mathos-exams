// Georgian language and literature (Phase 13 = Georgian stage 1): the official 2026 exam
// program and test format. Content comes only from content/georgian/*.json (NAEC documents).

import { call } from "../bridge.js";
import { append, h, meter } from "../dom.js";
import { env } from "../app-state.js";

const put = (root, ...children) => append(root, children);   // flattens arrays, skips null

const SHORT_PART = { editing: "რედაქტირება", reading: "10 კითხვა", essay: "თხზულება" };
const PHASE_STATUS = { done: ["მზადაა", ".is-good"], next: ["შემდეგი", ".is-amber"], planned: ["", ""] };

function sourceNote(source) {
  if (!source) return null;
  return h("p.hint.ka-source", "წყარო: ", source.title_ka, source.publisher_ka ? ` — ${source.publisher_ka}` : "", " (naec.ge)");
}

function examBar(exam) {
  return h("div.ka-exam-bar", { role: "img", "aria-label": exam.parts.map((p) => `${p.name_ka}: ${p.points} ქულა`).join(", ") },
    exam.parts.map((p) => h("div.ka-exam-seg", { dataset: { part: p.id }, style: `flex:${p.points}` },
      h("b", `${p.points}`), h("span", SHORT_PART[p.id] || p.name_ka))));
}

function stat(value, label, href) {
  return h(href ? "a.ka-stat" : "div.ka-stat", href ? { href: "#" + href } : null, h("b", String(value)), h("span", label));
}

// ---------------------------------------------------------------- home
function practiceBox(s) {
  const share = (p) => (p.total ? Math.round((p.known / p.total) * 100) : 0);
  const litMistakes = s.mistakes - s.lang_mistakes;
  return h("div.panel.ka-home-practice", { style: "margin-top:16px" },
    h("div.panel-title", "ვარჯიში"),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${share(s.literature)}%`),
        h("span", `ლიტერატურა: ${s.literature.known} / ${s.literature.total} კითხვა`)),
      h("div.summary-stat", h("b", `${share(s.language)}%`),
        h("span", `ენა: ${s.language.known} / ${s.language.total} სავარჯიშო`)),
      h("div.summary-stat", h("b", `${s.editing.done} / ${s.editing.texts}`),
        h("span", "რედაქტირება: უშეცდომოდ გასწორებული ტექსტი")),
      h("div.summary-stat", h("b", `${s.reading.done} / ${s.reading.sets}`),
        h("span", "წაკითხულის გააზრება: უშეცდომოდ"))),
    h("div.result-actions",
      h("a.btn.btn-primary", { href: "#/ka/practice" }, "ლიტერატურის ტესტები"),
      h("a.btn.btn-primary", { href: "#/ka/language-practice" }, "ენის სავარჯიშოები"),
      h("a.btn.btn-primary", { href: "#/ka/editing" }, "ტექსტის რედაქტირება"),
      h("a.btn.btn-primary", { href: "#/ka/reading" }, "წაკითხულის გააზრება"),
      h("a.btn.btn-primary", { href: "#/ka/essay" }, "თხზულება"),
      h("a.btn", { href: "#/ka/exam" }, "გამოცდის სიმულაცია"),
      h("a.btn", { href: "#/ka/progress" }, "პროგრესი"),
      litMistakes ? h("a.btn", { href: "#/ka/practice?scope=mistakes" }, `შეცდომები ლიტერატურაში · ${litMistakes}`) : null,
      s.lang_mistakes ? h("a.btn", { href: "#/ka/language-practice?scope=mistakes" }, `შეცდომები ენაში · ${s.lang_mistakes}`) : null));
}

export async function kaHomeView(root) {
  const [o, stats] = await Promise.all([call("ka_overview"), call("ka_stats")]);
  const c = o.counts;
  put(root, 
    h("div.page-head",
      h("h1", "ქართული ენა და ლიტერატურა"),
      h("p.lead", `ერთიანი ეროვნული გამოცდა, ${o.year} — ოფიციალური საგამოცდო პროგრამისა და ტესტის მიხედვით.`)),
    h("div.notice", h("div",
      h("strong", "მზადაა მთელი საგანი: "),
      "ოფიციალური პროგრამა და გამოცდის ფორმატი, ნაწარმოებების ბარათები და ტექსტები, ",
      h("a", { href: "#/ka/practice" }, "ლიტერატურის ტესტები"), ", ",
      h("a", { href: "#/ka/language" }, "ენის წესები"), " და ",
      h("a", { href: "#/ka/language-practice" }, "სავარჯიშოები"), ", ",
      h("a", { href: "#/ka/editing" }, "ტექსტის რედაქტირება"), ", ",
      h("a", { href: "#/ka/reading" }, "წაკითხულის გააზრება"), ", ",
      h("a", { href: "#/ka/essay" }, "თხზულება"), " და ",
      h("a", { href: "#/ka/exam" }, "გამოცდის სრული სიმულაცია"), ".")),
    practiceBox(stats),
    h("div.grid-2", { style: "margin-top:16px" },
      h("div.panel",
        h("div.panel-title", "გამოცდის ფორმატი"),
        h("p.prose", `${o.exam.total_points} ქულა · ${o.exam.minutes / 60} საათი · ორი ნაწილი`),
        examBar(o.exam),
        h("ul.ka-parts", o.exam.parts.map((p) => h("li", h("span", p.name_ka),
          h("b", `${p.points} ქულა`), h("small", p.tasks > 1 ? `${p.tasks} კითხვა` : "1 დავალება")))),
        h("a.btn", { href: "#/ka/exam-format" }, "დეტალურად")),
      h("div.panel",
        h("div.panel-title", "საგამოცდო პროგრამა"),
        h("div.ka-stats",
          stat(c.language_sections, "ენის ნაწილი", "/ka/language"),
          stat(c.language_items, "ენის საკითხი", "/ka/language"),
          stat(c.authors, "ავტორი", "/ka/literature"),
          stat(c.works, "ნაწარმოები", "/ka/literature"),
          stat(c.terms, "ლიტერატურული ტერმინი", "/ka/literature?tab=terms"),
          stat(c.periods, "ლიტერატურული ეპოქა", "/ka/literature?tab=terms")),
        h("div.filter-chips", { style: "margin-top:12px" }, o.kinds.map((k) =>
          h("a.chip.chip-link", { href: `#/ka/literature?kind=${k.kind}` }, `${k.name_ka} · ${k.count}`))))),
    h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", "ქართულის მომზადების გეგმა"),
      h("ol.roadmap", o.phases.map((p) => {
        const [label, cls] = PHASE_STATUS[p.status] || ["", ""];
        return h("li", { class: p.status === "done" ? "is-done" : p.status === "next" ? "is-current" : "" }, p.name_ka,
          label ? h("span.chip" + cls, label) : h("span"));
      }))),
    sourceNote(o.source),
  );
}

// ---------------------------------------------------------------- language
export async function kaLanguageView(root) {
  const [sections, stats] = await Promise.all([call("ka_language"), call("ka_stats")]);
  const known = (tid) => stats.lang_topics[tid] || { total: 0, known: 0, seen: 0 };
  put(root,
    h("div.page-head.ka-work-head",
      h("div", h("h1", "ქართული ენა"),
        h("p.lead", "ენის საკითხები ოფიციალური საგამოცდო პროგრამიდან: წესი, მაგალითები და სავარჯიშოები თითოეულზე. გამოცდაზე ისინი მოწმდება ტექსტის რედაქტირებით (16 ქულა) და თხზულების ენობრივი შეფასებით.")),
      h("div.actions", h("a.btn.btn-primary", { href: "#/ka/language-practice" }, "ენის სავარჯიშოები"))),
    h("nav.filter-chips", { "aria-label": "ნაწილები" }, sections.map((s, i) =>
      h("a.chip.chip-link", { href: `#/ka/language?s=${s.id}`, onclick: (e) => {
        e.preventDefault(); root.querySelector(`#sec-${s.id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
      } }, `${i + 1}. ${s.name_ka}`))),
    sections.map((s, i) => h("section.panel.ka-section#sec-" + s.id, { style: "margin-top:16px" },
      h("div.ka-sec-head", h("h2.panel-title", `${i + 1}. ${s.name_ka}`),
        h("a.btn.btn-sm", { href: `#/ka/language-practice?section=${s.id}` }, "ვარჯიში ამ ნაწილზე")),
      h("ol.ka-lang-topics", s.topics.map((t) => {
        const k = known(t.id);
        return h("li", h("a.ka-lang-topic", { href: `#/ka/language/${t.id}` },
          h("span.ka-lang-title", t.item_ka),
          h("span.ka-lang-meta", k.seen ? [meter(k.known / k.total), ` ${Math.round((k.known / k.total) * 100)}%`] : `${t.exercises} სავარჯიშო`)));
      })))),
  );
  const target = new URLSearchParams(location.hash.split("?")[1] || "").get("s");
  if (target) requestAnimationFrame(() => root.querySelector(`#sec-${CSS.escape(target)}`)?.scrollIntoView({ block: "start" }));
}

export async function kaLangTopicView(root, { params }) {
  const t = await call("ka_language_topic", params.id);
  put(root,
    h("div.crumbs", h("a", { href: "#/ka/language" }, "ქართული ენა"), " / ", h("a", { href: `#/ka/language?s=${t.section}` }, t.section_name_ka)),
    h("div.page-head.ka-work-head",
      h("div", h("h1", t.title_ka), h("p.lead", `პროგრამის საკითხი: ${t.program_item_ka}`)),
      h("div.actions", h("a.btn.btn-primary", { href: `#/ka/language-practice?topic=${t.id}` }, `სავარჯიშო (${t.exercise_count})`))),
    section("წესი", h("ul.ka-items.ka-rules", t.rules_ka.map((r) => h("li", r)))),
    t.examples?.length ? section("მაგალითები", h("dl.ka-examples", t.examples.map((e) =>
      [h("dt", e.text_ka), e.note_ka ? h("dd", e.note_ka) : h("dd")]))) : null,
    t.mistakes?.length ? section("გავრცელებული შეცდომები", h("ul.ka-items", t.mistakes.map((m) =>
      h("li", h("s.ka-wrong", m.wrong_ka), " → ", h("b", m.right_ka))))) : null,
    h("div.ka-prevnext", { style: "margin-top:16px" },
      t.prev ? h("a.btn", { href: `#/ka/language/${t.prev.id}` }, `← ${t.prev.title_ka}`) : h("span"),
      t.next ? h("a.btn", { href: `#/ka/language/${t.next.id}` }, `${t.next.title_ka} →`) : h("span")),
  );
}

// ---------------------------------------------------------------- literature
export async function kaLiteratureView(root, { query }) {
  const lit = await call("ka_literature");
  const defs = Object.fromEntries((lit.definitions || []).map((d) => [d.term, d]));
  let kind = query.kind || "all";
  let text = "";
  const tab = query.tab === "terms" ? "terms" : "works";

  const list = h("div.ka-authors");
  const filterInput = h("input.input", { type: "search", placeholder: "ფილტრი: ნაწარმოები ან ავტორი", "aria-label": "ფილტრი" });
  const norm = (s) => s.toLowerCase().replace(/[„“"«»!?.,…]/g, "");
  const render = () => {
    const q = norm(text.trim());
    const blocks = lit.authors.map((a) => {
      const works = a.works.filter((w) => (kind === "all" || w.kind === kind)
        && (!q || norm(w.title_ka).includes(q) || norm(a.name_ka).includes(q)));
      if (!works.length) return null;
      return h("div.ka-author",
        h("a.ka-author-name", { href: `#/ka/author/${a.id}` }, h("span.ka-num", `${a.order}`), a.name_ka),
        h("div.ka-works", works.map((w) => h("a.ka-work", { href: `#/ka/work/${w.id}` },
          h("span.ka-work-title", `„${w.title_ka}“`),
          h("span.chip", w.kind_ka),
          w.program_note_ka ? h("small", w.program_note_ka) : null))));
    }).filter(Boolean);
    list.replaceChildren(...(blocks.length ? blocks : [h("p.empty", "ასეთი ნაწარმოები პროგრამაში არ არის.")]));
  };
  filterInput.addEventListener("input", () => { text = filterInput.value; render(); });
  const chips = h("div.filter-chips", [{ kind: "all", name_ka: "ყველა" }, ...lit.kinds].map((k) =>
    h("button.chip.chip-pick", { type: "button", "aria-pressed": String(k.kind === kind), dataset: { kind: k.kind },
      onclick: () => { kind = k.kind; for (const b of chips.children) b.setAttribute("aria-pressed", String(b.dataset.kind === kind)); render(); } },
    k.name_ka)));

  const works = h("div", h("div.ka-toolbar", filterInput, chips), list);
  const terms = h("div",
    h("div.panel",
      h("div.panel-title", "ლიტერატურული პროცესის ძირითადი ეტაპები"),
      h("ol.ka-periods", lit.periods_ka.map((p) => h("li", p)))),
    lit.terms.map((g) => h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", g.name_ka),
      h("dl.ka-defs", g.terms_ka.map((t) => {
        const d = defs[t];
        return [h("dt", h("a", { href: `#/ka/term/${encodeURIComponent(t)}` }, t)), h("dd", d ? d.definition_ka : "")];
      })))));

  const tabBtn = (id, label) => h("a.tab" + (tab === id ? ".is-active" : ""), { href: `#/ka/literature${id === "terms" ? "?tab=terms" : ""}`,
    "aria-current": tab === id ? "page" : null }, label);
  put(root, 
    h("div.page-head", h("h1", "ლიტერატურა"),
      h("p.lead", `${lit.authors.length} ავტორი და ${lit.authors.reduce((n, a) => n + a.works.length, 0)} ნაწარმოები — 2026 წლის საგამოცდო პროგრამის თანმიმდევრობით.`)),
    h("div.tabs", tabBtn("works", "ავტორები და ნაწარმოებები"), tabBtn("terms", "ტერმინები და ეპოქები")),
    tab === "terms" ? terms : works);
  if (tab === "works") render();
}

// ---------------------------------------------------------------- work / author / term / reader
const section = (title, ...body) => h("section.panel.ka-card-sec", { style: "margin-top:16px" }, h("h2.panel-title", title), ...body);
const paras = (list) => list.map((t) => h("p.prose.ka-para", t));

export async function kaWorkView(root, { params }) {
  const w = await call("ka_work", params.id);
  const c = w.card;
  const authorLine = [h("a", { href: `#/ka/author/${w.author.id}` }, w.author.name_ka),
    w.author.years_ka ? ` (${w.author.years_ka})` : "", " · ", w.kind_ka, c?.written_ka ? ` · ${c.written_ka}` : ""];
  put(root,
    h("div.crumbs", h("a", { href: "#/ka/literature" }, "ლიტერატურა"), " / ", h("a", { href: `#/ka/author/${w.author.id}` }, w.author.name_ka)),
    h("div.page-head.ka-work-head",
      h("div", h("h1", `„${w.title_ka}“`), h("p.lead", authorLine)),
      h("div.actions", h("a.btn" + (w.has_text ? ".btn-primary" : ""), { href: `#/ka/read/${w.id}` },
        w.has_text ? "ტექსტის კითხვა" : "ტექსტი / ჩემი ფაილი"),
        h("a.btn.ka-test-btn", { href: `#/ka/practice?work=${w.id}` }, "ტესტი ამ ნაწარმოებზე"))),
    h("div.panel.ka-program-box",
      h("div.panel-title", "საგამოცდო პროგრამაში"),
      h("p.prose", w.program_note_ka || "ნაწარმოები სრულად შედის პროგრამაში."),
      w.parts_ka ? [h("p.prose", { style: "margin-top:8px" }, "პროგრამაში შესული ნაწილები:"),
        h("ol.ka-items", w.parts_ka.map((p) => h("li", p)))] : null),
    c ? [
      section("მოკლე შინაარსი", paras(c.summary_ka)),
      c.characters?.length ? section("პერსონაჟები", h("dl.ka-chars", c.characters.map((ch) => [h("dt", ch.name_ka), h("dd", ch.description_ka)]))) : null,
      h("div.grid-2.ka-theme", { style: "margin-top:16px" },
        h("div.panel", h("h2.panel-title", "თემა"), h("p.prose", c.theme_ka)),
        h("div.panel", h("h2.panel-title", "იდეა"), h("p.prose", c.idea_ka))),
      section("მხატვრული თავისებურებები", h("ul.ka-items", c.features_ka.map((f) => h("li", f)))),
      c.context_ka ? section("ისტორიული და ლიტერატურული კონტექსტი", paras(c.context_ka)) : null,
      c.quotes?.length ? section("ციტატები ტექსტიდან", c.quotes.map((q) => h("blockquote.ka-quote",
        h("p.ka-verse", q.text_ka), q.note_ka ? h("small", q.note_ka) : null))) : null,
      section("გამოცდისთვის დაიმახსოვრე", h("ul.ka-items.ka-focus", c.exam_focus_ka.map((f) => h("li", f)))),
      w.terms_here.length ? section("ტერმინები, რომელთა მაგალითიც ეს ნაწარმოებია",
        h("div.ka-terms", w.terms_here.map((t) => h("a.ka-term", { href: `#/ka/term/${encodeURIComponent(t.term)}` }, t.term)))) : null,
      c.note_ka ? h("p.hint.ka-note", c.note_ka) : null,
      h("p.hint.ka-sources", "წყაროები: ", c.sources.map((s, i) => [i ? "; " : "", s.title])),
    ] : h("div.notice", { style: "margin-top:16px" }, "ამ ნაწარმოების ბარათი ჯერ მზადდება."),
    w.other_works.length ? h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", `${w.author.name_ka} — სხვა ნაწარმოებები პროგრამაში`),
      h("div.ka-works", w.other_works.map((x) => h("a.ka-work", { href: `#/ka/work/${x.id}` },
        h("span.ka-work-title", `„${x.title_ka}“`), h("span.chip", x.kind_ka))))) : null,
  );
}

export async function kaAuthorView(root, { params }) {
  const a = await call("ka_author", params.id);
  const c = a.card;
  put(root,
    h("div.crumbs", h("a", { href: "#/ka/literature" }, "ლიტერატურა")),
    h("div.page-head", h("h1", a.name_ka),
      h("p.lead", [c?.years_ka, c?.period, `პროგრამის ${a.order}-ე ავტორი`].filter(Boolean).join(" · "))),
    c ? h("div.panel", h("div.panel-title", "მთავარი ფაქტები"), h("ul.ka-items", c.facts_ka.map((f) => h("li", f)))) : null,
    h("div.panel", { style: "margin-top:16px" }, h("div.panel-title", `ნაწარმოებები პროგრამაში (${a.works.length})`),
      h("div.ka-works", a.works.map((w) => h("a.ka-work", { href: `#/ka/work/${w.id}` },
        h("span.ka-work-title", `„${w.title_ka}“`), h("span.chip", w.kind_ka),
        w.program_note_ka ? h("small", w.program_note_ka) : null)))),
    c ? h("p.hint.ka-sources", "წყარო: ", c.sources.map((s, i) => [i ? "; " : "", s.title])) : null,
  );
}

export async function kaTermView(root, { params }) {
  const t = await call("ka_term", params.term);
  put(root,
    h("div.crumbs", h("a", { href: "#/ka/literature?tab=terms" }, "ტერმინები და ეპოქები")),
    h("div.page-head", h("h1", t.term)),
    h("div.panel", h("p.prose.ka-definition", t.definition_ka),
      t.example_ka || t.example_work ? h("div.ka-example",
        h("strong", "მაგალითი: "), t.example_ka || "",
        t.example_quote_ka ? h("blockquote.ka-quote", h("p.ka-verse", t.example_quote_ka)) : null,
        t.example_work ? h("p", { style: "margin-top:8px" },
          h("a", { href: `#/ka/work/${t.example_work}` }, `„${t.example_title_ka}“ — ნაწარმოების ბარათი`)) : null) : null),
  );
}

export async function kaReaderView(root, { params }) {
  const [w, t] = await Promise.all([call("ka_work", params.id), call("ka_text", params.id)]);
  let size = 18;
  const body = h("article.ka-reader-text", { style: `font-size:${size}px` });
  const info = h("div.ka-reader-info");
  const fileInput = h("input", { type: "file", accept: ".md,.txt,text/plain,text/markdown", hidden: true });
  const status = h("p.hint", { role: "status" });

  const renderText = (text, query = "") => {
    body.replaceChildren();
    const q = query.trim();
    let hits = 0;
    for (const block of text.split(/\n{2,}/)) {
      const isHeading = block.startsWith("## ");
      const el = h(isHeading ? "h3" : "p.ka-verse");
      const content = isHeading ? block.slice(3) : block;
      if (q && content.includes(q)) {
        const pieces = content.split(q);
        pieces.forEach((piece, i) => { el.append(piece); if (i < pieces.length - 1) { el.append(h("mark", q)); hits++; } });
      } else {
        el.textContent = content;
      }
      body.append(el);
    }
    return hits;
  };
  const search = h("input.input", { type: "search", placeholder: "ტექსტში ძიება", "aria-label": "ტექსტში ძიება" });
  search.addEventListener("input", () => {
    const hits = renderText(t.body, search.value);
    status.textContent = search.value.trim() ? `ნაპოვნია: ${hits}` : "";
    body.querySelector("mark")?.scrollIntoView({ block: "center" });
  });
  const setSize = (d) => { size = Math.max(14, Math.min(28, size + d)); body.style.fontSize = `${size}px`; };

  fileInput.addEventListener("change", async () => {
    const file = fileInput.files[0];
    if (!file) return;
    try {
      await call("ka_save_text", w.id, await file.text());
      location.reload();
    } catch (err) { status.textContent = err.messageKa; }
  });
  const removeOwn = async () => {
    if (!confirm("წავშალო შენი ფაილი ამ ნაწარმოებისთვის?")) return;
    await call("ka_delete_text", w.id);
    location.reload();
  };

  if (t.origin === "bundled") {
    const src = t.meta.source || "";
    const where = src.includes("wikisource.org") ? "ქართული ვიკიწყარო" : (src.match(/^https:\/\/(?:www\.)?([^/]+)/)?.[1] || "ღია წყარო");
    info.append(h("p.hint.ka-reader-source", "ტექსტის წყარო: ", where, " (", src, "). ",
      t.meta.note || "გამოცემა შეიძლება ოდნავ განსხვავდებოდეს სასკოლო გამოცემისგან."));
  } else if (t.origin === "user") {
    info.append(h("p.hint", env.web ? "ეს შენი ფაილია — ინახება მხოლოდ შენს ანგარიშზე, სხვა მომხმარებლები მას ვერ ხედავენ."
      : "ეს შენი ფაილია (შენახულია შენს კომპიუტერში, MathOS-ის საქაღალდეში: texts/georgian)."));
  }

  put(root,
    h("div.crumbs", h("a", { href: `#/ka/work/${w.id}` }, `„${w.title_ka}“`)),
    h("div.page-head", h("h1", `„${w.title_ka}“`), h("p.lead", w.author.name_ka)),
    h("div.ka-reader-tools",
      t.body ? [search, h("button.btn", { type: "button", onclick: () => setSize(-2), "aria-label": "შრიფტის შემცირება" }, "ა−"),
        h("button.btn", { type: "button", onclick: () => setSize(2), "aria-label": "შრიფტის გაზრდა" }, "ა+")] : null,
      h("button.btn", { type: "button", onclick: () => fileInput.click() }, t.origin === "user" ? "ფაილის შეცვლა" : "ჩემი ფაილის დამატება (.md / .txt)"),
      t.origin === "user" ? h("button.btn.btn-ghost", { type: "button", onclick: removeOwn }, "ჩემი ფაილის წაშლა") : null,
      fileInput),
    status, info,
    t.body ? h("div.panel.ka-reader", body)
      : h("div.panel.panel-quiet", h("p.prose", w.has_text === false && !t.has_bundled
        ? "ამ ნაწარმოების ტექსტი პროგრამაში არ არის: ავტორი ჯერ არ არის საჯარო საკუთრებაში (საავტორო უფლება 70 წელი გრძელდება) ან ტექსტი ღია წყაროში ვერ მოიძებნა. "
          + (env.web ? "თუ ტექსტი ფაილად გაქვს (.md ან .txt), დაამატე — ის მხოლოდ შენს ანგარიშზე შეინახება და სხვები ვერ ნახავენ."
            : "თუ ტექსტი ფაილად გაქვს (.md ან .txt), დაამატე — ის მხოლოდ შენს კომპიუტერში შეინახება.")
        : "ტექსტი არ არის.")),
  );
  if (t.body) renderText(t.body);
}

// ---------------------------------------------------------------- exam format
export async function kaExamFormatView(root) {
  const f = await call("ka_exam_format");
  put(root, 
    h("div.page-head", h("h1", "გამოცდის ფორმატი"),
      h("p.lead", `${f.year} წლის ტესტი: მაქსიმალური ქულა ${f.total_points}, დრო — ${f.minutes / 60} საათი.`)),
    examBar({ parts: f.parts }),
    f.parts.map((p) => h("section.panel.ka-part", { style: "margin-top:16px", dataset: { part: p.id } },
      h("div.ka-part-head", h("h2.panel-title", p.name_ka), h("span.chip.is-amber", `${p.points} ქულა`),
        h("span.chip", p.tasks.length > 1 ? `დავალებები ${p.tasks[0]}–${p.tasks[p.tasks.length - 1]}` : `დავალება ${p.tasks[0]}`)),
      h("p.prose", p.description_ka),
      h("ul.ka-items", p.rules_ka.map((r) => h("li", r))),
      p.example_prompt_ka ? h("blockquote.ka-quote", h("small", "2026 წლის თემა (I ტექსტი):"), h("p", p.example_prompt_ka)) : null)),
    h("div.panel", { style: "margin-top:16px" },
      h("div.panel-title", "ტესტით მოწმდება"),
      h("ul.ka-items", f.skills_ka.map((s) => h("li", s)))),
    h("div.panel.panel-quiet", { style: "margin-top:16px" },
      h("div.panel-title", "წყაროები"),
      h("ul.ka-items", f.sources.map((s) => h("li", s.title_ka)))),
  );
}
