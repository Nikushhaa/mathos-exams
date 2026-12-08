// Georgian exam simulation and progress (Phase 20 = Georgian stage 8): #/ka/exam (format + history),
// #/ka/exam/:id (the 3-hour session or its result) and #/ka/progress.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";

const LETTERS = ["ა", "ბ", "გ", "დ"];
const WORD = /[ა-ჿ\w]+(?:-[ა-ჿ\w]+)*/g;
const countWords = (t) => (t.match(WORD) || []).length;
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { dateStyle: "medium", timeStyle: "short" }) : "");
const fmtLeft = (ms) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
};
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);

// ---------------------------------------------------------------- overview
export async function kaExamListView(root, { router }) {
  const data = await call("ka_exam_overview");
  const parts = data.format.parts;
  const start = async () => {
    try { const x = await call("ka_exam_start"); router.go(`/ka/exam/${x.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  append(root, [
    h("div.page-head", h("h1", "გამოცდის სიმულაცია"),
      h("p.lead", `ზუსტად ისე, როგორც ივლისის ტესტში: ${data.format.total_points} ქულა, ${data.minutes / 60} საათი, სამი ნაწილი.`)),
    h("div.ka-exam-parts", parts.map((p, i) => h("section.panel.ka-exam-part",
      h("div.ka-exam-part-head", h("span.chip.is-amber", `${p.points} ქულა`), h("b", p.name_ka)),
      h("p.prose", p.description_ka),
      p.rules_ka?.length ? h("ul.ka-exam-rules", p.rules_ka.map((r) => h("li", r))) : null,
      h("p.ka-essay-ctx", ["ერთი ტექსტი, მთლიანად გადასაწერი ცარიელ ველში; ქულა — გამოცდის სქემით (8 + 2 + 6).",
        "ორი ტექსტიდან ირჩევ ერთს და პასუხობ მის 10 კითხვას.",
        "თხზულება არჩეულ ტექსტზე; ქულას შენი თვითშეფასება (ან AI-შეფასება) იძლევა."][i])))),
    h("div.notice", { style: "margin-top:16px" }, h("div",
      h("strong", "როგორ მუშაობს: "),
      "დრო იწყება „დაწყებისთანავე“ და არ ჩერდება, ფანჯარა რომ დახურო. ნაწერი თავისით ინახება. დრო რომ ამოიწურება, ",
      "გამოცდა თავისით დასრულდება. ტექსტები და კითხვები აპისთვის არის დაწერილი — ქულა სავარაუდოა.")),
    h("div.setup-start", { style: "margin-top:16px" },
      data.open
        ? h("a.btn.btn-primary.btn-lg", { href: `#/ka/exam/${data.open.id}` }, icon("play"),
          `გაგრძელება (დარჩა ${fmtLeft(data.open.remaining_ms)})`)
        : h("button.btn.btn-primary.btn-lg", { type: "button", disabled: data.available ? null : true, onclick: start },
          icon("play"), "გამოცდის დაწყება"),
      h("a.btn", { href: "#/ka/progress" }, "ჩემი პროგრესი")),
    h("div.panel-title", { style: "margin-top:24px" }, "ჩემი გამოცდები"),
    data.history.filter((x) => x.finished).length
      ? h("table.ka-exam-table", h("thead", h("tr", h("th", "თარიღი"), h("th", "I (16)"), h("th", "II (10)"),
        h("th", "III (34)"), h("th", "სულ (60)"), h("th", ""))),
      h("tbody", data.history.filter((x) => x.finished).map((x) => h("tr",
        h("td", fmtDate(x.started_at)), h("td.num", String(x.editing)), h("td.num", String(x.reading)),
        h("td.num", x.essay === null ? "—" : `${x.essay}${x.essay_source === "ai" ? " (AI)" : ""}`),
        h("td.num", h("b", x.total === null ? `${x.auto} + ?` : String(x.total))),
        h("td", h("a", { href: `#/ka/exam/${x.id}` }, "შედეგი"))))))
      : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია."),
  ]);
}

// ---------------------------------------------------------------- session / result
export async function kaExamView(root, { params, router, onProfileChanged }) {
  let x = await call("ka_exam_get", params.id);
  if (x.finished) { renderResult(root, x); return; }

  const st = { edit_text: "", reading_set: null, reading_answers: [], essay_text: "", essay_ms: 0, ...x.state };
  let part = "editing";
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
    try { await call("ka_exam_save", x.id, st); saved.textContent = `შენახულია ${new Date().toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`; }
    catch (err) { dirty = true; saved.textContent = err.messageKa || "ვერ შეინახა"; }
  };
  const touch = () => { dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(save, 2000); };

  async function finish(auto) {
    if (finishing) return;
    if (!auto && !finishBtn.dataset.confirm) {
      finishBtn.dataset.confirm = "1";
      const empty = [!st.edit_text.trim() && "რედაქტირება", !st.reading_set && "წაკითხულის გააზრება", !st.essay_text.trim() && "თხზულება"].filter(Boolean);
      toast((empty.length ? `შეუვსებელია: ${empty.join(", ")}. ` : "") + "დასასრულებლად კიდევ ერთხელ დააჭირე „დასრულებას“.", 5000);
      return;
    }
    finishing = true;
    clearInterval(clock);
    finishBtn.disabled = true;
    try {
      x = await call("ka_exam_finish", x.id, st);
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
    const set = x.texts.find((t) => t.id === st.reading_set);
    const answered = st.reading_answers.filter(Boolean).length;
    tabs.replaceChildren(...[
      ["editing", `I. რედაქტირება · ${x.format.editing.points}`, st.edit_text.trim() ? "✓" : ""],
      ["reading", `II. წაკითხულის გააზრება · ${x.format.reading.points}`, set ? `${answered}/${set.questions.length}` : ""],
      ["essay", `III. თხზულება · ${x.format.essay.points}`, st.essay_text.trim() ? `${countWords(st.essay_text)} სიტყვა` : ""],
    ].map(([id, label, badge]) => h("button.seg", { type: "button", "aria-pressed": String(id === part),
      onclick: () => { part = id; render(); } }, label, badge ? h("small.ka-exam-badge", badge) : null)));
  }

  function renderEditing() {
    const area = h("textarea.ka-edit-area", { lang: "ka", spellcheck: "false", rows: 16, "aria-label": "გასწორებული ტექსტი",
      oninput: (ev) => { st.edit_text = ev.target.value; touch(); renderTabs(); } });
    area.value = st.edit_text;
    view.replaceChildren(
      h("p.prose", x.format.editing.description_ka),
      h("section.panel.ka-edit-original", h("div.panel-title", `ტექსტი: „${x.editing.title_ka}“`), h("div.ka-edit-text", x.editing.text_ka)),
      h("div.panel-title", "გადაწერე გასწორებული ტექსტი მთლიანად"),
      area);
  }

  function renderReading() {
    const set = x.texts.find((t) => t.id === st.reading_set);
    if (!set) {
      view.replaceChildren(
        h("p.prose", x.format.reading.description_ka),
        h("div.ka-exam-choose", x.texts.map((t) => h("section.panel.ka-exam-text-card",
          h("b", t.title_ka), h("span.ka-essay-ctx", `${t.author_ka} — „${t.work_title_ka}“`),
          h("p.ka-exam-preview", t.passage_ka.slice(0, 260) + "…"),
          h("button.btn.btn-primary", { type: "button", onclick: () => {
            st.reading_set = t.id; st.reading_answers = t.questions.map(() => null); touch(); render();
          } }, "ამ ტექსტის არჩევა")))));
      return;
    }
    const qs = set.questions.map((q, qi) => h("section.panel.ka-read-q",
      h("p.ka-read-qtext", h("b", `${q.n}. `), q.q_ka),
      h("div.ka-read-choices.ka-choices", q.options.map((opt, oi) => h("button.exam-choice", { type: "button", role: "radio",
        "aria-checked": String(st.reading_answers[qi] === opt),
        onclick: () => { st.reading_answers[qi] = opt; touch(); renderReading(); renderTabs(); } },
      h("b", LETTERS[oi]), h("span", opt))))));
    view.replaceChildren(
      h("div.ka-exam-chosen", h("span", "არჩეული ტექსტი: ", h("b", set.title_ka)),
        h("button.btn.btn-ghost.btn-sm", { type: "button", onclick: (ev) => {
          if (!ev.currentTarget.dataset.confirm) { ev.currentTarget.dataset.confirm = "1"; toast("ტექსტის შეცვლისას პასუხები წაიშლება. კიდევ ერთხელ დააჭირე.", 4000); return; }
          st.reading_set = null; st.reading_answers = []; touch(); render();
        } }, "სხვა ტექსტი")),
      h("div.ka-read-layout",
        h("section.panel.ka-read-text", h("div.panel-title", "ტექსტი"),
          h("div.ka-read-passage", set.passage_ka.split("\n\n").map((p) => h("p", p.split("\n").flatMap((l, i) => (i ? [h("br"), l] : [l])))))),
        h("div.ka-read-side", qs)));
  }

  function renderEssay() {
    const set = x.texts.find((t) => t.id === st.reading_set);
    if (!set) {
      view.replaceChildren(h("div.notice", h("div", "თხზულება იწერება იმ ტექსტზე, რომელსაც II ნაწილში აირჩევ. ",
        h("button.btn.btn-sm", { type: "button", onclick: () => { part = "reading"; render(); } }, "ტექსტის არჩევა"))));
      return;
    }
    const count = h("span.chip");
    const area = h("textarea.ka-edit-area.ka-essay-area", { lang: "ka", spellcheck: "false", rows: 22, "aria-label": "თხზულება",
      oninput: (ev) => { st.essay_text = ev.target.value; count.textContent = `${countWords(st.essay_text)} სიტყვა`; touch(); } });
    area.value = st.essay_text;
    count.textContent = `${countWords(st.essay_text)} სიტყვა`;
    view.replaceChildren(
      h("section.panel", h("p.ka-essay-statement", `„${set.statement_ka}“`), h("p.prose", x.task_ka),
        h("ul.ka-exam-rules", x.format.essay.rules_ka.map((r) => h("li", r)))),
      h("div.ka-read-layout",
        h("details.panel.ka-read-text", h("summary", `ტექსტი: ${set.title_ka}`),
          h("div.ka-read-passage", set.passage_ka.split("\n\n").map((p) => h("p", p.split("\n").flatMap((l, i) => (i ? [h("br"), l] : [l])))))),
        h("div.ka-read-side", h("div.ka-essay-stats", count), area)));
  }

  function render() {
    renderTabs();
    ({ editing: renderEditing, reading: renderReading, essay: renderEssay })[part]();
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
  const ed = r.editing_detail;
  const rd = r.reading_detail;
  const total = r.total;
  append(root, [
    h("div.ka-edit-head", h("a.btn.btn-ghost.btn-sm", { href: "#/ka/exam" }, "← გამოცდები"),
      h("h1", "გამოცდის შედეგი"), h("p.ka-essay-ctx", `დაიწყო ${fmtDate(x.started_at)}${r.over_time ? " · დრო ამოიწურა" : ""}`)),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${r.editing} / 16`), h("span", "I. რედაქტირება")),
      h("div.summary-stat", h("b", `${r.reading} / 10`), h("span", "II. წაკითხულის გააზრება")),
      h("div.summary-stat", h("b", r.essay === null ? "? / 34" : `${r.essay} / 34`), h("span", r.essay_source === "ai" ? "III. თხზულება (AI)" : "III. თხზულება")),
      h("div.summary-stat.ka-exam-total", h("b", total === null ? `${r.auto} + ?` : `${total} / 60`), h("span", "სულ"))),
    r.essay === null && r.essay_id ? h("div.notice", { style: "margin-top:16px" }, h("div",
      h("strong", "თხზულების ქულა ჯერ არ არის. "), "შეაფასე ის ოფიციალური კრიტერიუმებით (ან მიიღე AI-შეფასება) — ჯამი აქ თავისით განახლდება. ",
      h("a.btn.btn-primary.btn-sm", { href: `#/ka/essay/${r.essay_id}` }, "თხზულების შეფასება"))) : null,
    r.essay_missing_ka ? h("div.notice", { style: "margin-top:16px" }, h("div", r.essay_missing_ka)) : null,
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "I. ტექსტის რედაქტირება"),
      ed ? [h("p.prose", `გასწორებული შეცდომა: ${ed.fixed} / ${ed.total}; ზედმეტი ცვლილება: ${ed.extra}.`
        + (ed.complete ? "" : " ტექსტი სრულად არ იყო გადაწერილი — ასეთი ნაშრომი გამოცდაზე არ ფასდება.")),
      h("table.ka-exam-table", h("tbody", ed.exam.groups.map((g) => h("tr", h("td", g.name_ka),
        h("td.num", `გამორჩა ${g.missed}, ახალი ${g.new}`), h("td.num", h("b", `${g.points} / ${g.max}`)))))),
      h("p.ka-essay-ctx", ed.exam.note_ka),
      h("a.btn.btn-sm", { href: `#/ka/editing/${x.editing.id}`, style: "margin-top:8px" }, "ტექსტი და დეტალური ანალიზი")]
        : h("p.prose", "ტექსტი არ გადაგიწერია — 0 ქულა.")),
    h("section.panel", h("div.panel-title", "II. წაკითხულის გააზრება"),
      rd ? [h("p.prose", `სწორი პასუხი: ${rd.score} / ${rd.total}.` + (rd.wrong.length ? ` შეცდომა კითხვებში: ${rd.wrong.join(", ")}.` : "")),
        h("a.btn.btn-sm", { href: `#/ka/reading/${r.reading_set_id}` }, "ახსნები და ტექსტში მითითებები")]
        : h("p.prose", "კითხვებზე არ გიპასუხია — 0 ქულა.")),
    h("section.panel", h("div.panel-title", "III. თხზულება"),
      r.essay_id ? [h("p.prose", r.essay === null ? "ჯერ შეუფასებელია." : `${r.essay} / 34 (${r.essay_source === "ai" ? "AI-ს სავარაუდო შეფასება" : "შენი თვითშეფასება"}).`),
        h("a.btn.btn-sm", { href: `#/ka/essay/${r.essay_id}` }, "თხზულება, მინიშნებები და შეფასება")]
        : h("p.prose", "თხზულება არ დაწერილა — 0 ქულა.")),
    h("p.ka-essay-ctx", "ქულები სავარაუდოა: ტექსტები და კითხვები აპისთვის არის დაწერილი, ხოლო თხზულებას შენ (ან AI) აფასებ."),
    h("div.result-actions", h("a.btn.btn-primary", { href: "#/ka/exam" }, "გამოცდები"), h("a.btn", { href: "#/ka/progress" }, "ჩემი პროგრესი")),
  ]);
}

// ---------------------------------------------------------------- progress
export async function kaProgressView(root) {
  const p = await call("ka_progress");
  const bar = (label, known, total, href) => h(href ? "a.ka-prog-row" : "div.ka-prog-row", href ? { href: "#" + href } : null,
    h("span.ka-prog-label", label), meter(total ? known / total : 0), h("span.ka-prog-num", `${known} / ${total}`));
  const exams = p.exams.slice().reverse();
  append(root, [
    h("div.page-head", h("h1", "პროგრესი — ქართული"), h("p.lead", "რა ისწავლე და სად გჭირდება მეტი ვარჯიში.")),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${pct(p.literature.known, p.literature.total)}%`), h("span", "ლიტერატურის კითხვები")),
      h("div.summary-stat", h("b", `${pct(p.language.known, p.language.total)}%`), h("span", "ენის სავარჯიშოები")),
      h("div.summary-stat", h("b", String(p.essays.submitted)), h("span", "ჩაბარებული თხზულება")),
      h("div.summary-stat", h("b", String(p.exams.length)), h("span", "გამოცდის სიმულაცია"))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", h("div.panel-title", "ენა — ნაწილების მიხედვით"),
        p.lang_sections.map((s) => bar(s.name_ka, s.known, s.total, `/ka/language-practice?section=${s.id}`)),
        h("div.panel-title", { style: "margin-top:16px" }, "ლიტერატურა — თემების მიხედვით"),
        p.topics.map((t) => bar(t.name_ka, t.known, t.total, `/ka/practice?scope=topic`)),
        p.mistakes ? h("p.ka-essay-ctx", { style: "margin-top:8px" }, `გასასწორებელი კითხვა: ${p.mistakes}`) : null),
      h("section.panel", h("div.panel-title", "ტექსტის რედაქტირება — საუკეთესო შედეგი"),
        p.editing.map((t) => bar(t.title_ka, t.best ?? 0, t.errors, `/ka/editing/${t.id}`)),
        h("div.panel-title", { style: "margin-top:16px" }, "წაკითხულის გააზრება — საუკეთესო შედეგი"),
        p.reading.map((s) => bar(s.title_ka, s.best ?? 0, s.questions, `/ka/reading/${s.id}`)),
        h("div.panel-title", { style: "margin-top:16px" }, "თხზულება"),
        h("p.prose", `ჩაბარებული: ${p.essays.submitted}; თვითშეფასებული: ${p.essays.assessed}`
          + (p.essays.avg_self !== null ? `; საშუალო თვითშეფასება: ${p.essays.avg_self} / 34` : "") + "."))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "გამოცდის სიმულაციები"),
      exams.length
        ? h("div.ka-exam-chart", exams.map((x) => {
          const total = x.total ?? x.auto;
          return h("a.ka-exam-col", { href: `#/ka/exam/${x.id}`, title: fmtDate(x.started_at) },
            h("span.ka-exam-col-val", x.total === null ? `${x.auto}+?` : String(x.total)),
            h("span.ka-exam-col-bar", { style: `height:${Math.max(4, (total / 60) * 160)}px` }),
            h("span.ka-exam-col-date", new Date(x.started_at).toLocaleDateString("ka-GE", { day: "numeric", month: "short" })));
        }))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია. ", h("a", { href: "#/ka/exam" }, "დაიწყე სიმულაცია"))),
  ]);
}
