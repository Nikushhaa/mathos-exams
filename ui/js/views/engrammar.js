// English grammar (Phase 22 = English stage e2; the player also serves vocabulary, stage e3): topic list with practice setup (#/en/grammar),
// one topic (#/en/grammar/:id) and the exercise player (#/en/grammar/session/:id).
// Rules, examples and exercises come from content/english/grammar.json (written for the app).

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";
import { svgNode } from "../svg.js";
import { richText } from "../math.js";

const COUNTS = [5, 10, 15, 20];
const LETTERS = ["A", "B", "C", "D", "E"];          // physics closed questions have five options
const pct = (known, total) => (total ? Math.round((known / total) * 100) : 0);

// One player for every multiple-choice bank: English grammar/vocabulary, history (h3–h4) and geography (g2, g4–g6).
const KINDS = {
  grammar: { start: "en_practice_start", base: "/en/grammar", back: "← გრამატიკა", en: true },
  vocab: { start: "en_vocab_start", base: "/en/vocabulary", back: "← ლექსიკა", en: true },
  chrono: { start: "hi_chrono_start", base: "/hi/chronology", back: "← ქრონოლოგია და პირები", rule: "ბარათი", review: "გადახედე ბარათებს" },
  tests: { start: "hi_tests_start", base: "/hi/tests", back: "← დახურული დავალებები", rule: "ბარათი", review: "გადახედე ბარათებს" },
  // Geography (g2, g4–g6): one endpoint, the bank is its first argument.
  geo_terms: { start: "geo_practice_start", bank: "terms", base: "/geo/terms", back: "← ტერმინები და რიცხვები", rule: "ბარათი", review: "გადახედე ბარათებს" },
  geo_tests: { start: "geo_practice_start", bank: "tests", base: "/geo/tests", back: "← დახურული დავალებები", rule: "ბარათი", review: "გადახედე ბარათებს" },
  geo_calc: { start: "geo_practice_start", bank: "calc", base: "/geo/calc", back: "← გამოთვლები", rule: "ყველა გამოთვლა", review: "გაიმეორე ეს ტიპები" },
  geo_charts: { start: "geo_practice_start", bank: "charts", base: "/geo/charts", back: "← თვალსაჩინოებები", rule: "ყველა თვალსაჩინოება", review: "გაიმეორე ეს ტიპები" },
  // Physics (f2): texts carry $…$ math, drawn with KaTeX.
  ph_drill: { start: "ph_drill_start", base: "/ph/drill", back: "← ფორმულები და ტერმინები", rule: "ბარათი", review: "გადახედე ბარათებს", math: true },
  ph_tests: { start: "ph_practice_start", bank: "tests", base: "/ph/tests", back: "← დახურული დავალებები", rule: "ბარათი", review: "გადახედე ბარათებს", math: true },
  ph_calc: { start: "ph_practice_start", bank: "calc", base: "/ph/calc", back: "← ამოცანები", rule: "ბარათი", review: "გადახედე ბარათებს", math: true },
  ph_graphs: { start: "ph_practice_start", bank: "graphs", base: "/ph/graphs", back: "← გრაფიკები და ნახაზები", rule: "ბარათი", review: "გადახედე ბარათებს", math: true },
};

export async function startPractice(config, kind = "grammar") {
  try {
    const K = KINDS[kind];
    const st = K.bank ? await call(K.start, K.bank, config) : await call(K.start, config);
    location.hash = `#${K.base}/session/${st.session_id}`;
  } catch (err) {
    toast(err.messageKa || "ვარჯიში ვერ დაიწყო.", 5000);
  }
}

export function progressLine(p) {
  return p.seen ? h("span.pick-sub", meter(p.known / p.total), ` ${pct(p.known, p.total)}% · ${p.known} / ${p.total}`)
    : h("span.pick-sub", `${p.total} სავარჯიშო`);
}

// ============================================================== list + setup
export async function enGrammarView(root, { query }) {
  const o = await call("en_grammar_overview");
  const st = o.stats;
  let count = 10;
  let scope = query.scope === "mistakes" ? "mistakes" : "all";

  const countSeg = h("div.segmented", { role: "group", "aria-label": "სავარჯიშოების რაოდენობა" },
    COUNTS.map((n) => h("button.seg", { type: "button", "aria-pressed": String(n === count),
      onclick: (e) => { count = n; for (const b of countSeg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); } }, String(n))));
  const SCOPE_LABELS = [["all", "ყველა საკითხი"], ["new", "ჯერ უნახავი"], ["mistakes", `ჩემი შეცდომები (${st.mistakes})`]];
  const scopeSeg = h("div.segmented", { role: "group", "aria-label": "რა ივარჯიშო" },
    SCOPE_LABELS.map(([id, label]) => h("button.seg", { type: "button", "aria-pressed": String(id === scope),
      onclick: (e) => { scope = id; for (const b of scopeSeg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); } }, label)));

  append(root, [
    h("div.page-head", h("h1", "გრამატიკა"),
      h("p.lead", `პროგრამის ${o.topics.length} გრამატიკული საკითხი: წესი ქართულად, ინგლისური მაგალითები, ტიპური შეცდომები და `
        + `${st.exercises} სავარჯიშო.`)),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${st.known} / ${st.exercises}`), h("span", "ნასწავლი სავარჯიშო")),
      h("div.summary-stat", h("b", String(st.seen)), h("span", "ნანახი")),
      h("div.summary-stat", h("b", String(st.mistakes)), h("span", "გასასწორებელი")),
      h("div.summary-stat", h("b", `${st.today.correct} / ${st.today.answered}`), h("span", "დღეს სწორი"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "შერეული ვარჯიში"), scopeSeg,
      h("div.panel-title", { style: "margin-top:16px" }, "რაოდენობა"), countSeg,
      h("div.setup-start", { style: "margin-top:16px" },
        h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ scope, count }) }, icon("play"), "დაწყება"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "საკითხები"),
      h("div.en-topics", o.topics.map((t, i) => h("a.pick.en-topic", { href: `#/en/grammar/${t.id}`, dataset: { topic: t.id } },
        h("span.pick-title", `${i + 1}. ${t.title_ka}`),
        h("span.chip", t.name_en),
        progressLine(st.topics[t.id]))))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

// ============================================================== one topic
export async function enGrammarTopicView(root, { params }) {
  const t = await call("en_grammar_topic", params.id);
  const p = t.progress;
  append(root, [
    h("div.page-head",
      h("a.btn.btn-ghost.btn-sm", { href: "#/en/grammar" }, "← გრამატიკა"),
      h("h1", t.title_ka), h("p.lead", h("span.chip", t.name_en), " ", `${t.exercises} სავარჯიშო`,
        p.seen ? ` · ნასწავლი ${p.known} / ${p.total}` : "")),
    t.program_items_ka?.length ? h("section.panel.panel-quiet",
      h("div.panel-title", "პროგრამაში"), h("ul.ka-items", t.program_items_ka.map((i) => h("li", i)))) : null,
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "წესი"),
      h("ul.ka-items.en-rules", t.rules_ka.map((r) => h("li", r)))),
    t.examples?.length ? h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "მაგალითები"),
      h("ul.en-examples", t.examples.map((e) => h("li", h("span", { lang: "en" }, e.en), e.note_ka ? h("small", e.note_ka) : null)))) : null,
    t.mistakes?.length ? h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "ტიპური შეცდომები"),
      h("ul.en-mistakes", t.mistakes.map((m) => h("li",
        h("s.en-wrong", { lang: "en" }, m.wrong_en), h("span.en-arrow", "→"), h("b.en-right", { lang: "en" }, m.right_en),
        m.note_ka ? h("small", m.note_ka) : null)))) : null,
    h("div.result-actions", { style: "margin-top:16px" },
      h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ scope: "topic", id: t.id, count: 10 }) },
        icon("play"), "ივარჯიშე ამ საკითხზე"),
      p.seen > p.known ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "mistakes", id: t.id, count: 10 }) },
        "ამ საკითხის შეცდომები") : null,
      t.prev ? h("a.btn.btn-ghost", { href: `#/en/grammar/${t.prev}` }, "← წინა") : null,
      t.next ? h("a.btn.btn-ghost", { href: `#/en/grammar/${t.next}` }, "შემდეგი →") : null),
    h("p.ka-essay-ctx", t.note_ka),
  ]);
}

// ============================================================== player
export async function enPracticeSessionView(root, { params, onProfileChanged }) {
  const sid = Number(params.id);
  let st = await call("en_practice_state", sid);
  const head = h("div.ka-player-head");
  const body = h("div.ka-player");
  append(root, [head, body]);
  const K = KINDS[st.kind] || KINDS.grammar;

  const render = () => {
    if (st.finished) return renderSummary();
    const q = st.exercise;
    head.replaceChildren(h("div.player-meta",
      h("a.btn.btn-ghost.btn-sm", { href: "#" + K.base }, K.back),
      h("span.chip", K.en ? q.topic_name_en : q.topic_title_ka),
      h("span.player-count", `${st.index + 1} / ${st.total}`),
      h("button.btn.btn-ghost.btn-sm", { type: "button", onclick: stop }, "დასრულება")));
    const choices = h("div.exam-choices.ka-choices", { role: "radiogroup", "aria-label": "პასუხები" },
      q.options.map((opt, i) => h("button.exam-choice", { type: "button", role: "radio", "aria-checked": "false",
        dataset: { index: String(i) }, onclick: () => answer(i) }, h("b", LETTERS[i]),
        h("span", q.kind === "en_ka" || !K.en ? {} : { lang: "en" }, K.math ? richText(opt) : opt))));
    const resultBox = h("div");
    body.replaceChildren(h("section.panel.ka-question",
      q.q_ka ? h(K.en ? "p.en-q-ka" : "p.problem-text.ka-q.hi-q", K.math ? richText(q.q_ka) : q.q_ka) : null,
      q.q_en ? h("p.problem-text.ka-q.en-q", { lang: "en" }, q.q_en) : null,
      q.context_en ? h("p.en-context", { lang: "en" }, q.context_en) : null,
      q.figure ? h("div.geo-figure", { role: "img", "aria-label": "დიაგრამა" }, svgNode(q.figure)) : null,
      choices, resultBox));
    if (st.answered) showResult(st.answered, false);

    function showResult(res, fresh) {
      for (const b of choices.children) {
        const i = Number(b.dataset.index);
        b.disabled = true;
        b.setAttribute("aria-checked", String(i === res.chosen));
        b.classList.toggle("is-right", i === res.correct_index);
        b.classList.toggle("is-wrong", i === res.chosen && !res.correct);
      }
      const isLast = st.index + 1 >= st.total;
      resultBox.replaceChildren(h("section.result" + (res.correct ? ".is-right" : ".is-wrong"),
        h("div.verdict", icon(res.correct ? "check" : "x"),
          h("div", h("b", res.message_ka), res.xp ? h("span.chip.xp-chip", { style: "margin-left:8px" }, `+${res.xp} XP`) : null,
            h("div.verdict-sub", K.math ? richText(res.explain_ka) : res.explain_ka))),
        h("div.result-actions",
          h("button.btn.btn-primary.next-btn", { type: "button", onclick: next }, isLast ? "შედეგების ნახვა" : "შემდეგი", icon("arrow")),
          h("a.btn", { href: "#" + res.topic_route }, K.rule || "წესი"))));
      resultBox.querySelector(".next-btn").focus();
      if (!fresh) return;
      play(res.correct ? "correct" : "wrong");
      if (res.level?.leveled_up) celebrate(`ახალი დონე: ${res.level.level}!`, "ასე გააგრძელე", "level");
      onProfileChanged?.();
    }

    async function answer(i) {
      if (st.answered) return;
      for (const b of choices.children) b.disabled = true;
      try {
        const res = await call("en_practice_answer", sid, i);
        st.answered = res;
        showResult(res, true);
      } catch (err) {
        toast(err.messageKa || "პასუხი ვერ შეინახა.", 4000);
        for (const b of choices.children) b.disabled = false;
      }
    }
  };

  const keys = (e) => {
    if (!root.isConnected) { document.removeEventListener("keydown", keys); return; }
    if (st.finished || e.target.closest?.("input, textarea") || e.ctrlKey || e.altKey || e.metaKey) return;
    const n = ["1", "2", "3", "4", "5"].indexOf(e.key);
    if (n >= 0 && !st.answered) { body.querySelectorAll(".exam-choice")[n]?.click(); e.preventDefault(); }
  };
  document.addEventListener("keydown", keys);

  async function next() { st = await call("en_practice_next", sid); render(); }
  async function stop() { st = await call("en_practice_stop", sid); render(); }

  function renderSummary() {
    const s = st.summary;
    head.replaceChildren(h("div.player-meta", h("a.btn.btn-ghost.btn-sm", { href: "#" + K.base }, K.back),
      h("span.player-count", "დასრულდა")));
    const again = () => startPractice({ ...s.config }, st.kind);
    body.replaceChildren(h("section.panel.summary",
      h("h1", "ვარჯიშის შედეგი"),
      h("div.summary-stats",
        h("div.summary-stat", h("b", `${s.correct} / ${s.answered}`), h("span", "სწორი პასუხი")),
        h("div.summary-stat", h("b", `${s.answered ? Math.round((s.correct / s.answered) * 100) : 0}%`), h("span", "სიზუსტე")),
        h("div.summary-stat", h("b", `+${s.xp}`), h("span", "XP"))),
      h("p.summary-advice", s.advice_ka),
      s.review_topics.length ? [h("div.panel-title", K.review || "გაიმეორე წესები"),
        h("div.ka-works", s.review_topics.map((t) => h("a.ka-work", { href: "#" + t.route },
          h("span.ka-work-title", t.title_ka), h("span.chip.is-warn", `${t.wrong} შეცდომა`))))] : null,
      h("div.result-actions",
        h("button.btn.btn-primary", { type: "button", onclick: again }, icon("play"), "კიდევ ვარჯიში"),
        h("button.btn", { type: "button", onclick: () => startPractice({ scope: "mistakes", count: 10 }, st.kind) }, "ჩემი შეცდომები"))));
  }

  render();
}
