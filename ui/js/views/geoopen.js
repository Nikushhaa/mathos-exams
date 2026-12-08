// Geography stages g7–g8: the open tasks 28–37 (#/geo/open) with self- or AI-assessment, the regions of Georgia
// (#/geo/regions), the exam simulation (#/geo/exam) and progress (#/geo/progress).
// Content: content/geography/open.json (written for the app; region data from the 2014 census).

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { play } from "../sound.js";
import { svgNode } from "../svg.js";
import { assessmentPanel } from "./hiopen.js";

const MC = ["ა", "ბ", "გ", "დ"];
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);
const fmtLeft = (ms) => { const s = Math.max(0, Math.round(ms / 1000)); return `${Math.floor(s / 3600)}:${String(Math.floor((s % 3600) / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; };
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");
const fmtNum = (x) => String(x).replace(/\B(?=(\d{3})+(?!\d))/g, " ").replace(".", ",");
const GEO_API = { ai: (id) => call("geo_open_ai", id), assess: (id, pts) => call("geo_open_assess", id, pts) };

// ---------------------------------------------------------------- shared pieces
function taskMaterial(t) {
  return h("section.panel.geo-open-material",
    h("p.prose", t.intro_ka),
    t.figures.length ? h("div.geo-open-figs", { dataset: { n: String(t.figures.length) } },
      t.figures.map((f) => h("div.geo-figure", { role: "img", "aria-label": "რუკა ან დიაგრამა" }, svgNode(f)))) : null,
    t.table ? h("table.ka-exam-table.geo-open-table", h("caption", t.table.caption_ka),
      h("thead", h("tr", t.table.head.map((c) => h("th", c)))), h("tbody", t.table.rows.map((r) => h("tr", r.map((c) => h("td", c)))))) : null);
}

function answerFields(t, answers, onInput) {
  return t.questions.map((q, i) => {
    const ta = h("textarea.input.hi-answer", { rows: q.points >= 2 ? 4 : q.kind === "text" ? 3 : 2, "aria-label": `პასუხი ${q.n}`,
      placeholder: q.kind === "num" ? "გამოთვლა და პასუხი" : q.kind === "set" ? "ციფრები, მაგ. 1, 2" : q.kind === "pick" ? "ასო და დასაბუთება" : "",
      oninput: (e) => { answers[i] = e.target.value; onInput?.(); } });
    ta.value = answers[i] || "";
    return h("div.en-rq.hi-open-q", { dataset: { n: q.n } },
      h("div.en-rq-head", h("span.en-rq-n", q.n), h("span", q.q_ka), h("span.chip", `${q.points} ქ.`)), ta);
  });
}

function regionPanel(r) {
  return h("section.panel.geo-region", { style: "margin-top:16px" },
    h("div.panel-title", `${r.name_ka} — კომპლექსური დახასიათება`),
    h("dl.hi-dl",
      h("dt", "ცენტრი"), h("dd", r.centre_ka),
      h("dt", "ფართობი, მოსახლეობა"), h("dd", `${fmtNum(r.area)} კმ² · ${fmtNum(r.population)} კაცი (2014) · ${fmtNum(r.density)} კაცი/კმ²`),
      h("dt", "ბუნება"), h("dd", r.nature_ka),
      h("dt", "მეურნეობა"), h("dd", r.economy_ka),
      h("dt", "რატომ აქ"), h("dd", r.explain_ka),
      h("dt", "გამოწვევები"), h("dd", r.issues_ka)));
}

// ---------------------------------------------------------------- list and task (g7)
export async function geoOpenListView(root) {
  const o = await call("geo_open_list");
  append(root, [
    h("div.page-head", h("h1", "ღია დავალებები (28–37)"),
      h("p.lead", `2025 წლის ტესტის ფორმატით: ათი პოზიცია, სულ 32 ქულა. ${o.items.length} დავალება; ნაცადი: ${o.tried}, სრული ქულით: ${o.done}.`)),
    h("div.notice", h("div", h("strong", "როგორ ფასდება: "),
      "დაწერე პასუხები (გამოთვლებში — პროცესიც) და დააჭირე „შემოწმებას“. გამოჩნდება ნიმუში და ავტომატური შეფასება; ",
      "შემდეგ ქულას თვითონ დაუწერ (ან სთხოვ AI-ს, თუ პარამეტრებში გასაღები გაქვს).")),
    o.types.map((ty) => h("section.geo-section", { style: "margin-top:16px", dataset: { type: ty.type } },
      h("h2", `${ty.type}. ${ty.name_ka}`, h("span.chip", { style: "margin-left:8px" }, `${ty.points} ქულა`)),
      h("div.en-topics.hi-maps", o.items.filter((x) => x.type === ty.type).map((x) => h("a.pick.en-topic", { href: `#/geo/open/${x.id}`, dataset: { item: x.id } },
        h("span.pick-title", x.title_ka),
        h("span.pick-sub", x.best == null ? (x.attempts ? `${x.attempts}-ჯერ, შეუფასებელი` : `${x.total} ქულა`) : `საუკეთესო: ${x.best} / ${x.total} · ${x.attempts}-ჯერ`)))))),
    h("p", { style: "margin-top:16px" }, h("a.btn", { href: "#/geo/regions" }, icon("book"), "საქართველოს რეგიონები — ცნობარი")),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

export async function geoOpenView(root, { params, onProfileChanged }) {
  const t = await call("geo_open_get", params.id);
  const started = Date.now();
  const answers = new Array(t.questions.length).fill("");
  const result = h("div");
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const form = h("section.panel.en-reading-qs", answerFields(t, answers), h("div.setup-start", { style: "margin-top:16px" }, submitBtn));
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/geo/open" }, "← ღია დავალებები"),
      h("h1", t.title_ka),
      h("p.lead", `${t.type}-ე დავალება · ${t.type_name_ka} · ${t.points} ქულა`, t.best != null ? ` · საუკეთესო შეფასება: ${t.best} / ${t.points}` : "")),
    h(`div.geo-open-task${t.figures.length > 1 ? ".is-wide" : ""}`, taskMaterial(t), form),
    result,
    h("div.result-actions", { style: "margin-top:16px" },
      t.prev ? h("a.btn.btn-ghost", { href: `#/geo/open/${t.prev}` }, "← წინა") : null,
      t.next ? h("a.btn.btn-ghost", { href: `#/geo/open/${t.next}` }, "შემდეგი →") : null),
    h("p.ka-essay-ctx", t.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      const a = await call("geo_open_submit", t.id, answers, Date.now() - started);
      for (const ta of form.querySelectorAll("textarea")) ta.readOnly = true;
      submitBtn.remove();
      play("correct");
      onProfileChanged?.();
      result.replaceChildren(h("section.panel.hi-assess-panel", { style: "margin-top:16px" }, h("h2", "შეფასება"),
        assessmentPanel("geo", a, { ...GEO_API, onSaved: () => onProfileChanged?.() })),
      a.region ? regionPanel(a.region) : "");
      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) { toast(err.messageKa || "ვერ შემოწმდა.", 4000); submitBtn.disabled = false; }
  }
}

// ---------------------------------------------------------------- regions reference
export async function geoRegionsView(root) {
  const o = await call("geo_regions");
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/geo/open" }, "← ღია დავალებები"), h("h1", "საქართველოს რეგიონები"),
      h("p.lead", "თბილისი, 9 მხარე და აჭარა: ცენტრი, ფართობი, მოსახლეობა, ბუნება, მეურნეობა და გამოწვევები — 37-ე დავალების კომპლექსური დახასიათებისთვის. ",
        "აფხაზეთი ოკუპირებულია, 2014 წლის აღწერა იქ არ ჩატარებულა.")),
    h("section.panel",
      h("table.ka-exam-table.geo-regions-table",
        h("thead", h("tr", h("th", "ერთეული"), h("th", "ცენტრი"), h("th.num", "ფართობი, კმ²"), h("th.num", "მოსახლეობა (2014)"), h("th.num", "კაცი/კმ²"), h("th", ""))),
        h("tbody", o.regions.map((r) => h("tr", { dataset: { region: r.id } }, h("td", h("b", r.name_ka)), h("td", r.centre_ka), h("td.num", fmtNum(r.area)),
          h("td.num", fmtNum(r.population)), h("td.num", fmtNum(r.density)),
          h("td", h("a.btn.btn-sm", { href: `#/geo/open/${r.id}` }, r.best == null ? "დავალება" : `${r.best} / ${r.total}`))))))),
    h("details.panel.panel-quiet", { style: "margin-top:16px" }, h("summary", "დახასიათებები (ჯერ დავალება სცადე, მერე წაიკითხე)"),
      o.regions.map((r) => regionPanel(r))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

// ---------------------------------------------------------------- exam (g8)
export async function geoExamListView(root, { router }) {
  const o = await call("geo_exam_overview");
  const start = async () => {
    try { const x = await call("geo_exam_start"); router.go(`/geo/exam/${x.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  append(root, [
    h("div.page-head", h("h1", "გამოცდის სიმულაცია"),
      h("p.lead", `მთელი ტესტი ერთ სესიაში: ${o.max_points} ქულა, ${Math.floor(o.minutes / 60)} საათი და ${o.minutes % 60} წუთი. ${o.pass_ka}`)),
    h("section.panel",
      h("table.ka-exam-table", h("thead", h("tr", h("th", "დავალება"), h("th", ""), h("th", "ქულა"))),
        h("tbody", h("tr", h("td", "1–27"), h("td", "დახურული: ერთი კითხვა ყოველი საკითხიდან (20), 4 გამოთვლა, 3 დიაგრამა"), h("td.num", h("b", "27"))),
          o.open_types.map((t) => h("tr", h("td", t.type), h("td", t.name_ka), h("td.num", h("b", String(t.points))))))),
      h("p.ka-essay-ctx", "1–27 ავტომატურად მოწმდება. ღია დავალებები ჯერ ავტომატურ შეფასებას მიიღებს, საბოლოოდ კი შენი შეფასება (ან AI-ს) ჩაითვლება."),
      h("div.setup-start", { style: "margin-top:16px" },
        o.open
          ? h("a.btn.btn-primary.btn-lg", { href: `#/geo/exam/${o.open.id}` }, icon("play"), `გაგრძელება (დარჩა ${fmtLeft(o.open.remaining_ms)})`)
          : h("button.btn.btn-primary.btn-lg", { type: "button", disabled: o.available ? null : true, onclick: start }, icon("play"), "გამოცდის დაწყება"))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "ჩემი გამოცდები"),
      o.history.length
        ? h("table.ka-exam-table", h("tbody", o.history.map((x) => h("tr", { dataset: { exam: String(x.id) } },
          h("td", h("a", { href: `#/geo/exam/${x.id}` }, fmtDate(x.started_at))),
          h("td", x.finished ? `${x.total} / ${x.max_points} (${pct(x.total, x.max_points)}%)` : "მიმდინარე"),
          h("td", x.finished && !x.final ? h("span.chip.is-warn", "ღია დავალებები შესაფასებელია") : null)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
    h("p", h("a.btn.btn-ghost", { href: "#/geo/progress" }, icon("chart"), "პროგრესი")),
  ]);
}

export async function geoExamView(root, { params, onProfileChanged }) {
  let x = await call("geo_exam_get", params.id);
  if (x.finished) { renderResult(root, x, onProfileChanged); return; }
  const st = { closed: {}, open: {}, flags: [], ...x.state };
  for (const t of x.open) if (!Array.isArray(st.open[t.type])) st.open[t.type] = new Array(t.questions.length).fill("");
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
    try { await call("geo_exam_save", x.id, st); saved.textContent = `შენახულია ${new Date().toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`; }
    catch (err) { dirty = true; saved.textContent = err.messageKa || "ვერ შეინახა"; }
  };
  const touch = () => { dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(save, 1500); renderTabs(); };
  const filled = (key) => (key === "closed" ? Object.keys(st.closed).length : st.open[key].filter((s) => s.trim()).length);
  const size = (key) => (key === "closed" ? x.closed.length : x.open.find((t) => t.type === key).questions.length);
  const keys = ["closed", ...x.open.map((t) => t.type)];

  async function finish(auto) {
    if (finishing) return;
    if (!auto && !finishBtn.dataset.confirm) {
      finishBtn.dataset.confirm = "1";
      const empty = keys.filter((k) => filled(k) < size(k)).map((k) => (k === "closed" ? "1–27" : k));
      toast((empty.length ? `ბოლომდე შეუვსებელი: ${empty.join(", ")}. ` : "") + "დასასრულებლად კიდევ ერთხელ დააჭირე „დასრულებას“.", 5000);
      return;
    }
    finishing = true;
    clearInterval(clock);
    finishBtn.disabled = true;
    try {
      x = await call("geo_exam_finish", x.id, st);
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
      onclick: () => { part = k; render(); document.getElementById("main")?.scrollTo?.(0, 0); } }, k === "closed" ? "1–27" : k, h("small.ka-exam-badge", `${filled(k)}/${size(k)}`))));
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
            q.figure ? h("div.geo-figure", svgNode(q.figure)) : null,
            optButtons(q.options, st.closed[q.id] ?? null, (v) => { if (v === null) delete st.closed[q.id]; else st.closed[q.id] = v; touch(); }));
        })));
    } else {
      const t = x.open.find((o) => o.type === part);
      view.replaceChildren(h("h2", `${t.type}. ${t.type_name_ka} — ${t.points} ქულა`),
        h(`div.geo-open-task${t.figures.length > 1 ? ".is-wide" : ""}`, taskMaterial(t), h("section.panel.en-reading-qs", answerFields(t, st.open[t.type], touch))));
    }
  }
  append(root, [h("div.ka-exam-bar", h("div", h("b", "გეოგრაფია — გამოცდის სიმულაცია"), saved), h("div.ka-exam-right", timer, finishBtn)), tabs, view]);
  render();
}

function renderResult(root, x, onProfileChanged) {
  const r = x.result;
  const total = h("b", `${r.total} / ${r.max_points}`);
  const openSum = h("b", `${r.open} / 32`);
  const refresh = async () => {
    const y = await call("geo_exam_get", x.id);
    total.textContent = `${y.result.total} / ${y.result.max_points}`;
    openSum.textContent = `${y.result.open} / 32`;
    onProfileChanged?.();
  };
  const closedWrong = r.parts.closed.items.map((it, i) => ({ ...it, i })).filter((it) => !it.correct);
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/geo/exam" }, "← გამოცდები"), h("h1", "გამოცდის შედეგი"),
      h("p.lead", fmtDate(r.started_at), r.over_time ? " · დრო ამოიწურა" : "")),
    h("section.panel.summary",
      h("div.summary-stats",
        h("div.summary-stat", total, h("span", r.final ? "ჯამი" : "ჯამი (ღია — წინასწარი)")),
        h("div.summary-stat", h("b", `${r.closed} / 27`), h("span", "1–27")),
        h("div.summary-stat", openSum, h("span", "28–37"))),
      r.missing?.length ? h("p.summary-advice", `პასუხის გარეშე დარჩა: ${r.missing.join(", ")}.`) : null,
      h("p.summary-advice", "NAEC-ის გეოგრაფიის სახელმძღვანელოში ზღვარი არ არის მითითებული — შეადარე შენს წინა შედეგებს „პროგრესში“.")),
    h("section.panel", { style: "margin-top:16px" }, h("h2", `1–27: შეცდომები (${closedWrong.length})`),
      closedWrong.length ? h("ul.hi-wrong", closedWrong.map((it) => h("li", h("b", `${it.i + 1}. ${it.q_ka}`), h("br"),
        it.chosen == null ? "პასუხი არ იყო. " : "არასწორი. ", "სწორია: ", h("b", it.answer), ". ", it.explain_ka)))
        : h("p", "ყველა სწორია!")),
    Object.entries(r.open_attempts).sort((a, b) => Number(a[0]) - Number(b[0])).map(([typ, id]) => {
      const sec = h("section.panel", { style: "margin-top:16px", dataset: { part: typ } }, h("h2", `${typ}-ე დავალება`));
      call("geo_open_attempt", id).then((a) => sec.append(assessmentPanel("geo", a, { ...GEO_API, compact: true, onSaved: refresh })));
      return sec;
    }),
  ]);
}

// ---------------------------------------------------------------- progress
export async function geoProgressView(root) {
  const p = await call("geo_progress");
  const line = (s) => (s.total ? [meter(s.known / s.total), ` ${s.known} / ${s.total}`] : "—");
  append(root, [
    h("div.page-head", h("h1", "გეოგრაფია — პროგრესი"), h("p.lead", "საკითხები, უნარები, რუკები, ღია დავალებები და გამოცდები.")),
    h("section.panel", h("div.panel-title", "საკითხების მიხედვით (ნასწავლი კითხვები)"),
      h("table.ka-exam-table.hi-progress", h("thead", h("tr", h("th", "საკითხი"), h("th", "ტერმინები და რიცხვები"), h("th", "დახურული"))),
        h("tbody", p.topics.map((t) => h("tr", h("td", h("a", { href: `#/geo/cards/${t.id}` }, `${t.n}. ${t.name_ka}`)), h("td", line(t.terms)), h("td", line(t.tests))))))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "გამოთვლები და თვალსაჩინოებები"),
      h("table.ka-exam-table.hi-progress", h("tbody", p.skills.map((s) => h("tr", h("td", h("a", { href: `#/geo/${s.kind}` }, s.title_ka)), h("td", line(s))))))),
    h("div.grid-2", { style: "margin-top:16px" },
      h("section.panel", h("div.panel-title", h("a", { href: "#/geo/map" }, "რუკები")),
        h("ul.ka-items", p.maps.maps.map((m) => h("li", m.title_ka, " — ", m.best == null ? h("span.hint", "ჯერ არა") : h("b", `${m.best} / ${m.questions}`))))),
      h("section.panel", h("div.panel-title", h("a", { href: "#/geo/open" }, "ღია დავალებები (28–37)")),
        h("ul.ka-items", p.open.items.filter((i) => i.attempts).map((i) => h("li", `${i.type}. ${i.title_ka} — `,
          i.best == null ? h("span.hint", "შეუფასებელი") : h("b", `${i.best} / ${i.total}`)))),
        p.open.tried ? null : h("p.hint", "ჯერ არცერთი არ გიცდია."))),
    h("section.panel", { style: "margin-top:16px" }, h("div.panel-title", "გამოცდები"),
      p.exams.length ? h("div.hi-exam-chart", p.exams.slice().reverse().map((e) => h("a.hi-exam-col", { href: `#/geo/exam/${e.id}`, title: `${e.total} / ${e.max_points}` },
        h("span.hi-exam-fill", { style: `height:${pct(e.total, e.max_points)}%` }), h("small", String(e.total)))))
        : h("p.hint", "ჯერ გამოცდა არ ჩაგიბარებია.")),
  ]);
}
