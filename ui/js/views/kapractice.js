// Georgian literature practice (Phase 15): setup (#/ka/practice) and the question player (#/ka/practice/:id).

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";

const COUNTS = [5, 10, 15, 20];
const LETTERS = ["ა", "ბ", "გ", "დ"];
const LAST_KEY = "mathos.kapractice.last";

function remember(cfg) { try { sessionStorage.setItem(LAST_KEY, JSON.stringify(cfg)); } catch { /* optional */ } }
function recall() { try { return JSON.parse(sessionStorage.getItem(LAST_KEY) || "null"); } catch { return null; } }
const pct = (known, total) => (total ? Math.round((known / total) * 100) : 0);

// ============================================================== setup
const LANG_SCOPES = ["language", "lang_section", "lang_topic"];

export async function kaPracticeSetupView(root, { query, router, area = "lit" }) {
  const opts = await call("ka_practice_options");
  const stats = opts.stats;
  const isLang = area === "lang";
  const saved = recall() || {};
  const last = isLang === LANG_SCOPES.includes(saved.scope) || (isLang && saved.scope === "mistakes") ? saved : {};
  const state = isLang ? {
    scope: query.topic ? "lang_topic" : query.section ? "lang_section" : query.scope || last.scope || "language",
    id: query.topic || query.section || last.id || null,
    count: last.count || 10,
  } : {
    scope: query.work ? "work" : query.author ? "author" : query.scope || last.scope || "all",
    id: query.work || query.author || query.topic || last.id || null,
    count: last.count || 10,
  };
  const allLangTopics = opts.lang_sections.flatMap((sec) => sec.topics);
  if (state.scope === "lang_section" && !opts.lang_sections.some((x) => x.id === state.id)) state.id = opts.lang_sections[0].id;
  if (state.scope === "lang_topic" && !allLangTopics.some((x) => x.id === state.id)) state.id = allLangTopics[0].id;
  if (state.scope === "work" && !opts.works.some((w) => w.id === state.id)) state.id = opts.works[0].id;
  if (state.scope === "author" && !opts.authors.some((a) => a.id === state.id)) state.id = opts.authors[0].id;
  if (state.scope === "topic" && !opts.topics.some((t) => t.topic === state.id)) state.id = opts.topics[0].topic;

  const scopeTabs = h("div.segmented", { role: "tablist", "aria-label": "რა ივარჯიშო" });
  const scopeBody = h("div.setup-scope");
  const countSeg = h("div.segmented", { "aria-label": "კითხვების რაოდენობა" });
  const startBtn = h("button.btn.btn-primary.btn-lg", { type: "button" }, icon("play"), "ვარჯიშის დაწყება");
  const note = h("p.setup-note");

  const seg = (container, items, current, onPick) => container.replaceChildren(...items.map(([value, label]) =>
    h("button.seg", { type: "button", "aria-pressed": String(value === current), onclick: () => onPick(value) }, label)));
  const workStat = (id) => stats.works[id] || { total: 0, known: 0, seen: 0 };

  const litMistakes = stats.mistakes - stats.lang_mistakes;
  const langStat = (map, id) => map[id] || { total: 0, known: 0, seen: 0 };
  const renderLang = () => {
    seg(scopeTabs, [["language", "ყველა საკითხი"], ["lang_section", "ნაწილი"], ["lang_topic", "საკითხი"],
      ["mistakes", `ჩემი შეცდომები · ${stats.lang_mistakes}`]], state.scope, (v) => {
      state.scope = v;
      state.id = v === "lang_section" ? opts.lang_sections[0].id : v === "lang_topic"
        ? (allLangTopics.some((x) => x.id === state.id) ? state.id : allLangTopics[0].id) : null;
      renderLang();
    });
    const pick = (id, title, s, onclick) => h("button.pick", { type: "button", "aria-pressed": String(id === state.id), onclick },
      h("span.pick-title", title), h("span.pick-sub", s.seen ? [meter(s.known / s.total), ` ${pct(s.known, s.total)}%`] : `${s.total} სავარჯიშო`));
    let body;
    if (state.scope === "lang_section") {
      body = h("div.pick-grid", opts.lang_sections.map((sec) =>
        pick(sec.id, sec.name_ka, langStat(stats.lang_sections, sec.id), () => { state.id = sec.id; renderLang(); })));
    } else if (state.scope === "lang_topic") {
      body = opts.lang_sections.map((sec) => [h("div.panel-title", { style: "margin-top:12px" }, sec.name_ka),
        h("div.pick-grid", sec.topics.map((t) => pick(t.id, t.title_ka, langStat(stats.lang_topics, t.id),
          () => { state.id = t.id; renderLang(); })))]);
    } else {
      body = h("p.setup-note", state.scope === "mistakes"
        ? (stats.lang_mistakes ? "ენის სავარჯიშოები, რომლებსაც ბოლოს არასწორად უპასუხე. სწორი პასუხი შეცდომას გამოასწორებს."
          : "ენის სავარჯიშოებში შეცდომები არ გაქვს — ჯერ ივარჯიშე.")
        : "სავარჯიშოები ენის ყველა საკითხზე: ლექსიკოლოგია, სტილისტიკა, მორფოლოგია, სინტაქსი, პუნქტუაცია.");
    }
    scopeBody.replaceChildren(...[body].flat(2));
    seg(countSeg, COUNTS.map((c) => [c, String(c)]), state.count, (v) => { state.count = v; renderLang(); });
    note.textContent = "ყოველ სავარჯიშოს 2–4 პასუხი აქვს, სწორია ერთი. პასუხის შემდეგ ნახავ წესს და ახსნას.";
  };

  const render = () => {
    if (isLang) return renderLang();
    seg(scopeTabs, [["all", "შერეული"], ["author", "ავტორი"], ["work", "ნაწარმოები"], ["topic", "თემა"],
      ["new", "ახალი კითხვები"], ["mistakes", `ჩემი შეცდომები · ${litMistakes}`]], state.scope, (v) => {
      state.scope = v;
      state.id = v === "work" ? (opts.works.some((w) => w.id === state.id) ? state.id : opts.works[0].id)
        : v === "author" ? (opts.authors.some((a) => a.id === state.id) ? state.id : opts.authors[0].id)
          : v === "topic" ? (opts.topics.some((t) => t.topic === state.id) ? state.id : opts.topics[0].topic) : null;
      render();
    });
    const pick = (id, title, sub, onclick) => h("button.pick", { type: "button", "aria-pressed": String(id === state.id), onclick },
      h("span.pick-title", title), h("span.pick-sub", sub));
    let body;
    if (state.scope === "work") {
      body = h("div.pick-grid.ka-pick-works", opts.works.map((w) => {
        const s = workStat(w.id);
        return pick(w.id, `„${w.title_ka}“`, s.seen ? [meter(s.known / s.total), ` ${pct(s.known, s.total)}%`] : `${s.total} კითხვა`,
          () => { state.id = w.id; render(); });
      }));
    } else if (state.scope === "author") {
      body = h("div.pick-grid", opts.authors.map((a) => {
        const ws = opts.works.filter((w) => w.author_id === a.id).map((w) => workStat(w.id));
        const total = ws.reduce((n, s) => n + s.total, 0), known = ws.reduce((n, s) => n + s.known, 0);
        return pick(a.id, a.name_ka, known ? [meter(known / total), ` ${pct(known, total)}%`] : `${ws.length} ნაწარმოები`,
          () => { state.id = a.id; render(); });
      }));
    } else if (state.scope === "topic") {
      body = h("div.pick-grid", opts.topics.map((t) => {
        const s = stats.topics.find((x) => x.topic === t.topic) || { total: 0, known: 0 };
        return pick(t.topic, t.name_ka, s.known ? [meter(s.known / s.total), ` ${pct(s.known, s.total)}%`] : `${s.total} კითხვა`,
          () => { state.id = t.topic; render(); });
      }));
    } else {
      body = h("p.setup-note", {
        all: "კითხვები მთელი პროგრამიდან — უცნობი და შეცდომით ნაპასუხები კითხვები უფრო ხშირად შეგხვდება.",
        new: "მხოლოდ ის კითხვები, რომლებიც ჯერ არ შეგხვედრია.",
        mistakes: litMistakes ? "კითხვები, რომლებსაც ბოლოს არასწორად უპასუხე. სწორი პასუხი შეცდომას გამოასწორებს."
          : "შეცდომები არ გაქვს — ჯერ ივარჯიშე სხვა რეჟიმში.",
      }[state.scope]);
    }
    scopeBody.replaceChildren(body);
    seg(countSeg, COUNTS.map((c) => [c, String(c)]), state.count, (v) => { state.count = v; render(); });
    note.textContent = "ყოველ კითხვას ოთხი პასუხი აქვს, სწორია ერთი. ითვლება პირველი პასუხი; სწორ პასუხზე იღებ XP-ს.";
  };

  startBtn.addEventListener("click", async () => {
    startBtn.disabled = true;
    try {
      const part = isLang ? "language" : "literature";
      const cfg = { scope: state.scope, id: ["mistakes", "new"].includes(state.scope) ? part : state.id, count: state.count };
      const st = await call("ka_practice_start", cfg);
      remember(cfg);
      router.go(`${isLang ? "/ka/language-practice" : "/ka/practice"}/${st.session_id}`);
    } catch (err) {
      toast(err.messageKa || "ვარჯიში ვერ დაიწყო.", 4000);
      startBtn.disabled = false;
    }
  });

  render();
  const part = isLang ? stats.language : stats.literature;
  append(root, [
    isLang
      ? h("div.page-head", h("h1", "ენის სავარჯიშოები"),
        h("p.lead", "სავარჯიშოები საგამოცდო პროგრამის ენის 39 საკითხზე. წესები ნახე გვერდზე „ქართული ენა“."))
      : h("div.page-head", h("h1", "ლიტერატურის ტესტები"),
        h("p.lead", "კითხვები პროგრამის 66 ნაწარმოებზე: სიუჟეტი, პერსონაჟები, თემა და იდეა, მხატვრული ხერხები, ციტატები, ავტორები, ტერმინები.")),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${part.known} / ${part.total}`), h("span", isLang ? "ნასწავლი სავარჯიშო" : "ნასწავლი კითხვა")),
      h("div.summary-stat", h("b", String(part.seen)), h("span", "ნანახი")),
      h("div.summary-stat", h("b", String(isLang ? stats.lang_mistakes : litMistakes)), h("span", "გასასწორებელი")),
      h("div.summary-stat", h("b", `${stats.today.correct} / ${stats.today.answered}`), h("span", "დღეს სწორი"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "რა ივარჯიშო"), scopeTabs, scopeBody,
      h("div.panel-title", { style: "margin-top:20px" }, "კითხვების რაოდენობა"), countSeg,
      h("div.setup-start", { style: "margin-top:20px" }, startBtn, note)),
  ]);
}

// ============================================================== player
export async function kaPracticeSessionView(root, { params, onProfileChanged, area = "lit" }) {
  const sid = Number(params.id);
  const home = area === "lang" ? "#/ka/language-practice" : "#/ka/practice";
  const homeLabel = area === "lang" ? "← სავარჯიშოები" : "← ტესტები";
  let st = await call("ka_practice_state", sid);
  const head = h("div.ka-player-head");
  const body = h("div.ka-player");
  append(root, [head, body]);

  const render = () => {
    if (st.finished) return renderSummary();
    const q = st.question;
    head.replaceChildren(h("div.player-meta",
      h("a.btn.btn-ghost.btn-sm", { href: home }, homeLabel),
      h("span.chip", q.lang_title_ka || q.topic_ka),
      q.work_title_ka && q.family !== "quote" && q.family !== "author" && q.family !== "char"
        ? h("span.chip.is-amber", `„${q.work_title_ka}“`) : null,
      h("span.player-count", `${st.index + 1} / ${st.total}`),
      h("button.btn.btn-ghost.btn-sm", { type: "button", onclick: stop }, "დასრულება")));

    const choices = h("div.exam-choices.ka-choices", { role: "radiogroup", "aria-label": "პასუხები" },
      q.options.map((opt, i) => h("button.exam-choice", { type: "button", role: "radio", "aria-checked": "false",
        dataset: { index: String(i) }, onclick: () => answer(i) }, h("b", LETTERS[i]), h("span", opt))));
    const resultBox = h("div");
    body.replaceChildren(h("section.panel.ka-question",
      h("p.problem-text.ka-q", q.q_ka),
      q.quote_ka ? h("blockquote.ka-quote", h("p.ka-verse", q.quote_ka)) : null,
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
            h("div.verdict-sub", res.explain_ka))),
        h("div.result-actions",
          h("button.btn.btn-primary.next-btn", { type: "button", onclick: next }, isLast ? "შედეგების ნახვა" : "შემდეგი კითხვა", icon("arrow")),
          res.work_route ? h("a.btn", { href: "#" + res.work_route }, "ნაწარმოების ბარათი") : null,
          res.lang_route ? h("a.btn", { href: "#" + res.lang_route }, "წესი") : null)));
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
        const res = await call("ka_practice_answer", sid, i);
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
    const n = ["1", "2", "3", "4"].indexOf(e.key);
    if (n >= 0 && !st.answered) { body.querySelectorAll(".exam-choice")[n]?.click(); e.preventDefault(); }
  };
  document.addEventListener("keydown", keys);

  async function next() { st = await call("ka_practice_next", sid); render(); }
  async function stop() { st = await call("ka_practice_stop", sid); render(); }

  function renderSummary() {
    const s = st.summary;
    head.replaceChildren(h("div.player-meta", h("a.btn.btn-ghost.btn-sm", { href: home }, homeLabel),
      h("span.player-count", "დასრულდა")));
    const mistakesHref = area === "lang" ? "/ka/language-practice?scope=mistakes" : "/ka/practice?scope=mistakes";
    const again = s.config.scope === "mistakes" ? mistakesHref
      : s.config.scope === "work" ? `/ka/practice?work=${s.config.id}`
        : s.config.scope === "lang_topic" ? `/ka/language-practice?topic=${s.config.id}`
          : s.config.scope === "lang_section" ? `/ka/language-practice?section=${s.config.id}`
            : s.config.scope === "language" ? "/ka/language-practice" : "/ka/practice";
    body.replaceChildren(h("section.panel.summary",
      h("h1", "ვარჯიშის შედეგი"),
      h("div.summary-stats",
        h("div.summary-stat", h("b", `${s.correct} / ${s.answered}`), h("span", "სწორი პასუხი")),
        h("div.summary-stat", h("b", `${s.answered ? Math.round((s.correct / s.answered) * 100) : 0}%`), h("span", "სიზუსტე")),
        h("div.summary-stat", h("b", `+${s.xp}`), h("span", "XP"))),
      h("p.summary-advice", s.advice_ka),
      s.review_lang?.length ? [h("div.panel-title", "გაიმეორე წესები"),
        h("div.ka-works", s.review_lang.map((t) => h("a.ka-work", { href: `#/ka/language/${t.id}` },
          h("span.ka-work-title", t.title_ka), h("span.chip.is-warn", `${t.wrong} შეცდომა`))))] : null,
      s.review_works.length ? [h("div.panel-title", "გადახედე ბარათებს"),
        h("div.ka-works", s.review_works.map((w) => h("a.ka-work", { href: `#/ka/work/${w.id}` },
          h("span.ka-work-title", `„${w.title_ka}“`), h("span.chip.is-warn", `${w.wrong} შეცდომა`))))] : null,
      h("div.result-actions",
        h("a.btn.btn-primary", { href: "#" + again }, icon("play"), "კიდევ ვარჯიში"),
        h("a.btn", { href: "#" + mistakesHref }, "ჩემი შეცდომები"))));
  }

  render();
}
