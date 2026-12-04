// Practice mode: setup (#/practice) and the problem player (#/practice/:id).

import { call } from "../bridge.js";
import { append, debounce, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";
import { solutionPanel } from "../components/solution.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";

const COUNTS = [5, 10, 15, 20];
const LIMITS = [[0, "დროის გარეშე"], [10, "10 წთ"], [20, "20 წთ"], [45, "45 წთ"]];
const MATH_KEYS = [["√", "√"], ["π", "π"], ["^", "^"], ["/", "/"], [";", ";"], ["(", "("], [")", ")"], ["−", "-"]];
const LAST_CFG_KEY = "mathos.practice.last";

function remember(cfg) { try { sessionStorage.setItem(LAST_CFG_KEY, JSON.stringify(cfg)); } catch { /* optional */ } }
function recall() { try { return JSON.parse(sessionStorage.getItem(LAST_CFG_KEY) || "null"); } catch { return null; } }

// ============================================================== setup
export async function practiceSetupView(root, { query, router }) {
  const opts = await call("practice_options");
  const last = recall() || {};
  const state = {
    scope: query.topic ? "topic" : query.category ? "category" : last.scope || "topic",
    topic_id: query.topic || last.topic_id || null,
    category_id: query.category || last.category_id || opts.categories[0]?.id,
    difficulty: query.difficulty ? Number(query.difficulty) : last.difficulty ?? "auto",
    count: last.count || 10,
    time_limit_min: last.time_limit_min || 0,
  };
  if (state.topic_id) {
    const cat = opts.categories.find((c) => c.topics.some((t) => t.id === state.topic_id));
    if (cat) state.category_id = cat.id; else state.topic_id = null;
  }

  const scopeTabs = h("div.segmented", { role: "tablist" });
  const catChips = h("div.chip-row");
  const topicGrid = h("div.pick-grid");
  const scopeBody = h("div.setup-scope");
  const diffGrid = h("div.diff-grid");
  const countSeg = h("div.segmented");
  const limitSeg = h("div.segmented");
  const startBtn = h("button.btn.btn-primary.btn-lg", { type: "button" }, icon("play"), "ვარჯიშის დაწყება");
  const note = h("p.setup-note");

  const seg = (container, items, current, onPick) => {
    container.replaceChildren(...items.map(([value, label]) => h("button.seg", {
      type: "button", "aria-pressed": String(value === current), onclick: () => onPick(value) }, label)));
  };

  const render = () => {
    seg(scopeTabs, [["topic", "ერთი თემა"], ["category", "განყოფილება"], ["mixed", "შერეული"]], state.scope,
      (v) => { state.scope = v; render(); });

    const cat = opts.categories.find((c) => c.id === state.category_id) || opts.categories[0];
    catChips.replaceChildren(...opts.categories.map((c) => h("button.chip.chip-pick", {
      type: "button", "aria-pressed": String(c.id === cat.id),
      onclick: () => { state.category_id = c.id; state.topic_id = null; render(); } }, c.name_ka)));
    topicGrid.replaceChildren(...cat.topics.map((t) => h("button.pick", {
      type: "button", "aria-pressed": String(t.id === state.topic_id),
      onclick: () => { state.topic_id = t.id; render(); } },
      h("span.pick-title", t.name_ka),
      h("span.pick-sub", t.attempts ? [meter(t.mastery), ` ${Math.round(t.mastery * 100)}%`] : `${t.generators} ტიპის ამოცანა`))));

    scopeBody.replaceChildren(
      state.scope === "mixed"
        ? h("p.setup-note", "ამოცანები ყველა განყოფილებიდან — კარგი გამეორება გამოცდის წინ.")
        : h("div", catChips, state.scope === "topic" ? topicGrid : h("p.setup-note",
            `ამოცანები „${cat.name_ka}“-ს ყველა თემიდან, მონაცვლეობით.`)),
    );

    diffGrid.replaceChildren(
      h("button.diff", { type: "button", "aria-pressed": String(state.difficulty === "auto"),
        onclick: () => { state.difficulty = "auto"; render(); } },
        h("b", "ავტო"), h("span", "იწყება შენი დონიდან და იცვლება პასუხების მიხედვით")),
      ...opts.difficulties.map((d) => h("button.diff", { type: "button", "aria-pressed": String(state.difficulty === d.level),
        onclick: () => { state.difficulty = d.level; render(); } },
        h("b", String(d.level)), h("span", d.name_ka))),
    );
    seg(countSeg, COUNTS.map((n) => [n, String(n)]), state.count, (v) => { state.count = v; render(); });
    seg(limitSeg, LIMITS, state.time_limit_min, (v) => { state.time_limit_min = v; render(); });

    const ready = state.scope !== "topic" || state.topic_id;
    startBtn.disabled = !ready;
    note.textContent = ready ? "" : "აირჩიე თემა.";
  };

  startBtn.addEventListener("click", async () => {
    startBtn.disabled = true;
    const cfg = { scope: state.scope, difficulty: state.difficulty, count: state.count, time_limit_min: state.time_limit_min };
    if (state.scope === "topic") cfg.topic_id = state.topic_id;
    if (state.scope === "category") cfg.category_id = state.category_id;
    try {
      const st = await call("start_practice", cfg);
      remember({ ...cfg, category_id: state.category_id, topic_id: state.topic_id });
      router.go(`/practice/${st.session_id}`);
    } catch (err) {
      toast(err.messageKa || "ვერ დაიწყო.");
      startBtn.disabled = false;
    }
  });

  render();
  append(root, [
    h("div.page-head", h("div", h("h1", "ვარჯიში"),
      h("p", `${opts.generator_count} ტიპის ამოცანა, ექვსი სირთულით. ყოველი ამოცანის პასუხი ორი დამოუკიდებელი გზით არის შემოწმებული; ` +
        "1/2, 0,5 და 2/4 ტოლფასად ითვლება."))),
    h("div.setup",
      h("section.panel", h("div.panel-title", "რას ვივარჯიშებთ?"), scopeTabs, scopeBody),
      h("div.setup-side",
        h("section.panel", h("div.panel-title", "სირთულე"), diffGrid),
        h("section.panel",
          h("div.panel-title", "ამოცანების რაოდენობა"), countSeg,
          h("div.panel-title", { style: "margin-top:20px" }, "დრო"), limitSeg,
          h("div.setup-start", startBtn, note)),
      ),
    ),
  ]);
}

// ============================================================== player
export async function practiceSessionView(root, { params, onProfileChanged }) {
  const sid = Number(params.id);
  let st = await call("practice_state", sid);
  let timer = null;
  let mounted = false;

  const head = h("div.player-head");
  const body = h("div.player-body");
  append(root, [head, body]);

  const stopTimer = () => { if (timer) { clearInterval(timer); timer = null; } };
  const alive = () => { if (root.isConnected) mounted = true; return !mounted || root.isConnected; };

  const renderHead = () => {
    const p = st.problem;
    const dots = h("div.dots", st.progress.map((s, i) => h("i", { class: `is-${s}${i === st.index && !st.finished ? " is-current" : ""}`,
      title: `ამოცანა ${i + 1}` })));
    const clock = h("span.timer", icon("clock"), h("b", ""));
    head.replaceChildren(
      h("div.player-meta",
        h("a.btn.btn-ghost.btn-sm", { href: "#/practice" }, "← ვარჯიში"),
        p ? h("span.chip", p.topic_name_ka) : null,
        p ? h("span.chip.is-amber", `სირთულე ${p.difficulty} · ${p.difficulty_ka}`) : null,
        h("span.player-count", st.finished ? "დასრულდა" : `${st.index + 1} / ${st.count}`),
        st.time_left_s !== null && !st.finished ? clock : null,
        h("span.chip.xp-chip", icon("star"), `+${st.xp_total} XP`),
      ),
      dots,
    );
    stopTimer();
    if (st.time_left_s !== null && !st.finished) {
      let left = st.time_left_s;
      const show = () => {
        const m = Math.floor(left / 60), s = left % 60;
        clock.querySelector("b").textContent = `${m}:${String(s).padStart(2, "0")}`;
        clock.classList.toggle("is-low", left <= 60);
      };
      show();
      timer = setInterval(async () => {
        if (!alive()) { stopTimer(); return; }
        left = Math.max(0, left - 1);
        show();
        if (left === 0) {
          stopTimer();
          st = await call("practice_state", sid);
          toast("დრო ამოიწურა.");
          render();
        }
      }, 1000);
    }
  };

  const render = () => {
    renderHead();
    if (st.finished) { renderSummary(body, st.summary); return; }
    renderProblem();
  };

  const renderProblem = () => {
    const p = st.problem;
    const answered = Boolean(st.result);
    const input = h("input.input.is-math.answer-input#answer", {
      type: "text", autocomplete: "off", spellcheck: "false", "aria-label": "პასუხი",
      placeholder: "შენი პასუხი", disabled: answered,
    });
    const preview = h("div.answer-preview", { "aria-live": "polite" });
    const feedback = h("div.answer-feedback", { role: "status" });
    const hintsBox = h("div.hints", p.hints_shown.map((hint, i) => hintEl(hint, i)));
    const resultBox = h("div.result-slot");

    const checkBtn = h("button.btn.btn-primary", { type: "button", disabled: answered }, icon("check"), "შემოწმება");
    const hintBtn = h("button.btn", { type: "button", disabled: answered || p.hints_shown.length >= p.hint_count },
      icon("bulb"), `მინიშნება (${p.hints_shown.length}/${p.hint_count})`);
    const revealBtn = h("button.btn.btn-ghost", { type: "button", disabled: answered }, icon("eye"), "ამოხსნის ნახვა");
    const actions = h("div.answer-actions", checkBtn, hintBtn, revealBtn);

    const updatePreview = debounce(async () => {
      const text = input.value;
      if (!text.trim()) { preview.replaceChildren(); return; }
      try {
        const { latex } = await call("preview_answer", text, p.answer_kind);
        preview.replaceChildren(latex ? h("span", "ასე წავიკითხე: ", mathEl(latex)) : h("span.muted", "ჯერ ვერ ვკითხულობ — გააგრძელე წერა"));
      } catch { /* preview is optional */ }
    }, 180);
    input.addEventListener("input", () => { feedback.replaceChildren(); updatePreview(); });

    const keys = h("div.math-keys", MATH_KEYS.map(([label, insert]) => h("button.key", {
      type: "button", tabindex: "-1", disabled: answered, title: `ჩასვი ${label}`,
      onclick: () => {
        const s = input.selectionStart ?? input.value.length, e = input.selectionEnd ?? s;
        input.value = input.value.slice(0, s) + insert + input.value.slice(e);
        input.focus();
        input.setSelectionRange(s + insert.length, s + insert.length);
        updatePreview();
      } }, label)));

    const showResult = (res, fresh = true) => {
      input.disabled = true;
      for (const b of [checkBtn, hintBtn, revealBtn, ...keys.children]) b.disabled = true;
      resultBox.replaceChildren(resultEl(res, st.index + 1 >= st.count));
      resultBox.querySelector(".next-btn")?.addEventListener("click", goNext);
      resultBox.querySelector(".next-btn")?.focus();
      if (!fresh) return;                         // re-rendering an answered problem: no sounds or toasts again
      if (!res.solution_viewed) play(res.correct ? "correct" : "wrong");
      if (res.xp) toast(`+${res.xp} XP`, 1800);
      if (res.mistake_resolved) toast("შეცდომა გამოსწორებულია ✓", 2600);
      if (res.mission?.completed) celebrate("დღის დავალება შესრულებულია!", `+${res.mission.bonus_xp} XP ბონუსი`, "done");
      if (res.level?.leveled_up) celebrate(`ახალი დონე: ${res.level.level}!`, "ასე გააგრძელე", "level");
      for (const a of res.new_achievements || []) toast(`მიღწევა: ${a.name_ka}`, 4000);
      onProfileChanged?.();
    };

    const goNext = async () => {
      st = await call("practice_next", sid);
      render();
      body.querySelector("#answer")?.focus();
    };

    const submit = async () => {
      const text = input.value;
      if (!text.trim()) { feedback.replaceChildren(h("span.is-warn", "ჯერ ჩაწერე პასუხი.")); input.focus(); return; }
      checkBtn.disabled = true;
      try {
        const res = await call("practice_submit", sid, text);
        if (!res.understood) {
          feedback.replaceChildren(h("span.is-warn", res.message_ka), h("span.muted", ` ${res.format_ka}`));
          checkBtn.disabled = false;
          return;
        }
        st.result = res;
        st.progress[st.index] = res.correct ? "correct" : "wrong";
        st.xp_total += res.xp;
        renderHead();
        showResult(res);
      } catch (err) {
        feedback.replaceChildren(h("span.is-warn", err.messageKa || "შეცდომა."));
        checkBtn.disabled = false;
        if (err.code === "practice") { st = await call("practice_state", sid); render(); }
      }
    };

    checkBtn.addEventListener("click", submit);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); submit(); } });
    hintBtn.addEventListener("click", async () => {
      try {
        const res = await call("practice_hint", sid);
        hintsBox.append(hintEl(res.hint, res.hints_used - 1));
        p.hints_shown.push(res.hint);
        hintBtn.lastChild.textContent = `მინიშნება (${res.hints_used}/${p.hint_count})`;
        hintBtn.disabled = res.hints_left === 0;
      } catch (err) { toast(err.messageKa || "შეცდომა."); }
    });
    revealBtn.addEventListener("click", async () => {
      if (!confirmReveal(revealBtn)) return;
      const res = await call("practice_reveal", sid);
      revealBtn.lastChild.textContent = "ამოხსნა ნანახია";
      st.result = res;
      st.progress[st.index] = "revealed";
      renderHead();
      showResult(res);
    });

    body.replaceChildren(
      h("article.problem-card",
        h("div.problem-kicker", p.title_ka),
        h("p.problem-text", p.prompt_ka),
        p.prompt_latex ? mathEl(p.prompt_latex, { display: true, tag: "div", cls: "problem-math" }) : null,
        p.choices?.length ? h("div.choices", p.choices.map((c) => h("button.choice", { type: "button",
          onclick: () => { input.value = c.id; submit(); } }, h("b", c.label || c.id), mathEl(c.latex)))) : null,
        h("div.answer-zone",
          h("label.answer-label", { for: "answer" }, "პასუხი"),
          h("div.answer-row", input),
          keys,
          h("div.answer-hint", p.answer_format_ka),
          preview, feedback,
          actions),
        hintsBox,
      ),
      resultBox,
    );
    if (answered) showResult(st.result, false);
    else setTimeout(() => input.focus(), 0);
  };

  render();
}

function confirmReveal(btn) {
  if (btn.dataset.armed === "1") return true;
  btn.dataset.armed = "1";
  btn.lastChild.textContent = "დარწმუნებული ხარ? ამოცანა არ ჩაითვლება";
  setTimeout(() => { btn.dataset.armed = ""; btn.lastChild.textContent = "ამოხსნის ნახვა"; }, 4000);
  return false;
}

function hintEl(hint, i) {
  return h("div.hint", h("div.hint-label", icon("bulb"), `მინიშნება ${i + 1}`),
    h("p", hint.text_ka), hint.latex ? mathEl(hint.latex, { display: true, tag: "div" }) : null);
}

function resultEl(res, isLast) {
  const tone = res.correct ? "is-right" : res.solution_viewed ? "is-info" : "is-wrong";
  return h("section.result", { class: tone },
    h("div.verdict", icon(res.correct ? "check" : res.solution_viewed ? "eye" : "x"),
      h("div", h("b", res.verdict_ka),
        res.user_answer && !res.correct ? h("div.verdict-sub", "შენი პასუხი: ", h("code", res.user_answer)) : null)),
    // after a mistake the solution unfolds one step at a time; a correct answer shows it all
    solutionPanel(res, { progressive: !res.correct }),
    h("div.result-actions",
      h("button.btn.btn-primary.next-btn", { type: "button" }, isLast ? "შედეგების ნახვა" : "შემდეგი ამოცანა", icon("arrow"))),
  );
}

function renderSummary(body, s) {
  const pct = s.accuracy === null ? "—" : `${Math.round(s.accuracy * 100)}%`;
  const mins = Math.max(1, Math.round(s.duration_s / 60));
  body.replaceChildren(
    h("section.panel.summary",
      h("h1", s.reason === "time" ? "დრო ამოიწურა" : "ვარჯიში დასრულდა"),
      h("div.summary-stats",
        stat(`${s.correct}/${s.answered}`, "სწორი"),
        stat(pct, "სიზუსტე"),
        stat(`+${s.xp}`, "XP"),
        stat(`${mins} წთ`, "დრო"),
        stat(String(s.hints_used), "მინიშნება")),
      h("p.summary-advice", s.advice_ka),
      s.by_topic.length ? h("div.row-list", s.by_topic.map((t) => h("a.row", { href: `#/learn/${t.topic_id}` },
        h("div.row-main", h("div.row-title", t.name_ka)),
        h("div.row-end", meter(t.answered ? t.correct / t.answered : 0), h("b.meter-value", `${t.correct}/${t.answered}`))))) : null,
      s.wrong.length ? [
        h("div.panel-title", { style: "margin-top:20px" }, "გადასახედი ამოცანები"),
        h("div.wrong-list", s.wrong.map((w) => h("div.wrong-item",
          h("p", `${w.index + 1}. ${w.prompt_ka}`),
          w.prompt_latex ? mathEl(w.prompt_latex, { display: true, tag: "div" }) : null,
          h("div.wrong-answers",
            w.solution_viewed ? h("span.muted", "ამოხსნა ნანახია") : h("span", "შენი: ", h("code", w.user_answer || "—")),
            h("span", "სწორი: ", mathEl(w.answer_latex)))))),
      ] : null,
      s.achievements.length ? h("p.summary-ach", icon("trophy"), "ახალი მიღწევები: ", s.achievements.map((a) => a.name_ka).join(", ")) : null,
      h("div.result-actions",
        s.mode === "daily" ? h("a.btn.btn-primary", { href: "#/daily" }, "დღის დავალება") : h("a.btn.btn-primary", { href: "#/practice" }, "ახალი ვარჯიში"),
        s.wrong.length ? h("a.btn", { href: "#/mistakes" }, "ჩემი შეცდომები") : null,
        h("a.btn", { href: "#/home" }, "მთავარი")),
    ),
  );
}

function stat(value, label) {
  return h("div.summary-stat", h("b", value), h("span", label));
}

