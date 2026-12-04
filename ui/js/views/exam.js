// National-exam simulation: #/exam (choose), #/exam/:id (strict exam), #/exam/report/:rid (analysis).

import { call } from "../bridge.js";
import { append, debounce, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";
import { solutionPanel } from "../components/solution.js";

const pct = (v) => (v === null || v === undefined ? "—" : `${Math.round(v * 100)}%`);
const MONTHS = ["იან", "თებ", "მარ", "აპრ", "მაი", "ივნ", "ივლ", "აგვ", "სექ", "ოქტ", "ნოე", "დეკ"];
const dateKa = (iso) => { const d = new Date(iso); return `${d.getDate()} ${MONTHS[d.getMonth()]}`; };
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const minutesKa = (s) => (s < 60 ? `${Math.round(s)} წმ` : `${Math.round(s / 60)} წთ`);

// ================================================================ overview
export async function examView(root, { router }) {
  const o = await call("exam_overview");
  let category = o.categories[0]?.id;

  const start = async (bp, btn) => {
    if (btn.dataset.armed !== "1") {
      btn.dataset.armed = "1";
      btn.lastChild.textContent = `დავიწყოთ? ${bp.minutes} წუთი`;
      setTimeout(() => { btn.dataset.armed = ""; btn.lastChild.textContent = "დაწყება"; }, 4000);
      return;
    }
    btn.disabled = true;
    try {
      const st = await call("start_exam", bp.id, bp.scope === "category" ? category : null);
      router.go(`/exam/${st.exam_id}`);
    } catch (err) { toast(err.messageKa || "ვერ დაიწყო."); btn.disabled = false; }
  };

  const cards = h("div.exam-cards", o.blueprints.map((bp) => {
    const btn = h("button.btn.btn-primary", { type: "button" }, icon("play"), h("span", "დაწყება"));
    btn.addEventListener("click", () => start(bp, btn));
    const catSel = bp.scope === "category" ? h("select.select", { "aria-label": "განყოფილება",
      onchange: (e) => { category = e.target.value; } }, o.categories.map((c) => h("option", { value: c.id }, c.name_ka))) : null;
    return h("article.panel.exam-card",
      h("div.exam-card-top", h("h2", bp.name_ka), h("span.chip.is-amber", `${bp.minutes} წთ`)),
      h("p", bp.description_ka),
      h("ul.exam-sections", bp.sections.map((s) => h("li", h("span", s.name_ka), h("b", `${s.count} × ${s.points} ქ.`)))),
      h("div.exam-card-foot", h("span.muted", `${bp.questions} კითხვა · მაქს. ${bp.max_score} ქულა`), catSel, btn));
  }));

  const rules = h("section.panel.exam-rules",
    h("div.panel-title", "წესები"),
    h("ul", [
      "მინიშნებები და ამოხსნები გამოცდის დროს არ ჩანს — შედეგი და სრული ანალიზი ბოლოს.",
      "კითხვებს შორის თავისუფლად გადადიხარ და პასუხს ცვლი; საეჭვო კითხვა მონიშნე და მოგვიანებით დაბრუნდი.",
      "ტაიმერის დასრულებისას გამოცდა ავტომატურად სრულდება.",
      "პასუხები ითვლება ვარჯიშად (ათვისება, XP), შეცდომები კი „ჩემი შეცდომების“ რვეულში ხვდება.",
    ].map((t) => h("li", t))),
    h("p.table-note", o.note_ka));

  const active = o.active ? h("a.mission-strip", { href: `#/exam/${o.active.exam_id}` }, icon("clock"),
    h("span.mission-text", `მიმდინარე გამოცდა: ${o.active.name_ka} — გაგრძელება`), h("span.mission-bonus", mmss(o.active.time_left_s))) : null;

  const history = h("section.panel",
    h("div.panel-title", "ჩემი გამოცდები"),
    o.history.length ? h("div.table-wrap", h("table.data-table",
      h("thead", h("tr", ["თარიღი", "ფორმატი", "ქულა", "%", "შეფასება", "დრო", ""].map((x) => h("th", x)))),
      h("tbody", o.history.map((r) => h("tr",
        h("td", dateKa(r.finished_at)), h("td", r.name_ka + (r.category_name_ka ? ` — ${r.category_name_ka}` : "")),
        h("td.num", `${r.score}/${r.max_score}`), h("td.num", h("span.cell-meter", meter(r.percent), pct(r.percent))),
        h("td", r.band_ka), h("td.num", r.duration_s ? minutesKa(r.duration_s) : "—"),
        h("td", h("a.btn.btn-sm", { href: `#/exam/report/${r.id}` }, "ანალიზი")))))))
      : h("p.empty", "აქ გამოჩნდება შენი გამოცდების შედეგები და დინამიკა."));

  append(root, [
    h("div.page-head", h("div", h("h1", "ეროვნული გამოცდის სიმულაცია"),
      h("p", "ნამდვილი გამოცდის პირობები: დრო, სექციები, ქულები და არანაირი მინიშნება. ბოლოს — დეტალური ანალიზი."))),
    active, cards, h("div.grid-2", { style: "margin-top:16px" }, rules, history),
  ]);
}

// ================================================================ the exam
export async function examRunView(root, { params, router, onProfileChanged }) {
  const id = Number(params.id);
  let st = await call("exam_state", id);
  if (st.finished) { router.go(`/exam/report/${st.result_id}`); return; }
  document.body.classList.add("exam-mode");
  let current = st.current;
  let left = st.time_left_s;
  let mounted = false;

  const timer = h("div.exam-timer", icon("clock"), h("b", mmss(left)));
  const nav = h("nav.exam-nav", { "aria-label": "კითხვები" });
  const pane = h("section.exam-pane");
  const finishBtn = h("button.btn.btn-primary", { type: "button" }, icon("check"), h("span", "დასრულება"));
  const counter = h("span.exam-count");

  const finish = async (auto = false) => {
    if (!auto) {
      const unanswered = st.questions.filter((q) => !q.answer).length;
      if (finishBtn.dataset.armed !== "1") {
        finishBtn.dataset.armed = "1";
        finishBtn.lastChild.textContent = unanswered ? `${unanswered} უპასუხოა — მაინც დავასრულოთ?` : "დავასრულოთ?";
        setTimeout(() => { finishBtn.dataset.armed = ""; finishBtn.lastChild.textContent = "დასრულება"; }, 5000);
        return;
      }
    }
    clearInterval(tick);
    const r = await call("submit_exam", id);
    document.body.classList.remove("exam-mode");
    onProfileChanged?.();
    router.go(`/exam/report/${r.result_id}`);
  };
  finishBtn.addEventListener("click", () => finish(false));

  const tick = setInterval(() => {
    if (root.isConnected) mounted = true;
    if (mounted && !root.isConnected) { clearInterval(tick); document.body.classList.remove("exam-mode"); return; }
    left = Math.max(0, left - 1);
    timer.querySelector("b").textContent = mmss(left);
    timer.classList.toggle("is-low", left <= 300);
    if (left === 0) { clearInterval(tick); toast("დრო ამოიწურა — გამოცდა დასრულდა.", 4000); finish(true); }
  }, 1000);

  const renderNav = () => {
    const bySection = st.sections.map((s) => h("div.exam-nav-sec",
      h("div.exam-nav-title", s.name_ka.split(" — ")[0], h("small", ` · ${s.points} ქ.`)),
      h("div.exam-nav-grid", st.questions.filter((q) => q.section === s.id).map((q) => h("button.qbtn", {
        type: "button", "aria-label": `კითხვა ${q.number}`,
        class: [q.answer ? "is-answered" : "", q.flagged ? "is-flagged" : "", q.qid === current ? "is-current" : ""].join(" "),
        onclick: () => go(q.qid) }, String(q.number))))));
    const answered = st.questions.filter((q) => q.answer).length;
    counter.textContent = `პასუხი: ${answered}/${st.questions.length}`;
    nav.replaceChildren(...bySection, h("div.exam-legend",
      h("span", h("i.is-answered"), "პასუხი გაცემულია"), h("span", h("i.is-flagged"), "მონიშნული")));
  };

  const go = async (qid) => {
    if (qid < 0 || qid >= st.questions.length) return;
    current = qid;
    renderNav(); renderPane();
    try { await call("exam_visit", id, qid); } catch (err) { if (err.code === "exam") finish(true); }
  };

  const renderPane = () => {
    const q = st.questions[current];
    const status = h("div.answer-feedback", { role: "status" });
    const save = async (value) => {
      const r = await call("exam_answer", id, q.qid, value);
      if (!r.saved) { status.replaceChildren(h("span.is-warn", r.message_ka), h("span.muted", ` ${r.format_ka}`)); return false; }
      q.answer = r.answer;
      status.replaceChildren(r.answer ? h("span.saved", icon("check"), "შენახულია") : h("span.muted", "პასუხი წაშლილია"));
      renderNav();
      return true;
    };
    let answerZone;
    if (q.format === "choice") {
      answerZone = h("div.exam-choices", { role: "radiogroup" }, q.choices.map((c) => {
        const btn = h("button.exam-choice", { type: "button", role: "radio", "aria-checked": String(q.answer === c.id) },
          h("b", c.label), mathEl(c.latex));
        btn.addEventListener("click", async () => {
          const value = q.answer === c.id ? "" : c.id;            // click again to clear
          if (await save(value)) renderPane();
        });
        return btn;
      }));
    } else {
      const input = h("input.input.is-math.answer-input", { type: "text", autocomplete: "off", spellcheck: "false",
        "aria-label": "პასუხი", placeholder: "შენი პასუხი" });
      input.value = q.answer || "";
      const preview = h("div.answer-preview");
      const persist = debounce(async () => {
        await save(input.value);
        const { latex } = await call("preview_answer", input.value, q.answer_kind);
        preview.replaceChildren(latex ? h("span", "ასე წავიკითხე: ", mathEl(latex)) : "");
      }, 500);
      input.addEventListener("input", () => { status.replaceChildren(h("span.muted", "…")); persist(); });
      input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); persist(); go(current + 1); } });
      answerZone = h("div", h("div.answer-row", input), h("div.answer-hint", q.answer_format_ka), preview);
      setTimeout(() => input.focus(), 0);
    }
    const flagBtn = h("button.btn.btn-ghost.btn-sm", { type: "button", "aria-pressed": String(q.flagged) },
      icon("alert"), q.flagged ? "მონიშვნის მოხსნა" : "მონიშვნა (დავბრუნდები)");
    flagBtn.addEventListener("click", async () => {
      const r = await call("exam_flag", id, q.qid, !q.flagged);
      q.flagged = r.flagged; renderNav(); renderPane();
    });
    pane.replaceChildren(h("article.problem-card.exam-q",
      h("div.exam-q-head", h("span.chip", q.section_name_ka), h("span.chip.is-amber", `${q.points} ქულა`),
        h("span.exam-q-num", `კითხვა ${q.number} / ${st.questions.length}`)),
      h("p.problem-text", q.prompt_ka),
      q.prompt_latex ? mathEl(q.prompt_latex, { display: true, tag: "div", cls: "problem-math" }) : null,
      h("div.answer-zone", answerZone, status),
      h("div.exam-q-foot",
        h("button.btn", { type: "button", disabled: current === 0, onclick: () => go(current - 1) }, "← წინა"),
        flagBtn,
        h("button.btn", { type: "button", disabled: current === st.questions.length - 1, onclick: () => go(current + 1) }, "შემდეგი →"))));
  };

  renderNav(); renderPane();
  append(root, [
    h("div.exam-bar", h("div", h("b", st.name_ka), st.category_name_ka ? ` — ${st.category_name_ka}` : null,
      h("span.muted", ` · მაქს. ${st.max_score} ქულა`)), counter, timer, finishBtn),
    h("div.exam-layout", nav, pane),
  ]);
}

// ================================================================ report
export async function examReportView(root, { params }) {
  document.body.classList.remove("exam-mode");
  const r = await call("exam_report", params.rid);
  for (const a of r.new_achievements || []) toast(`მიღწევა: ${a.name_ka}`, 4000);
  const delta = r.previous_percent === null ? null : r.percent - r.previous_percent;

  const hero = h("section.panel.exam-hero",
    h("div.exam-score", h("b", `${r.score}`), h("span", `/ ${r.max_score}`)),
    h("div",
      h("h1", `${r.name_ka}${r.category_name_ka ? ` — ${r.category_name_ka}` : ""}: ${pct(r.percent)}`),
      h("p.exam-band", r.band_ka, delta !== null ? h("span", { class: delta >= 0 ? "up" : "down" },
        ` ${delta >= 0 ? "▲" : "▼"} ${Math.abs(Math.round(delta * 100))} პუნქტი წინასთან შედარებით`) : null),
      h("p.muted", `სწორი: ${r.correct}/${r.count} · პასუხი გაცემულია: ${r.answered}/${r.count} · დრო: ${minutesKa(r.duration_s)} / ${r.minutes} წთ` +
        (r.reason === "time" ? " (დრო ამოიწურა)" : "") + ` · +${r.xp} XP`),
      r.advice_ka.length ? h("ul.exam-advice", r.advice_ka.map((a) => h("li", a))) : null));

  const sections = h("section.panel", h("div.panel-title", "ნაწილების მიხედვით"),
    h("div.row-list", r.sections.map((s) => h("div.row",
      h("div.row-main", h("div.row-title", s.name_ka), h("div.row-sub", `${s.correct}/${s.count} სწორი · ${minutesKa(s.time_s)}`)),
      h("div.row-end", meter(s.max_score ? s.score / s.max_score : 0), h("b.meter-value", `${s.score}/${s.max_score}`))))));

  const cats = h("section.panel", h("div.panel-title", "განყოფილებების მიხედვით"),
    h("div.row-list", r.categories.map((c) => h("div.row",
      h("div.row-main", h("div.row-title", c.name_ka), h("div.row-sub", `${c.correct}/${c.count} სწორი`)),
      h("div.row-end", meter(c.max_score ? c.score / c.max_score : 0), h("b.meter-value", `${c.score}/${c.max_score}`))))));

  const time = h("section.panel", h("div.panel-title", "დროის ანალიზი"),
    h("p", `საშუალოდ ${minutesKa(r.avg_time_s)} კითხვაზე. ყველაზე მეტი დრო წაიღო:`),
    h("div.row-list", r.slowest.map((s) => h("a.row", { href: `#q-${s.number}`, onclick: (e) => { e.preventDefault(); document.getElementById(`q-${s.number}`)?.scrollIntoView({ behavior: "smooth" }); } },
      h("div.row-main", h("div.row-title", `კითხვა ${s.number}`), h("div.row-sub", s.topic_name_ka)),
      h("div.row-end", h("span", { class: s.correct ? "ok-text" : "bad-text" }, s.correct ? "სწორი" : "არასწორი"), h("b.meter-value", minutesKa(s.time_s)))))),
    r.unanswered.length ? h("p.table-note", `უპასუხო: ${r.unanswered.join(", ")}`) : null);

  const weak = h("section.panel", h("div.panel-title", "რა გავიმეორო"),
    r.weak_topics.length ? h("div.row-list", r.weak_topics.map((t) => h("div.row",
      h("div.row-main", h("div.row-title", t.name_ka), h("div.row-sub", `${t.correct}/${t.count} სწორი`)),
      h("div.row-end", h("a.btn.btn-sm", { href: `#/practice?topic=${t.topic_id}` }, "ივარჯიშე")))))
      : h("p.empty", "სუსტი თემა ამ გამოცდაში არ გამოჩნდა — ყოჩაღ!"),
    h("div.result-actions", h("a.btn", { href: "#/mistakes" }, "ჩემი შეცდომები"), h("a.btn.btn-primary", { href: "#/exam" }, "ახალი გამოცდა")));

  let filter = "wrong";
  const list = h("div.exam-qlist");
  const renderList = () => {
    const qs = r.questions.filter((q) => filter === "all" || (filter === "wrong" ? !q.correct : !q.answered));
    list.replaceChildren(...(qs.length ? qs.map(questionEl) : [h("p.empty", "ასეთი კითხვა არ არის.")]));
    filters.querySelectorAll(".seg").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.f === filter)));
  };
  const filters = h("div.segmented", [["wrong", `შეცდომები (${r.count - r.correct})`], ["unanswered", `უპასუხო (${r.unanswered.length})`], ["all", "ყველა"]]
    .map(([f, label]) => h("button.seg", { type: "button", dataset: { f }, onclick: () => { filter = f; renderList(); } }, label)));
  renderList();

  append(root, [
    hero,
    h("div.grid-2", { style: "margin-top:16px" }, sections, cats),
    h("div.grid-2", { style: "margin-top:16px" }, time, weak),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-head", h("div.panel-title", "კითხვები და სრული ამოხსნები"), filters), list),
    h("p.table-note", r.note_ka),
  ]);
}

function questionEl(q) {
  const tone = q.correct ? "is-right" : q.answered ? "is-wrong" : "is-info";
  const body = h("div.exam-qbody");
  let open = false;
  const toggle = h("button.btn.btn-ghost.btn-sm", { type: "button" }, icon("eye"), h("span", "ამოხსნა"));
  toggle.addEventListener("click", () => {
    open = !open;
    toggle.lastChild.textContent = open ? "დამალვა" : "ამოხსნა";
    body.replaceChildren(...(open ? [solutionPanel(q, { progressive: false })] : []));
  });
  return h("article.exam-qitem", { id: `q-${q.number}`, class: tone },
    h("div.mistake-head",
      h("b", `${q.number}.`), h("span.chip", q.topic_name_ka), h("span.chip", `სირთულე ${q.difficulty}`),
      h("span", { class: q.correct ? "ok-text" : "bad-text" }, q.correct ? `+${q.gained} ქულა` : q.answered ? "0 ქულა" : "უპასუხო"),
      q.flagged ? h("span.chip", "მონიშნული") : null,
      h("span.mistake-date", minutesKa(q.time_s))),
    h("p.mistake-prompt", q.prompt_ka),
    q.prompt_latex ? mathEl(q.prompt_latex, { display: true, tag: "div", cls: "mistake-math" }) : null,
    q.choices?.length ? h("div.exam-choices.is-static", q.choices.map((c) => h("div.exam-choice", h("b", c.label), mathEl(c.latex)))) : null,
    h("div.mistake-answers",
      h("span", "შენი პასუხი: ", q.user_answer ? (q.format === "choice" ? mathEl(q.user_answer.replace(/^(.)\) /, "\\text{$1)}\\ ")) : h("code", q.user_answer)) : h("span.muted", "—")),
      h("span", "სწორი: ", mathEl(q.answer_latex))),
    q.diagnosis ? h("div.diagnosis", h("div.diagnosis-head", icon("alert"), h("b", "რატომ არის ეს არასწორი: "), q.diagnosis.title_ka),
      h("p", q.diagnosis.explanation_ka)) : null,
    h("div.mistake-actions", toggle),
    body);
}
