// Physics stages f7–f8: problems 38–41 with the way to the answer (#/ph/problems), scored step by step by the student or
// the AI examiner; the exam simulation (#/ph/exam: 1–35, 36–37, 38–41 — 63 points, 3 hours) and progress (#/ph/progress).
// Content: content/physics/problems.json (written for the app); the format follows NAEC's physics guide.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { richText } from "../math.js";
import { play } from "../sound.js";
import { svgNode } from "../svg.js";
import { assessmentPanel } from "./hiopen.js";

const LETTERS = ["A", "B", "C", "D", "E"];
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);
const fmtLeft = (ms) => { const s = Math.max(0, Math.round(ms / 1000)); return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");
const PH_API = { ai: (id) => call("ph_problem_ai", id), assess: (id, pts) => call("ph_problem_assess", id, pts) };

// ---------------------------------------------------------------- shared pieces
function problemMaterial(t) {
  return h("section.panel.ph-problem-text",
    h("p.prose", richText(t.text_ka)),
    t.figure ? h("div.geo-figure.ph-figure", { role: "img", "aria-label": "ნახაზი" }, svgNode(t.figure)) : null);
}

function solutionFields(t, answers, onInput) {
  return t.questions.map((q, i) => {
    const ta = h("textarea.input.hi-answer.ph-solution", { rows: q.points >= 2 ? 6 : 4, "aria-label": `ამოხსნა ${q.n}`,
      placeholder: "ფორმულა → ჩასმა → პასუხი ერთეულით, მაგ. v = at = 4·2 = 8 მ/წმ",
      oninput: (e) => { answers[i] = e.target.value; onInput?.(); } });
    ta.value = answers[i] || "";
    return h("div.en-rq.hi-open-q", { dataset: { n: q.n } },
      h("div.en-rq-head", h("span.en-rq-n", q.n), h("span", richText(q.q_ka)), h("span.chip", `${q.points} ქ.`)), ta);
  });
}

function matchingGrid(t, marks, onChange, disabled = false) {
  return h("div.ph-match-wrap", h("table.ph-match-grid", h("thead", h("tr", h("th", ""), t.left.map((_, i) => h("th", String(i + 1))))),
    h("tbody", t.letters.map((L) => h("tr", h("th", L), t.left.map((_, c) => h("td", h("button.ph-cell", {
      type: "button", "aria-pressed": String(marks[c].includes(L)), "aria-label": `${c + 1} — ${L}`, disabled: disabled ? true : null,
      dataset: { col: String(c), letter: L },
      onclick: (e) => {
        const on = !marks[c].includes(L);
        marks[c] = on ? [...marks[c], L].sort((a, b) => t.letters.indexOf(a) - t.letters.indexOf(b)) : marks[c].filter((x) => x !== L);
        e.currentTarget.setAttribute("aria-pressed", String(on));
        e.currentTarget.textContent = on ? "✕" : "";
        onChange?.();
      } }, marks[c].includes(L) ? "✕" : ""))))))));
}

// ---------------------------------------------------------------- problems 38–41 (f7)
export async function phProblemListView(root) {
  const o = await call("ph_problem_list");
  append(root, [
    h("div.page-head", h("h1", "ამოცანები 38–41"),
      h("p.lead", `გამოცდის ფორმატით: 38 — 3 ქულა, 39–41 — 5 ქულა თითო (სულ 18 ქულა). ${o.items.length} ამოცანა; ნაცადი: ${o.tried}, სრული ქულით: ${o.done}.`)),
    h("div.notice", h("div", h("strong", "როგორ ფასდება: "),
      "ყოველ კითხვაზე დაწერე ამოხსნა — კანონი ან ფორმულა, ჩასმა და პასუხი ერთეულით. „შემოწმების“ შემდეგ გამოჩნდება შეფასების სქემა, ",
      "სადაც ყოველი ნაბიჯი 1 ქულაა; ქულას თვითონ დაუწერ (ან სთხოვ AI-ს, თუ პარამეტრებში გასაღები გაქვს).")),
    o.groups.map((g) => h("section.geo-section", { style: "margin-top:16px", dataset: { points: String(g.points) } },
      h("h2", g.name_ka),
      h("div.en-topics.hi-maps", o.items.filter((x) => x.points === g.points).map((x) => h("a.pick.en-topic", { href: `#/ph/problems/${x.id}`, dataset: { item: x.id } },
        h("span.pick-title", x.title_ka), h("span.chip", x.topic_name_ka),
        h("span.pick-sub", x.best == null ? (x.attempts ? `${x.attempts}-ჯერ, შეუფასებელი` : `${x.total} ქულა`) : `საუკეთესო: ${x.best} / ${x.total} · ${x.attempts}-ჯერ`)))))),
    h("details.panel.panel-quiet", { style: "margin-top:16px" }, h("summary", "შეფასების წესები"), h("ul.ka-items", o.rules_ka.map((r) => h("li", r)))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function phProblemView(root, { params, onProfileChanged }) {
  const t = await call("ph_problem_get", params.id);
  const started = Date.now();
  const answers = new Array(t.questions.length).fill("");
  const result = h("div");
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const form = h("section.panel.en-reading-qs", solutionFields(t, answers), h("div.setup-start", { style: "margin-top:16px" }, submitBtn));
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/ph/problems" }, "← ამოცანები 38–41"),
      h("h1", t.title_ka),
      h("p.lead", `${t.position === "38" ? "38-ე ამოცანა" : "39–41 ამოცანა"} · ${t.topic_name_ka} · ${t.points} ქულა`,
        t.best != null ? ` · საუკეთესო შეფასება: ${t.best} / ${t.points}` : "")),
    h("div.ph-problem", problemMaterial(t), form),
    result,
    h("div.result-actions", { style: "margin-top:16px" },
      t.prev ? h("a.btn.btn-ghost", { href: `#/ph/problems/${t.prev}` }, "← წინა") : null,
      t.next ? h("a.btn.btn-ghost", { href: `#/ph/problems/${t.next}` }, "შემდეგი →") : null),
    h("p.ka-essay-ctx", t.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      const a = await call("ph_problem_submit", t.id, answers, Date.now() - started);
      for (const ta of form.querySelectorAll("textarea")) ta.readOnly = true;
      submitBtn.remove();
      play("correct");
      onProfileChanged?.();
      result.replaceChildren(h("section.panel.hi-assess-panel", { style: "margin-top:16px" }, h("h2", "შეფასება"),
        assessmentPanel("ph", a, { ...PH_API, onSaved: () => onProfileChanged?.() })));
      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) { toast(err.messageKa || "ვერ შემოწმდა.", 4000); submitBtn.disabled = false; }
  }
}

// ---------------------------------------------------------------- exam (f8)
export async function phExamListView(root, { router }) {
  const o = await call("ph_exam_overview");
  const start = async () => {
    try { const x = await call("ph_exam_start"); router.go(`/ph/exam/${x.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  append(root, [
    h("div.page-head", h("h1", "გამოცდის სიმულაცია"),
      h("p.lead", `მთელი ტესტი ერთ სესიაში: ${o.max_points} ქულა, ${o.minutes / 60} საათი. ${o.pass_ka}`)),
    h("section.panel",
      h("table.ka-exam-table", h("thead", h("tr", h("th", "დავალება"), h("th", ""), h("th", "ქულა"))),
        h("tbody",
          h("tr", h("td", "1–35"), h("td", "დახურული: ორ-ორი კითხვა ყოველი საკითხიდან, 9 — ნახაზით, 6 საანგარიშო"), h("td.num", h("b", "35"))),
          h("tr", h("td", "36–37"), h("td", "შესაბამისობა: როგორ შეიცვლება სიდიდეები"), h("td.num", h("b", "10"))),
          h("tr", h("td", "38"), h("td", "ამოცანა ამოხსნის გზით"), h("td.num", h("b", "3"))),
          h("tr", h("td", "39–41"), h("td", "ამოცანები ამოხსნის გზით"), h("td.num", h("b", "15"))))),
      h("p.ka-essay-ctx", "1–37 ავტომატურად მოწმდება. 38–41 ჯერ ავტომატურ შეფასებას მიიღებს (მხოლოდ საბოლოო პასუხი), საბოლოოდ კი შენი შეფასება სქემით (ან AI-ს) ჩაითვლება."),
      h("div.setup-start", { style: "margin-top:16px" },
        o.open
          ? h("a.btn.btn-primary.btn-lg", { href: `#/ph/exam/${o.open.id}` }, icon("play"), `გაგრძელება (დარჩა ${fmtLeft(o.open.remaining_ms)})`)
          : h("button.btn.btn-primary.btn-lg", { type: "button", disabled: o.available ? null : true, onclick: start }, icon("play"), "გამოცდის დაწყება"))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "ჩემი გამოცდები"),
      o.history.length
        ? h("table.ka-exam-table", h("tbody", o.history.map((x) => h("tr", { dataset: { exam: String(x.id) } },
          h("td", h("a", { href: `#/ph/exam/${x.id}` }, fmtDate(x.started_at))),
          h("td", x.finished ? `${x.total} / ${x.max_points} (${pct(x.total, x.max_points)}%)` : "მიმდინარე"),
          h("td", x.finished ? h(x.passed ? "span.chip.is-good" : "span.chip.is-warn", x.passed ? "ზღვარი გადალახულია" : "ზღვარს ქვემოთ") : null,
            x.finished && !x.final ? h("span.chip.is-warn", { style: "margin-left:6px" }, "ამოცანები შესაფასებელია") : null)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
    h("p", h("a.btn.btn-ghost", { href: "#/ph/progress" }, icon("chart"), "პროგრესი")),
  ]);
}

export async function phExamView(root, { params, onProfileChanged }) {
  let x = await call("ph_exam_get", params.id);
  if (x.finished) { renderResult(root, x, onProfileChanged); return; }
  const st = { closed: {}, matching: {}, problems: {}, flags: [], ...x.state };
  for (const m of x.matching) if (!Array.isArray(st.matching[m.n])) st.matching[m.n] = m.left.map(() => []);
  for (const p of x.problems) if (!Array.isArray(st.problems[p.n])) st.problems[p.n] = new Array(p.questions.length).fill("");
  let part = "closed";
  let dirty = false;
  let saveTimer = null;
  let finishing = false;
  const deadline = Date.now() + x.remaining_ms;
  const timer = h("b.ka-exam-timer");
  const saved = h("span.ka-essay-ctx");
  const tabs = h("div.segmented.ka-exam-tabs.geo-exam-tabs", { role: "tablist" });
  const view = h("div.ka-exam-body");
  const finishBtn = h("button.btn.btn-primary", { type: "button", onclick: () => finish(false) }, icon("check"), "დასრულება");
  const save = async () => {
    clearTimeout(saveTimer);
    if (!dirty || finishing) return;
    dirty = false;
    try { await call("ph_exam_save", x.id, st); saved.textContent = `შენახულია ${new Date().toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`; }
    catch (err) { dirty = true; saved.textContent = err.messageKa || "ვერ შეინახა"; }
  };
  const touch = () => { dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(save, 1500); renderTabs(); };
  const keys = ["closed", ...x.matching.map((m) => m.n), ...x.problems.map((p) => p.n)];
  const filled = (k) => (k === "closed" ? Object.keys(st.closed).length : st.matching[k] ? st.matching[k].filter((c) => c.length).length
    : st.problems[k].filter((s) => s.trim()).length);
  const size = (k) => (k === "closed" ? x.closed.length : st.matching[k] ? 6 : st.problems[k].length);

  async function finish(auto) {
    if (finishing) return;
    if (!auto && !finishBtn.dataset.confirm) {
      finishBtn.dataset.confirm = "1";
      const empty = keys.filter((k) => filled(k) < size(k) && !(st.matching[k] && filled(k))).map((k) => (k === "closed" ? "1–35" : k));
      toast((empty.length ? `ბოლომდე შეუვსებელი: ${empty.join(", ")}. ` : "") + "დასასრულებლად კიდევ ერთხელ დააჭირე „დასრულებას“.", 5000);
      return;
    }
    finishing = true;
    clearInterval(clock);
    finishBtn.disabled = true;
    try {
      x = await call("ph_exam_finish", x.id, st);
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
    tabs.replaceChildren(...keys.map((k) => h("button.seg", { type: "button", "aria-pressed": String(k === part), dataset: { part: k },
      onclick: () => { part = k; render(); document.getElementById("main")?.scrollTo?.(0, 0); } }, k === "closed" ? "1–35" : k, h("small.ka-exam-badge", `${filled(k)}/${size(k)}`))));
  }
  const optButtons = (options, current, onPick) => h("div.en-mc", options.map((label, k) => h("button.en-opt", { type: "button", "aria-pressed": String(current === k),
    dataset: { value: String(k) }, onclick: (e) => {
      const v = current === k ? null : k;
      current = v;
      for (const b of e.currentTarget.parentElement.children) b.setAttribute("aria-pressed", "false");
      e.currentTarget.setAttribute("aria-pressed", String(v === k));
      onPick(v);
    } }, h("b", LETTERS[k]), h("span", richText(label)))));

  function render() {
    renderTabs();
    if (part === "closed") {
      view.replaceChildren(h("p.prose", "თითო კითხვაზე ხუთი პასუხიდან ერთია სწორი. ⚑ — მონიშნე, რომ ბოლოს დაუბრუნდე. ამოცანებში, სადაც მითითებულია, g = 10 მ/წმ²."),
        h("section.panel.en-reading-qs.hi-closed", x.closed.map((q, i) => {
          const flag = h("button.btn.btn-ghost.btn-sm.hi-flag", { type: "button", "aria-pressed": String(st.flags.includes(q.id)), title: "მონიშვნა",
            onclick: (e) => { st.flags = st.flags.includes(q.id) ? st.flags.filter((f) => f !== q.id) : [...st.flags, q.id]; e.currentTarget.setAttribute("aria-pressed", String(st.flags.includes(q.id))); touch(); } }, "⚑");
          return h("div.en-rq", { dataset: { q: q.id } }, h("div.en-rq-head", h("span.en-rq-n", String(i + 1)), h("span", richText(q.q_ka)), flag),
            q.figure ? h("div.geo-figure", svgNode(q.figure)) : null,
            optButtons(q.options, st.closed[q.id] ?? null, (v) => { if (v === null) delete st.closed[q.id]; else st.closed[q.id] = v; touch(); }));
        })));
    } else if (st.matching[part]) {
      const t = x.matching.find((m) => m.n === part);
      view.replaceChildren(h("h2", `${t.n}. შესაბამისობა — 5 ქულა`),
        h("section.panel", h("p.prose", richText(t.intro_ka)),
          h("div.grid-2.ph-match-lists",
            h("ol.ph-match-left", t.left.map((s) => h("li", richText(s)))),
            h("ul.ph-match-right", t.right.map((s, i) => h("li", h("b", `${t.letters[i]}. `), richText(s))))),
          matchingGrid(t, st.matching[part], touch),
          h("p.ka-essay-ctx", "ერთ ციფრს შეიძლება ერთი, რამდენიმე ან არც ერთი ასო შეესაბამებოდეს. ქულა = სწორი სვეტები მინუს 1.")));
    } else {
      const t = x.problems.find((p) => p.n === part);
      view.replaceChildren(h("h2", `${t.n}. ${t.title_ka} — ${t.points} ქულა`),
        h("div.ph-problem", problemMaterial(t), h("section.panel.en-reading-qs", solutionFields(t, st.problems[t.n], touch))));
    }
  }
  append(root, [h("div.ka-exam-bar", h("div", h("b", "ფიზიკა — გამოცდის სიმულაცია"), saved), h("div.ka-exam-right", timer, finishBtn)), tabs, view]);
  render();
}

function renderResult(root, x, onProfileChanged) {
  const r = x.result;
  const total = h("b", `${r.total} / ${r.max_points}`);
  const probSum = h("b", `${r.problems} / 18`);
  const verdict = h("p.summary-advice");
  const setVerdict = (res) => {
    verdict.textContent = res.total >= res.pass ? `ზღვარი (${res.pass} ქულა) გადალახულია.` : `ზღვრამდე (${res.pass} ქულა) აკლია ${res.pass - res.total} ქულა.`;
  };
  setVerdict(r);
  const refresh = async () => {
    const y = await call("ph_exam_get", x.id);
    total.textContent = `${y.result.total} / ${y.result.max_points}`;
    probSum.textContent = `${y.result.problems} / 18`;
    setVerdict(y.result);
    onProfileChanged?.();
  };
  const closedWrong = r.parts.closed.items.map((it, i) => ({ ...it, i })).filter((it) => !it.correct);
  const match = r.parts.matching.items;
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/ph/exam" }, "← გამოცდები"), h("h1", "გამოცდის შედეგი"),
      h("p.lead", fmtDate(r.started_at), r.over_time ? " · დრო ამოიწურა" : "")),
    h("section.panel.summary",
      h("div.summary-stats",
        h("div.summary-stat", total, h("span", r.final ? "ჯამი" : "ჯამი (ამოცანები — წინასწარი)")),
        h("div.summary-stat", h("b", `${r.closed} / 35`), h("span", "1–35")),
        h("div.summary-stat", h("b", `${r.matching} / 10`), h("span", "36–37")),
        h("div.summary-stat", probSum, h("span", "38–41"))),
      verdict,
      r.missing?.length ? h("p.summary-advice", `პასუხის გარეშე დარჩა: ${r.missing.join(", ")}.`) : null),
    h("section.panel", { style: "margin-top:16px" }, h("h2", `1–35: შეცდომები (${closedWrong.length})`),
      closedWrong.length ? h("ul.hi-wrong", closedWrong.map((it) => h("li", h("b", `${it.i + 1}. `, richText(it.q_ka)), h("br"),
        it.chosen == null ? "პასუხი არ იყო. " : "არასწორი. ", "სწორია: ", h("b", richText(it.answer)), ". ", richText(it.explain_ka))))
        : h("p", "ყველა სწორია!")),
    Object.entries(match).map(([n, m]) => h("section.panel", { style: "margin-top:16px", dataset: { part: n } },
      h("h2", `${n}. ${m.title_ka} — ${m.score} / 5`),
      h("ol.ph-match-explain", m.columns.map((c) => h("li", { class: c.correct ? "is-right" : "is-wrong" },
        h("b", richText(c.item_ka)), " → ", c.answer.length ? c.answer.join(", ") : "არც ერთი",
        c.correct ? "" : ` (შენ: ${c.chosen.length ? c.chosen.join(", ") : "არაფერი"})`, ". ", richText(c.explain_ka)))))),
    Object.entries(r.problem_attempts).sort((a, b) => Number(a[0]) - Number(b[0])).map(([n, id]) => {
      const sec = h("section.panel", { style: "margin-top:16px", dataset: { part: n } }, h("h2", `${n}-ე ამოცანა`));
      call("ph_problem_attempt", id).then((a) => sec.append(assessmentPanel("ph", a, { ...PH_API, compact: true, onSaved: refresh })));
      return sec;
    }),
  ]);
}

// ---------------------------------------------------------------- progress
export async function phProgressView(root) {
  const p = await call("ph_progress");
  const line = (s) => (s.total ? [meter(s.known / s.total), ` ${s.known} / ${s.total}`] : "—");
  append(root, [
    h("div.page-head", h("h1", "ფიზიკა — პროგრესი"), h("p.lead", "საკითხების მიხედვით ნასწავლი კითხვები, შესაბამისობა, ამოცანები 38–41 და გამოცდები.")),
    h("section.panel", h("div.panel-title", "საკითხების მიხედვით (ნასწავლი / სულ)"),
      h("div.ph-progress-wrap", h("table.ka-exam-table.hi-progress.ph-progress",
        h("thead", h("tr", h("th", "საკითხი"), h("th", "ფორმულები"), h("th", "დახურული"), h("th", "გამოთვლა"), h("th", "ნახაზები"))),
        h("tbody", p.topics.map((t) => h("tr", h("td", h("a", { href: `#/ph/cards/${t.id}` }, `${t.n}. ${t.name_ka}`)),
          h("td", line(t.drill)), h("td", line(t.tests)), h("td", line(t.calc)), h("td", line(t.graphs)))))))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", h("div.panel-title", h("a", { href: "#/ph/matching" }, "შესაბამისობა (36–37)")),
        h("ul.ka-items", p.matching.items.filter((i) => i.attempts).map((i) => h("li", `${i.title_ka} — `, h("b", `${i.best} / 5`)))),
        p.matching.tried ? null : h("p.hint", "ჯერ არცერთი არ გიცდია.")),
      h("section.panel", h("div.panel-title", h("a", { href: "#/ph/problems" }, "ამოცანები 38–41")),
        h("ul.ka-items", p.problems.items.filter((i) => i.attempts).map((i) => h("li", `${i.title_ka} — `,
          i.best == null ? h("span.hint", "შეუფასებელი") : h("b", `${i.best} / ${i.total}`)))),
        p.problems.tried ? null : h("p.hint", "ჯერ არცერთი არ გიცდია."))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", `გამოცდები (ზღვარი — ${p.pass} ქულა)`),
      p.exams.length ? h("div.hi-exam-chart", p.exams.slice().reverse().map((e) => h("a.hi-exam-col", { href: `#/ph/exam/${e.id}`, title: `${e.total} / ${e.max_points}` },
        h("span.hi-exam-fill", { style: `height:${pct(e.total, e.max_points)}%` }), h("small", String(e.total)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
  ]);
}
