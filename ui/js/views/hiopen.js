// History stages h6–h8: the open tasks 37 (event, #/hi/event) and 38 (written source, #/hi/source) with self- or
// AI-assessment, the exam simulation (#/hi/exam) and progress (#/hi/progress).
// Content: content/history/events.json, sources.json (sources are public-domain texts, cited on the page).

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";
import { richText } from "../math.js";

const MC = ["ა", "ბ", "გ", "დ"];
const KIND = {
  event: { base: "/hi/event", title: "ისტორიული მოვლენის ანალიზი", task: "37-ე დავალება", total: 5,
    lead: "მოცემულია მოვლენა და ოთხი კითხვა: კონკრეტული მიზეზი ან შედეგი (1 ქულა), ვისთვის იყო დადებითი და ვისთვის უარყოფითი — არგუმენტით (1 + 1), "
      + "ანალოგიური მოვლენა ორი არგუმენტით (2). სულ 5 ქულა." },
  source: { base: "/hi/source", title: "წერილობითი წყაროს ანალიზი", task: "38-ე დავალება", total: 14,
    lead: "მოცემულია ისტორიული წყარო და ათი კითხვა (6 × 1 ქულა, 4 × 2 ქულა = 14). პასუხების უმეტესობა ტექსტშია; ბოლო კითხვა შენს არგუმენტირებულ მოსაზრებას ითხოვს." },
};
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);
const fmtLeft = (ms) => { const s = Math.max(0, Math.round(ms / 1000)); return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");

// ---------------------------------------------------------------- shared pieces
export function sourcePanel(s) {
  return h("section.panel.hi-source",
    h("div.hi-source-head", h("b", s.title_ka), h("small", `${s.author_ka}, ${s.work_ka}`)),
    s.intro_ka ? h("p.ka-essay-ctx", s.intro_ka) : null,
    h("div.hi-source-text", s.paragraphs.map((p) => (p === "[…]" ? h("p.hi-gap", "[…]") : h("p", p)))),
    h("p.hi-source-cite", "წყარო: ", s.edition_ka, ". ", h("span.hi-url", s.url)),
    s.glossary?.length ? h("details.hi-glossary", { open: true }, h("summary", "ლექსიკონი"),
      h("dl.hi-dl", s.glossary.flatMap(([w, m]) => [h("dt", w), h("dd", m)]))) : null);
}

function answerFields(item, answers, onInput) {
  return item.questions.map((q, i) => {
    const ta = h("textarea.input.hi-answer", { rows: q.points === 2 || q.n === "37.4" ? 4 : 2, value: answers[i] || "",
      "aria-label": `პასუხი ${q.n}`, oninput: (e) => { answers[i] = e.target.value; onInput?.(); } });
    ta.value = answers[i] || "";
    return h("div.en-rq.hi-open-q", { dataset: { n: q.n } },
      h("div.en-rq-head", h("span.en-rq-n", q.n), h("span", q.q_ka), h("span.chip", `${q.points} ქ.`)), ta);
  });
}

// After submitting: model answers, the automatic estimate and the self-assessment (the score that counts).
// Geography (g7) and physics (f7) pass their own endpoints: { ai: (id) => …, assess: (id, points) => … }; an attempt
// with math: true (physics) has $…$ formulas in its questions and model solutions.
export function assessmentPanel(kind, attempt, { onSaved, compact, ai: aiCall, assess: assessCall } = {}) {
  let a = attempt;
  const T = (s) => (a.math ? richText(s) : s);
  const box = h("div.hi-assess");
  const render = () => {
    const pts = a.questions.map((q) => (q.self ?? (a.ai ? a.ai.items.find((x) => x.n === q.n)?.points : null) ?? q.estimate.points));
    const sum = h("b", "");
    const recount = () => { sum.textContent = `${pts.reduce((s, x) => s + x, 0)} / ${a.total}`; };
    recount();
    const aiBtn = h("button.btn", { type: "button", disabled: a.ai_available ? null : true, title: a.ai_available ? "" : "ჯერ პარამეტრებში შეიყვანე Anthropic API გასაღები",
      onclick: async () => {
        aiBtn.disabled = true;
        aiBtn.lastChild.textContent = "მიმდინარეობს…";
        try { a = await (aiCall ? aiCall(a.attempt_id) : call("hi_open_ai", kind, a.attempt_id)); render(); }
        catch (err) { toast(err.messageKa || "AI-შეფასება ვერ მოხერხდა.", 5000); aiBtn.disabled = false; aiBtn.lastChild.textContent = "AI-შეფასება"; }
      } }, icon("bulb"), h("span", "AI-შეფასება"));
    const saveBtn = h("button.btn.btn-primary", { type: "button", onclick: async () => {
      saveBtn.disabled = true;
      try {
        a = await (assessCall ? assessCall(a.attempt_id, pts) : call("hi_open_assess", kind, a.attempt_id, pts));
        toast(a.xp_now ? `შეფასება შენახულია · +${a.xp_now} XP` : "შეფასება შენახულია.", 3000);
        if (a.level?.leveled_up) celebrate(`ახალი დონე: ${a.level.level}!`, "ასე გააგრძელე", "level");
        onSaved?.(a);
        render();
      } catch (err) { toast(err.messageKa || "ვერ შეინახა.", 4000); saveBtn.disabled = false; }
    } }, icon("check"), a.assessed ? "შეფასების განახლება" : "შეფასების შენახვა");
    box.replaceChildren(...[
      h("div.hi-assess-head",
        h("div.summary-stat", h("b", `${a.auto} / ${a.total}`), h("span", "ავტომატური შეფასება")),
        a.ai ? h("div.summary-stat", h("b", `${a.ai.points} / ${a.total}`), h("span", "AI-შეფასება")) : null,
        h("div.summary-stat", sum, h("span", a.assessed ? "შენი შეფასება (ითვლება)" : "შენი შეფასება"))),
      a.math
        ? h("p.ka-essay-ctx", "ავტომატური შეფასება მხოლოდ საბოლოო პასუხს ეძებს. შეადარე შენი ამოხსნა სქემას ნაბიჯ-ნაბიჯ: ყოველი ნაბიჯი, რომელიც ",
          "შენს ამოხსნაში ჩანს (სხვა სწორი გზითაც), 1 ქულაა. ქულა თვითონ დაუწერე.")
        : h("p.ka-essay-ctx", "ავტომატური შეფასება მხოლოდ ეძებს ნიმუშის ძირითად სიტყვებს — ის შეიძლება შეცდეს. შეადარე შენი პასუხი ნიმუშს, ",
          a.rules_ka?.length && !compact ? "გამოცდის წესებს (ქვემოთ) " : "", "და ყოველ კითხვაზე ქულა თვითონ დაუწერე; სწორი, კონკრეტული სხვა პასუხიც ითვლება."),
      a.ai?.summary_ka ? h("div.notice", h("div", h("strong", "AI: "), a.ai.summary_ka)) : null,
      a.questions.map((q, i) => {
        const ai = a.ai?.items.find((x) => x.n === q.n);
        const seg = h("div.segmented.hi-points", { role: "group", "aria-label": `ქულა ${q.n}` },
          Array.from({ length: q.points + 1 }, (_, k) => h("button.seg", { type: "button", "aria-pressed": String(pts[i] === k), dataset: { value: String(k) },
            onclick: (e) => { pts[i] = k; for (const b of seg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); recount(); } }, String(k))));
        return h("div.hi-assess-q", { dataset: { n: q.n } },
          h("div.en-rq-head", h("span.en-rq-n", q.n), h("span", T(q.q_ka)), h("span.chip", `${q.points} ქ.`)),
          h("div.hi-assess-cols",
            h("div", h("small", "შენი პასუხი"), h("blockquote.hi-my", q.answer || "— (ცარიელი)")),
            h("div", h("small", a.math ? "ამოხსნა (შეფასების სქემა)" : "ნიმუში"), h("ul.ka-items.hi-model", q.model.items_ka.map((t) => h("li", T(t)))),
              q.model.hint_ka ? h("p.ka-essay-ctx", T(q.model.hint_ka)) : null)),
          h("div.hi-assess-row",
            h("span.chip", `ავტომატური: ${q.estimate.points}`),
            q.estimate.found_ka?.length ? h("span.hi-found", "ნაპოვნია: ", q.estimate.found_ka.join("; ")) : null,
            q.estimate.note_ka ? h("span.hi-note", q.estimate.note_ka) : null),
          ai ? h("p.hi-ai", h("b", `AI: ${ai.points} — `), ai.comment_ka) : null,
          h("div.hi-assess-row", h("span", "ჩემი ქულა:"), seg));
      }),
      a.rules_ka?.length && !compact ? h("details.panel.panel-quiet", h("summary", "გამოცდის შეფასების წესები"), h("ul.ka-items", a.rules_ka.map((r) => h("li", r)))) : null,
      h("div.result-actions", saveBtn, aiBtn)].flat().filter(Boolean));
  };
  render();
  return box;
}

// ---------------------------------------------------------------- lists and tasks
export async function hiOpenListView(root, { kind }) {
  const K = KIND[kind];
  const o = await call("hi_open_list", kind);
  append(root, [
    h("div.page-head", h("h1", K.title), h("p.lead", `${K.task}. ${K.lead}`)),
    h("div.notice", h("div", h("strong", "როგორ ფასდება: "),
      "დაწერე პასუხები და დააჭირე „შემოწმებას“. გამოჩნდება ნიმუში და ავტომატური შეფასება; შემდეგ შენ თვითონ დაუწერ ქულას (ან სთხოვ AI-ს, თუ პარამეტრებში გასაღები გაქვს).")),
    h("div.en-topics.hi-maps", { style: "margin-top:16px" }, o.items.map((x) => h("a.pick.en-topic", { href: `#${K.base}/${x.id}`, dataset: { item: x.id } },
      h("span.pick-title", x.title_ka),
      h("span.chip", `საკითხი ${x.section_n}`),
      h("span.pick-sub", (x.author_ka ? `${x.author_ka} · ` : "") + (x.best == null ? `${x.total} ქულა` : `საუკეთესო: ${x.best} / ${x.total} · ${x.attempts}-ჯერ`))))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function hiOpenView(root, { params, kind, onProfileChanged }) {
  const K = KIND[kind];
  const x = await call("hi_open_get", kind, params.id);
  const started = Date.now();
  const answers = new Array(x.questions.length).fill("");
  const result = h("div");
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const form = h("section.panel.en-reading-qs", answerFields(x, answers), h("div.setup-start", { style: "margin-top:16px" }, submitBtn));
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: `#${K.base}` }, `← ${K.title}`),
      h("h1", kind === "event" ? x.event_ka : x.title_ka),
      h("p.lead", `${K.task} · ${K.total} ქულა`, x.best != null ? ` · საუკეთესო შეფასება: ${x.best} / ${K.total}` : "")),
    kind === "event"
      ? h("div.hi-event-task", h("blockquote.ka-quote.hi-event", h("small", "მოვლენა"), h("p", x.event_ka)),
        h("details.panel.panel-quiet", h("summary", "შეფასების წესები (NAEC)"), h("ul.ka-items", x.rules_ka.map((r) => h("li", r)))), form)
      : h("div.hi-map-task.hi-source-task", sourcePanel(x), form),
    result,
    h("div.result-actions", { style: "margin-top:16px" },
      x.prev ? h("a.btn.btn-ghost", { href: `#${K.base}/${x.prev}` }, "← წინა") : null,
      x.next ? h("a.btn.btn-ghost", { href: `#${K.base}/${x.next}` }, "შემდეგი →") : null),
    h("p.ka-essay-ctx", x.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      const a = await call("hi_open_submit", kind, x.id, answers, Date.now() - started);
      for (const ta of form.querySelectorAll("textarea")) ta.readOnly = true;
      submitBtn.remove();
      play("correct");
      onProfileChanged?.();
      result.replaceChildren(h("section.panel.hi-assess-panel", { style: "margin-top:16px" }, h("h2", "შეფასება"),
        assessmentPanel(kind, a, { onSaved: () => onProfileChanged?.() })));
      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) { toast(err.messageKa || "ვერ შემოწმდა.", 4000); submitBtn.disabled = false; }
  }
}

// ---------------------------------------------------------------- exam
export async function hiExamListView(root, { router }) {
  const o = await call("hi_exam_overview");
  const start = async () => {
    try { const x = await call("hi_exam_start"); router.go(`/hi/exam/${x.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  append(root, [
    h("div.page-head", h("h1", "გამოცდის სიმულაცია"),
      h("p.lead", `მთელი ტესტი ერთ სესიაში: ${o.max_points} ქულა, ${Math.floor(o.minutes / 60)} საათი და ${o.minutes % 60} წუთი. ${o.pass_ka}`)),
    h("section.panel",
      h("table.ka-exam-table", h("thead", h("tr", h("th", "დავალება"), h("th", ""), h("th", "ქულა"))),
        h("tbody", o.parts.map((p) => h("tr", h("td", p.numbers), h("td", p.name_ka), h("td.num", h("b", String(p.points))))))),
      h("p.ka-essay-ctx", "1–35 და 36 ავტომატურად მოწმდება. 37-ე და 38-ე დავალებებს ჯერ ავტომატური შეფასება მიიღებს, საბოლოოდ კი შენი შეფასება (ან AI-ს) ჩაითვლება."),
      h("div.setup-start", { style: "margin-top:16px" },
        o.open
          ? h("a.btn.btn-primary.btn-lg", { href: `#/hi/exam/${o.open.id}` }, icon("play"), `გაგრძელება (დარჩა ${fmtLeft(o.open.remaining_ms)})`)
          : h("button.btn.btn-primary.btn-lg", { type: "button", disabled: o.available ? null : true, onclick: start }, icon("play"), "გამოცდის დაწყება"))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "ჩემი გამოცდები"),
      o.history.length
        ? h("table.ka-exam-table", h("tbody", o.history.map((x) => h("tr", { dataset: { exam: String(x.id) } },
          h("td", h("a", { href: `#/hi/exam/${x.id}` }, fmtDate(x.started_at))),
          h("td", x.finished ? `${x.total} / ${x.max_points} (${pct(x.total, x.max_points)}%)` : "მიმდინარე"),
          h("td", x.finished && !x.final ? h("span.chip.is-warn", "37/38 შესაფასებელია") : null)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
    h("p", h("a.btn.btn-ghost", { href: "#/hi/progress" }, icon("chart"), "პროგრესი")),
  ]);
}

export async function hiExamView(root, { params, onProfileChanged }) {
  let x = await call("hi_exam_get", params.id);
  if (x.finished) { renderResult(root, x, onProfileChanged); return; }
  const st = { closed: {}, map: [null, null, null, null, null, null], event: ["", "", "", ""], source: new Array(10).fill(""), flags: [], ...x.state };
  let part = "closed";
  let dirty = false;
  let saveTimer = null;
  let finishing = false;
  const deadline = Date.now() + x.remaining_ms;
  const timer = h("b.ka-exam-timer");
  const saved = h("span.ka-essay-ctx");
  const tabs = h("div.segmented.ka-exam-tabs", { role: "tablist" });
  const view = h("div.ka-exam-body");
  const finishBtn = h("button.btn.btn-primary", { type: "button", onclick: () => finish(false) }, icon("check"), "დასრულება");
  const save = async () => {
    clearTimeout(saveTimer);
    if (!dirty || finishing) return;
    dirty = false;
    try { await call("hi_exam_save", x.id, st); saved.textContent = `შენახულია ${new Date().toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`; }
    catch (err) { dirty = true; saved.textContent = err.messageKa || "ვერ შეინახა"; }
  };
  const touch = () => { dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(save, 1500); renderTabs(); };
  const filled = {
    closed: () => Object.keys(st.closed).length, map: () => st.map.filter((a) => a !== null).length,
    event: () => st.event.filter((t) => t.trim()).length, source: () => st.source.filter((t) => t.trim()).length,
  };
  const sizes = { closed: 35, map: 6, event: 4, source: 10 };

  async function finish(auto) {
    if (finishing) return;
    if (!auto && !finishBtn.dataset.confirm) {
      finishBtn.dataset.confirm = "1";
      const empty = x.parts.filter((p) => filled[p.key]() < sizes[p.key]).map((p) => p.numbers);
      toast((empty.length ? `ბოლომდე შეუვსებელი: ${empty.join(", ")}. ` : "") + "დასასრულებლად კიდევ ერთხელ დააჭირე „დასრულებას“.", 5000);
      return;
    }
    finishing = true;
    clearInterval(clock);
    finishBtn.disabled = true;
    try {
      x = await call("hi_exam_finish", x.id, st);
      onProfileChanged?.();
      root.replaceChildren();
      renderResult(root, x, onProfileChanged);
      document.getElementById("main")?.scrollTo?.(0, 0);
    } catch (err) { finishing = false; finishBtn.disabled = false; toast(err.messageKa || "ვერ დასრულდა.", 4000); }
  }
  const clock = setInterval(() => {
    if (!root.isConnected) { clearInterval(clock); save(); return; }
    const left = deadline - Date.now();
    timer.textContent = fmtLeft(left);
    timer.classList.toggle("is-low", left < 15 * 60000);
    if (left <= 0) { toast("დრო ამოიწურა — გამოცდა სრულდება.", 4000); finish(true); }
  }, 1000);
  const autosave = setInterval(() => { if (!root.isConnected) { clearInterval(autosave); return; } save(); }, 30000);

  function renderTabs() {
    tabs.replaceChildren(...x.parts.map((p) => h("button.seg", { type: "button", "aria-pressed": String(p.key === part), dataset: { part: p.key },
      onclick: () => { part = p.key; render(); } }, `${p.numbers} · ${p.points} ქ.`, h("small.ka-exam-badge", `${filled[p.key]()}/${sizes[p.key]}`))));
  }
  const optButtons = (options, current, onPick) => h("div.en-mc", options.map((label, k) => h("button.en-opt", { type: "button", "aria-pressed": String(current === k),
    dataset: { value: String(k) }, onclick: (e) => {
      const v = current === k ? null : k;
      current = v;
      for (const b of e.currentTarget.parentElement.children) b.setAttribute("aria-pressed", "false");
      e.currentTarget.setAttribute("aria-pressed", String(v === k));
      onPick(v);
    } }, h("b", MC[k]), h("span", label))));

  function render() {
    renderTabs();
    if (part === "closed") {
      view.replaceChildren(h("p.prose", "თითო კითხვაზე ოთხი პასუხიდან ერთია სწორი. ⚑ — მონიშნე, რომ ბოლოს დაუბრუნდე."),
        h("section.panel.en-reading-qs.hi-closed", x.closed.map((q, i) => {
          const flag = h("button.btn.btn-ghost.btn-sm.hi-flag", { type: "button", "aria-pressed": String(st.flags.includes(q.id)), title: "მონიშვნა",
            onclick: (e) => { st.flags = st.flags.includes(q.id) ? st.flags.filter((f) => f !== q.id) : [...st.flags, q.id]; e.currentTarget.setAttribute("aria-pressed", String(st.flags.includes(q.id))); touch(); } }, "⚑");
          return h("div.en-rq", { dataset: { q: q.id } }, h("div.en-rq-head", h("span.en-rq-n", String(i + 1)), h("span", q.q_ka), flag),
            optButtons(q.options, st.closed[q.id] ?? null, (v) => { if (v === null) delete st.closed[q.id]; else st.closed[q.id] = v; touch(); }));
        })));
    } else if (part === "map") {
      const m = x.map;
      const box = h("div.hi-map-box");
      const doc = new DOMParser().parseFromString(m.svg, "image/svg+xml");
      box.append(document.importNode(doc.documentElement, true));
      view.replaceChildren(h("div.hi-map-task", h("section.panel.hi-map-panel", box),
        h("section.panel.en-reading-qs", m.questions.map((q, i) => h("div.en-rq", h("div.en-rq-head", h("span.en-rq-n", `36.${q.n}`), h("span", q.q_ka)),
          optButtons(q.options, st.map[i], (v) => { st.map[i] = v; touch(); }))))));
    } else if (part === "event") {
      view.replaceChildren(h("blockquote.ka-quote.hi-event", h("small", "მოვლენა"), h("p", x.event.event_ka)),
        h("details.panel.panel-quiet", h("summary", "შეფასების წესები"), h("ul.ka-items", x.event.rules_ka.map((r) => h("li", r)))),
        h("section.panel.en-reading-qs", answerFields(x.event, st.event, touch)));
    } else {
      view.replaceChildren(h("div.hi-map-task.hi-source-task", sourcePanel(x.source), h("section.panel.en-reading-qs", answerFields(x.source, st.source, touch))));
    }
  }
  append(root, [h("div.ka-exam-bar", h("div", h("b", "ისტორია — გამოცდის სიმულაცია"), saved), h("div.ka-exam-right", timer, finishBtn)), tabs, view]);
  render();
}

function renderResult(root, x, onProfileChanged) {
  const r = x.result;
  const parts = r.parts;
  const total = h("b", `${r.total} / ${r.max_points}`);
  const refresh = async () => { const y = await call("hi_exam_get", x.id); total.textContent = `${y.result.total} / ${y.result.max_points}`; onProfileChanged?.(); };
  const closedWrong = parts.closed.items.map((it, i) => ({ ...it, i })).filter((it) => !it.correct);
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/hi/exam" }, "← გამოცდები"), h("h1", "გამოცდის შედეგი"),
      h("p.lead", fmtDate(r.started_at), r.over_time ? " · დრო ამოიწურა" : "")),
    h("section.panel.summary",
      h("div.summary-stats",
        h("div.summary-stat", total, h("span", r.final ? "ჯამი" : "ჯამი (37/38 — წინასწარი)")),
        h("div.summary-stat", h("b", `${parts.closed.score} / 35`), h("span", "1–35")),
        h("div.summary-stat", h("b", `${parts.map.score} / 6`), h("span", "36. რუკა")),
        h("div.summary-stat", h("b", r.event ? `${r.event.score} / 5` : "0 / 5"), h("span", "37. მოვლენა")),
        h("div.summary-stat", h("b", r.source ? `${r.source.score} / 14` : "0 / 14"), h("span", "38. წყარო"))),
      r.missing_ka?.length ? h("p.summary-advice", `პასუხის გარეშე დარჩა: ${r.missing_ka.join(", ")}.`) : null,
      h("p.summary-advice", "ზღვარი: მაქსიმალური ქულის 25%-ზე მეტი (15-ზე მეტი ქულა). ", r.total > 15 ? "ამ შედეგით ზღვარი გადალახულია." : "ამ შედეგით ზღვარი ჯერ არ არის გადალახული.")),
    h("section.panel", { style: "margin-top:16px" }, h("h2", `1–35: შეცდომები (${closedWrong.length})`),
      closedWrong.length ? h("ul.hi-wrong", closedWrong.map((it) => h("li", h("b", `${it.i + 1}. ${it.q_ka}`), h("br"),
        it.chosen == null ? "პასუხი არ იყო. " : "არასწორი. ", "სწორია: ", h("b", it.answer), ". ", it.explain_ka)))
        : h("p", "ყველა სწორია!")),
    parts.map.questions.length ? h("section.panel", { style: "margin-top:16px" }, h("h2", "36: რუკა"),
      h("ul.hi-wrong", parts.map.questions.filter((q) => !q.correct).map((q) => h("li", h("b", `36.${q.n}. `), q.explain_ka)))) : null,
    ...[["event", "37: მოვლენის ანალიზი", r.event_attempt], ["source", "38: წყაროს ანალიზი", r.source_attempt]].map(([kind, title, id]) => {
      const sec = h("section.panel", { style: "margin-top:16px", dataset: { part: kind } }, h("h2", title));
      if (!id) { sec.append(h("p", "პასუხი არ დაწერილა.")); return sec; }
      call("hi_open_attempt", kind, id).then((a) => sec.append(assessmentPanel(kind, a, { compact: true, onSaved: refresh })));
      return sec;
    }),
  ]);
}

// ---------------------------------------------------------------- progress
export async function hiProgressView(root) {
  const p = await call("hi_progress");
  const line = (s) => (s.total ? [meter(s.known / s.total), ` ${s.known} / ${s.total}`] : "—");
  append(root, [
    h("div.page-head", h("h1", "ისტორია — პროგრესი"), h("p.lead", "საკითხები, დავალებები და გამოცდები.")),
    h("section.panel", h("div.panel-title", "საკითხების მიხედვით (ნასწავლი კითხვები)"),
      h("table.ka-exam-table.hi-progress", h("thead", h("tr", h("th", "საკითხი"), h("th", "ქრონოლოგია და პირები"), h("th", "დახურული"))),
        h("tbody", p.topics.map((t) => h("tr", h("td", h("a", { href: `#/hi/cards/${t.id}` }, `${t.n}. ${t.name_ka}`)), h("td", line(t.chrono)), h("td", line(t.tests))))))),
    h("div.grid-3", { style: "margin-top:16px" },
      [["რუკები (36)", p.maps.maps, "#/hi/map", 6], ["მოვლენები (37)", p.events.items, "#/hi/event", 5], ["წყაროები (38)", p.sources.items, "#/hi/source", 14]].map(([title, items, href, max]) =>
        h("section.panel", h("div.panel-title", h("a", { href }, title)),
          h("ul.ka-items", items.map((m) => h("li", m.title_ka, " — ", m.best == null ? h("span.hint", "ჯერ არა") : h("b", `${m.best} / ${max}`))))))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "გამოცდები"),
      p.exams.length ? h("div.hi-exam-chart", p.exams.slice().reverse().map((e) => h("a.hi-exam-col", { href: `#/hi/exam/${e.id}`, title: `${e.total} / ${e.max_points}` },
        h("span.hi-exam-fill", { style: `height:${pct(e.total, e.max_points)}%` }), h("small", String(e.total)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
  ]);
}
