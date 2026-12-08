// English exam simulation and progress (Phase 26 = English stage e8): #/en/exam (format + history),
// #/en/exam/:id (the timed session — tasks 2–7 — or its result) and #/en/progress.
// Task 1 (listening) is not in the app, so a simulation is worth 62 of the test's 70 points.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { paragraphs } from "./enuse.js";
import { countWords, wordChip, wordHint } from "./enessay.js";

const ABCD = ["A", "B", "C", "D"];
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { dateStyle: "medium", timeStyle: "short" }) : "");
const fmtLeft = (ms) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);

// ---------------------------------------------------------------- overview
export async function enExamListView(root, { router }) {
  const o = await call("en_exam_overview");
  const start = async () => {
    try { const x = await call("en_exam_start"); router.go(`/en/exam/${x.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  append(root, [
    h("div.page-head", h("h1", "გამოცდის სიმულაცია"),
      h("p.lead", `ტესტის მე-2–მე-7 დავალებები ერთ სესიაში: ${o.max_points} ქულა, ${Math.floor(o.minutes / 60)} საათი და ${o.minutes % 60} წუთი.`)),
    h("div.notice", h("div", h("strong", "მოსმენა (1-ლი დავალება, 8 ქულა) არ შედის: "),
      `აპი ოფლაინია და ჩანაწერები არ აქვს. ამიტომ მაქსიმუმი ${o.max_points} ქულაა ${o.test_points}-ის ნაცვლად; შედეგთან პროცენტიც ჩანს. `,
      "დრო ტესტის სრული დროა — მოსმენისთვის განკუთვნილი წუთები თხზულებისთვის დაგრჩება.")),
    h("section.panel", { style: "margin-top:16px" },
      h("table.ka-exam-table", h("thead", h("tr", h("th", "დავალება"), h("th", ""), h("th", "ქულა"))),
        h("tbody", o.parts.map((p) => h("tr", h("td", `${p.task}.`), h("td", p.name_ka), h("td.num", h("b", String(p.points))))))),
      h("div.setup-start", { style: "margin-top:16px" },
        o.open
          ? h("a.btn.btn-primary.btn-lg", { href: `#/en/exam/${o.open.id}` }, icon("play"), `გაგრძელება (დარჩა ${fmtLeft(o.open.remaining_ms)})`)
          : h("button.btn.btn-primary.btn-lg", { type: "button", disabled: o.available ? null : true, onclick: start }, icon("play"), "გამოცდის დაწყება"),
        h("span.ka-essay-ctx", "მასალა ისე შეირჩევა, რომ ჯერ ის ტექსტები მოხვდეს, რომლებიც ნაკლებად გაგიკეთებია."))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "ჩემი გამოცდები"),
      o.history.length
        ? h("table.ka-exam-table", h("tbody", o.history.map((x) => h("tr",
          h("td", h("a", { href: `#/en/exam/${x.id}` }, fmtDate(x.started_at))),
          h("td", x.finished ? (x.total === null ? `${x.auto} + თხზულება ?` : `${x.total} / ${x.max_points} (${pct(x.total, x.max_points)}%)`) : "მიმდინარე"),
          h("td", x.essay_source === "ai" ? h("span.chip.is-info", "თხზულება: AI") : null)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
  ]);
}

// ---------------------------------------------------------------- session
export async function enExamView(root, { params, onProfileChanged }) {
  let x = await call("en_exam_get", params.id);
  if (x.finished) { renderResult(root, x); return; }
  const st = { matching: [], mc: [], vocab: {}, cloze: {}, dialogue: {}, essay_text: "", essay_ms: 0, ...x.state };
  for (const k of ["matching", "mc"]) while (st[k].length < 8) st[k].push(null);
  let part = "matching";
  let dirty = false;
  let saveTimer = null;
  let finishing = false;
  const deadline = Date.now() + x.remaining_ms;
  let essayTick = Date.now();

  const timer = h("b.ka-exam-timer");
  const saved = h("span.ka-essay-ctx");
  const tabs = h("div.segmented.ka-exam-tabs", { role: "tablist" });
  const view = h("div.ka-exam-body");
  const finishBtn = h("button.btn.btn-primary", { type: "button", onclick: () => finish(false) }, icon("check"), "დასრულება");

  const save = async () => {
    clearTimeout(saveTimer);
    if (!dirty || finishing) return;
    dirty = false;
    try { await call("en_exam_save", x.id, st); saved.textContent = `შენახულია ${new Date().toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`; }
    catch (err) { dirty = true; saved.textContent = err.messageKa || "ვერ შეინახა"; }
  };
  const touch = () => { dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(save, 1500); renderTabs(); };

  const filled = {
    matching: () => st.matching.filter((a) => a !== null).length,
    mc: () => st.mc.filter((a) => a !== null).length,
    vocab: () => Object.values(st.vocab).filter(Boolean).length,
    cloze: () => Object.values(st.cloze).filter((v) => v !== null && v !== undefined).length,
    dialogue: () => Object.values(st.dialogue).filter(Boolean).length,
    essay: () => countWords(st.essay_text),
  };
  const sizes = { matching: 8, mc: 8, vocab: 12, cloze: 12, dialogue: 6 };

  async function finish(auto) {
    if (finishing) return;
    if (!auto && !finishBtn.dataset.confirm) {
      finishBtn.dataset.confirm = "1";
      const empty = x.parts.filter((p) => (p.key === "essay" ? !st.essay_text.trim() : filled[p.key]() < sizes[p.key])).map((p) => p.task);
      toast((empty.length ? `ბოლომდე შეუვსებელი დავალებები: ${empty.join(", ")}. ` : "") + "დასასრულებლად კიდევ ერთხელ დააჭირე „დასრულებას“.", 5000);
      return;
    }
    finishing = true;
    clearInterval(clock);
    finishBtn.disabled = true;
    try {
      x = await call("en_exam_finish", x.id, st);
      onProfileChanged?.();
      root.replaceChildren();
      renderResult(root, x);
      document.getElementById("main")?.scrollTo?.(0, 0);
    } catch (err) {
      finishing = false;
      finishBtn.disabled = false;
      toast(err.messageKa || "ვერ დასრულდა.", 4000);
    }
  }

  const clock = setInterval(() => {
    if (!root.isConnected) { clearInterval(clock); save(); return; }
    const left = deadline - Date.now();
    timer.textContent = fmtLeft(left);
    timer.classList.toggle("is-low", left < 15 * 60000);
    if (part === "essay" && document.hasFocus()) st.essay_ms += Date.now() - essayTick;
    essayTick = Date.now();
    if (left <= 0) { toast("დრო ამოიწურა — გამოცდა სრულდება.", 4000); finish(true); }
  }, 1000);
  const autosave = setInterval(() => { if (!root.isConnected) { clearInterval(autosave); return; } save(); }, 30000);

  function renderTabs() {
    tabs.replaceChildren(...x.parts.map((p) => {
      const n = filled[p.key]();
      const badge = p.key === "essay" ? (n ? `${n} სიტყვა` : "") : `${n}/${sizes[p.key]}`;
      return h("button.seg", { type: "button", "aria-pressed": String(p.key === part), dataset: { part: p.key },
        onclick: () => { part = p.key; render(); } }, `${p.task}. · ${p.points}`, h("small.ka-exam-badge", badge));
    }));
  }

  // paragraphs with A–F labels (matching) or plain (mc)
  const textPanel = (t) => h("section.panel.en-reading-text",
    t.intro_en ? h("p.en-intro", { lang: "en" }, t.intro_en) : null,
    t.paragraphs.map((p) => h("div.en-para", t.task === "matching" ? h("b.en-para-letter", p.letter) : null,
      h("div", p.who ? h("div.en-para-who", p.who) : null, h("p", { lang: "en" }, p.text)))));

  function renderReading(key) {
    const t = x[key];
    const matching = key === "matching";
    view.replaceChildren(
      h("p.prose", matching ? "იპოვე აბზაცი (A–F), სადაც თითოეულ კითხვაზე პასუხია. ზოგი აბზაცი ერთზე მეტ კითხვას შეესაბამება."
        : "წაიკითხე ტექსტი და თითო კითხვაზე აირჩიე სწორი პასუხი (A–D)."),
      h("h2", { lang: "en" }, t.title_en),
      h("div.en-reading", textPanel(t),
        h("section.panel.en-reading-qs",
          matching ? h("p.en-q-intro", { lang: "en" }, t.q_intro) : null,
          t.questions.map((q, i) => h("div.en-rq",
            h("div.en-rq-head", h("span.en-rq-n", String(q.n)), h("span", { lang: "en" }, q.q_en)),
            h("div" + (matching ? ".en-letters" : ".en-mc"), (matching ? "ABCDEF".split("") : q.options).map((label, k) => {
              const value = matching ? label : k;
              return h("button.en-opt" + (matching ? ".en-opt-letter" : ""), { type: "button", "aria-pressed": String(st[key][i] === value),
                dataset: { value: String(value) },
                onclick: (ev) => {
                  st[key][i] = st[key][i] === value ? null : value;
                  for (const b of ev.currentTarget.parentElement.children) b.setAttribute("aria-pressed", "false");
                  ev.currentTarget.setAttribute("aria-pressed", String(st[key][i] === value));
                  touch();
                } }, matching ? label : [h("b", ABCD[k]), h("span", { lang: "en" }, label)]);
            })))))));
  }

  function gapSelect(map, n, options, used) {
    const sel = h("select.en-gap", { "aria-label": `გამოტოვება ${n}`, dataset: { gap: String(n) },
      onchange: () => {
        map[n] = sel.value === "" ? null : (typeof options[0][0] === "number" ? Number(sel.value) : sel.value);
        if (map[n] === null) delete map[n];
        touch();
        if (used) render();                      // refresh which words are taken
      } },
      h("option", { value: "" }, `(${n}) —`),
      options.map(([value, label]) => h("option", { value: String(value), selected: map[n] === value ? true : null,
        disabled: used && used.has(value) && map[n] !== value ? true : null }, label)));
    return h("span.en-gap-wrap", h("small", String(n)), sel);
  }

  function renderVocab() {
    const t = x.vocab;
    const used = new Set(Object.values(st.vocab).filter(Boolean));
    const opts = t.words.map((w) => [w.word, `${w.letter}. ${w.word}`]);
    view.replaceChildren(
      h("p.prose", "ჩასვი ტექსტში 12 სიტყვა 14-დან (A–N). თითო სიტყვა ერთხელ გამოიყენება, ორი ზედმეტია."),
      h("h2", { lang: "en" }, t.title_en),
      h("div.en-task4",
        h("section.panel.en-task4-text", { lang: "en" }, paragraphs(t.parts, (n) => gapSelect(st.vocab, n, opts, used)).map((p) => h("p", p))),
        h("aside.panel.en-task4-side", h("div.panel-title", "სიტყვები"),
          h("div.en-bank", t.words.map((w) => h("span.en-bank-word", { class: used.has(w.word) ? "is-used" : "" }, h("b", w.letter), h("span", { lang: "en" }, w.word)))))));
  }

  function renderCloze() {
    const t = x.cloze;
    const byGap = Object.fromEntries(t.gaps.map((g) => [g.n, g.options]));
    view.replaceChildren(
      h("p.prose", "თითო გამოტოვებულ ადგილას ოთხი ვარიანტიდან (A–D) აირჩიე სწორი დამხმარე სიტყვა."),
      h("h2", { lang: "en" }, t.title_en),
      h("section.panel.en-task4-text", { lang: "en" },
        paragraphs(t.parts, (n) => gapSelect(st.cloze, n, byGap[n].map((o, k) => [k, `${ABCD[k]}. ${o}`]))).map((p) => h("p", p))));
  }

  function renderDialogue() {
    const t = x.dialogue;
    const used = new Set(Object.values(st.dialogue).filter(Boolean));
    const opts = t.sentences.map((s) => [s.letter, s.letter]);
    view.replaceChildren(
      h("p.prose", "დიალოგის 6 გამოტოვებულ ადგილას ჩასვი წინადადებები 8-დან (A–H); ორი ზედმეტია."),
      h("h2", { lang: "en" }, t.title_en),
      h("div.en-task4",
        h("section.panel.en-dialogue", { lang: "en" }, h("p.ka-essay-ctx", { lang: "ka" }, t.situation_ka),
          t.lines.map((l) => h("div.en-line" + ("gap" in l ? ".is-gap" : ""), h("b.en-who", l.who + ":"),
            "gap" in l ? gapSelect(st.dialogue, l.gap, opts, used) : h("span", l.text)))),
        h("aside.panel.en-task4-side.en-dialogue-side", h("div.panel-title", "წინადადებები"),
          h("div.en-bank.en-sentences", t.sentences.map((s) => h("div.en-bank-word", { class: used.has(s.letter) ? "is-used" : "" },
            h("b", s.letter), h("span", { lang: "en" }, s.text)))))));
  }

  function renderEssay() {
    const area = h("textarea.ka-edit-area.ka-essay-area", { lang: "en", spellcheck: "false", rows: 16, "aria-label": "თხზულება" });
    area.value = st.essay_text;
    const stats = h("div.ka-essay-stats");
    const show = () => { const w = countWords(area.value); stats.replaceChildren(wordChip(w), h("span.ka-essay-ctx", wordHint(w))); };
    area.addEventListener("input", () => { st.essay_text = area.value; show(); touch(); });
    show();
    view.replaceChildren(
      h("p.prose", `დაწერე თხზულება ${x.essay_rules.words_min}–${x.essay_rules.words_max} სიტყვით.`),
      h("section.panel", h("p.ka-essay-statement", { lang: "en" }, h("b", x.prompt.prompt_en), " ", x.prompt.task_en)),
      h("div.ka-read-layout",
        h("div.ka-read-side", h("section.panel", stats, area)),
        h("div.ka-read-side", h("p.ka-essay-ctx", "სახელი არ დაწერო — ეს 0 ქულას იწვევს. ჩაბარების შემდეგ თხზულებას თვითონ შეაფასებ კრიტერიუმებით (ან AI-ით)."))));
    area.focus();
  }

  function render() {
    renderTabs();
    ({ matching: () => renderReading("matching"), mc: () => renderReading("mc"), vocab: renderVocab, cloze: renderCloze,
      dialogue: renderDialogue, essay: renderEssay })[part]();
  }

  append(root, [
    h("div.ka-exam-bar",
      h("div.ka-exam-bar-left", h("span", "დარჩა: "), timer, saved),
      tabs,
      h("div.ka-exam-bar-right", finishBtn)),
    view,
  ]);
  timer.textContent = fmtLeft(x.remaining_ms);
  render();
}

function renderResult(root, x) {
  const r = x.result;
  const total = r.total;
  const partRow = (p) => {
    const d = r.parts[p.key];
    return h("tr", h("td", `${p.task}.`), h("td", p.name_ka),
      h("td.num", h("b", `${d.score} / ${d.total}`)),
      h("td", !d.answered ? "არ გიპასუხია" : d.wrong.length ? `შეცდომა: ${d.wrong.join(", ")}` : "ყველა სწორია"));
  };
  const links = { matching: `/en/reading/${x.matching.id}`, mc: `/en/reading/${x.mc.id}`, vocab: `/en/vocabulary/texts/${x.vocab.id}`,
    cloze: `/en/use/${x.cloze.id}`, dialogue: `/en/use/${x.dialogue.id}` };
  append(root, [
    h("div.ka-edit-head", h("a.btn.btn-ghost.btn-sm", { href: "#/en/exam" }, "← გამოცდები"),
      h("h1", "გამოცდის შედეგი"), h("p.ka-essay-ctx", `დაიწყო ${fmtDate(x.started_at)}${r.over_time ? " · დრო ამოიწურა" : ""}`)),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${r.auto} / 46`), h("span", "მე-2–მე-6 დავალებები")),
      h("div.summary-stat", h("b", r.essay === null ? "? / 16" : `${r.essay} / 16`), h("span", r.essay_source === "ai" ? "თხზულება (AI)" : "თხზულება")),
      h("div.summary-stat.ka-exam-total", h("b", total === null ? `${r.auto} + ?` : `${total} / ${r.max_points}`), h("span", "სულ")),
      h("div.summary-stat", h("b", total === null ? "—" : `${pct(total, r.max_points)}%`), h("span", "პროცენტი"))),
    r.essay === null && r.essay_id ? h("div.notice", { style: "margin-top:16px" }, h("div",
      h("strong", "თხზულების ქულა ჯერ არ არის. "), "შეაფასე ის Fluency და Accuracy კრიტერიუმებით (ან მიიღე AI-შეფასება) — ჯამი აქ თავისით განახლდება. ",
      h("a.btn.btn-primary.btn-sm", { href: `#/en/essay/${r.essay_id}` }, "თხზულების შეფასება"))) : null,
    r.essay_missing_ka ? h("div.notice", { style: "margin-top:16px" }, h("div", r.essay_missing_ka)) : null,
    h("section.panel", { style: "margin-top:16px" },
      h("table.ka-exam-table", h("tbody",
        x.parts.filter((p) => p.key !== "essay").map((p) => [partRow(p), h("tr.en-exam-link", h("td"), h("td", { colspan: "3" },
          h("a", { href: "#" + links[p.key] }, "ახსნები ამ დავალებაზე →")))]).flat(),
        h("tr", h("td", "7."), h("td", "თხზულება"), h("td.num", h("b", r.essay === null ? "? / 16" : `${r.essay} / 16`)),
          h("td", r.essay_id ? h("a", { href: `#/en/essay/${r.essay_id}` }, "თხზულება და შეფასება") : "არ დაწერილა"))))),
    h("p.ka-essay-ctx", "ქულები სავარაუდოა: მასალა აპისთვის არის დაწერილი, თხზულებას კი შენ (ან AI) აფასებ. მოსმენა (8 ქულა) არ შედის."),
    h("div.result-actions", h("a.btn.btn-primary", { href: "#/en/exam" }, "გამოცდები"), h("a.btn", { href: "#/en/progress" }, "ჩემი პროგრესი")),
  ]);
}

// ---------------------------------------------------------------- progress
export async function enProgressView(root) {
  const p = await call("en_progress");
  const bar = (label, known, total, href) => h(href ? "a.ka-prog-row" : "div.ka-prog-row", href ? { href: "#" + href } : null,
    h("span.ka-prog-label", label), meter(total ? known / total : 0), h("span.ka-prog-num", `${known} / ${total}`));
  const route = (t) => (t.group === "vocabulary" ? `/en/vocabulary/texts/${t.id}` : t.group === "reading" ? `/en/reading/${t.id}` : `/en/use/${t.id}`);
  const groupName = { vocabulary: "მე-4 დავალება — ლექსიკა", reading: "მე-2 და მე-3 დავალებები — კითხვა", use: "მე-5 და მე-6 დავალებები" };
  const exams = p.exams.slice().reverse();
  append(root, [
    h("div.page-head", h("h1", "პროგრესი — ინგლისური"), h("p.lead", "რა ისწავლე და სად გჭირდება მეტი ვარჯიში.")),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${pct(p.grammar_totals.known, p.grammar_totals.exercises)}%`), h("span", "გრამატიკის სავარჯიშოები")),
      h("div.summary-stat", h("b", `${pct(p.vocab_totals.known, p.vocab_totals.exercises)}%`), h("span", "ლექსიკის სავარჯიშოები")),
      h("div.summary-stat", h("b", String(p.essays.submitted)), h("span", "ჩაბარებული თხზულება")),
      h("div.summary-stat", h("b", String(p.exams.length)), h("span", "გამოცდის სიმულაცია"))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", h("div.panel-title", "გრამატიკა — საკითხების მიხედვით"),
        p.grammar.map((t) => bar(t.title_ka, t.known, t.total, `/en/grammar/${t.id}`)),
        h("div.panel-title", { style: "margin-top:16px" }, "ლექსიკა — თემების მიხედვით"),
        p.vocab.map((t) => bar(t.title_ka, t.known, t.total, t.id === "v-families" ? "/en/vocabulary/families" : `/en/vocabulary/${t.id.slice(2)}`))),
      h("section.panel",
        Object.entries(groupName).map(([g, name]) => [
          h("div.panel-title", { style: "margin-top:8px" }, `${name} — საუკეთესო შედეგი`),
          p.tasks.filter((t) => t.group === g).map((t) => bar(t.title_en, t.best ?? 0, t.total, route(t)))]).flat(),
        h("div.panel-title", { style: "margin-top:16px" }, "თხზულება"),
        h("p.prose", `ჩაბარებული: ${p.essays.submitted}; შეფასებული: ${p.essays.assessed}; სულ ${p.essays.words} სიტყვა.`))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", `გამოცდის სიმულაციები (მაქსიმუმ ${p.max_points})`),
      exams.length
        ? h("div.ka-exam-chart", exams.map((x) => {
          const total = x.total ?? x.auto;
          return h("a.ka-exam-col", { href: `#/en/exam/${x.id}`, title: fmtDate(x.started_at) },
            h("span.ka-exam-col-val", x.total === null ? `${x.auto}+?` : String(x.total)),
            h("span.ka-exam-col-bar", { style: `height:${Math.max(4, (total / p.max_points) * 160)}px` }),
            h("span.ka-exam-col-date", new Date(x.started_at).toLocaleDateString("ka-GE", { day: "numeric", month: "short" })));
        }))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია. ", h("a", { href: "#/en/exam" }, "დაიწყე სიმულაცია"))),
  ]);
}

