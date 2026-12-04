// English vocabulary (Phase 23 = English stage e3): themes and practice (#/en/vocabulary), a theme's word list
// or the word families (#/en/vocabulary/:id) and task-4 texts (#/en/vocabulary/texts/:id).
// Words, translations, exercises and texts come from content/english/vocabulary.json and vocab_texts.json.

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";
import { progressLine, startPractice } from "./engrammar.js";

const COUNTS = [5, 10, 15, 20];
const POS_KA = { n: "არს.", v: "ზმნა", adj: "ზედს.", adv: "ზმნიზ." };

function segmented(label, items, current, onPick) {
  const seg = h("div.segmented", { role: "group", "aria-label": label },
    items.map(([id, text]) => h("button.seg", { type: "button", "aria-pressed": String(id === current), dataset: { value: String(id) },
      onclick: (e) => { onPick(id); for (const b of seg.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); } }, text)));
  return seg;
}

function textCard(t) {
  return h("a.pick.en-topic", { href: `#/en/vocabulary/texts/${t.id}`, dataset: { text: t.id } },
    h("span.pick-title", { lang: "en" }, t.title_en),
    h("span.chip", t.topic_ka),
    h("span.pick-sub", t.best == null ? `${t.gaps} გამოტოვება` : `საუკეთესო: ${t.best} / ${t.gaps} · ${t.attempts}-ჯერ`));
}

// ============================================================== overview
export async function enVocabView(root, { query }) {
  const o = await call("en_vocab_overview");
  const st = o.stats;
  const cfg = { scope: query.scope === "mistakes" ? "mistakes" : "all", dir: null, count: 10 };
  append(root, [
    h("div.page-head", h("h1", "ლექსიკა"),
      h("p.lead", `${o.themes.length} თემა, ${o.themes.reduce((n, t) => n + t.words, 0)} სიტყვა (B1), ${o.families} სიტყვის ოჯახი `
        + `სიტყვათწარმოებისთვის და გამოცდის მე-4 დავალების ტიპის ${o.texts.texts.length} ტექსტი.`)),
    h("div.ka-practice-stats",
      h("div.summary-stat", h("b", `${st.known} / ${st.exercises}`), h("span", "ნასწავლი სავარჯიშო")),
      h("div.summary-stat", h("b", String(st.seen)), h("span", "ნანახი")),
      h("div.summary-stat", h("b", String(st.mistakes)), h("span", "გასასწორებელი")),
      h("div.summary-stat", h("b", `${o.texts.done} / ${o.texts.texts.length}`), h("span", "ტექსტი უშეცდომოდ"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "მე-4 დავალება: სიტყვების ჩასმა ტექსტში"),
      h("p.ka-essay-ctx", "12 გამოტოვება, 14 სიტყვა (A–N): თითო სიტყვა ერთხელ გამოიყენება, ორი ზედმეტია — როგორც გამოცდაზე."),
      h("div.en-topics", o.texts.texts.map(textCard))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "შერეული ვარჯიში"),
      segmented("რა ივარჯიშო", [["all", "ყველა"], ["new", "ჯერ უნახავი"], ["mistakes", `ჩემი შეცდომები (${st.mistakes})`]], cfg.scope,
        (v) => { cfg.scope = v; }),
      h("div.panel-title", { style: "margin-top:16px" }, "სავარჯიშოს ტიპი"),
      segmented("სავარჯიშოს ტიპი", [[null, "ყველა"], ["en_ka", "EN → KA"], ["ka_en", "KA → EN"], ["wf", "სიტყვის ფორმა"]], cfg.dir,
        (v) => { cfg.dir = v; }),
      h("div.panel-title", { style: "margin-top:16px" }, "რაოდენობა"),
      segmented("რაოდენობა", COUNTS.map((n) => [n, String(n)]), cfg.count, (v) => { cfg.count = v; }),
      h("div.setup-start", { style: "margin-top:16px" },
        h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ ...cfg }, "vocab") }, icon("play"), "დაწყება"))),
    h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", "თემები"),
      h("div.en-topics",
        o.themes.map((t) => h("a.pick.en-topic", { href: `#/en/vocabulary/${t.id}`, dataset: { theme: t.id } },
          h("span.pick-title", t.title_ka), h("span.chip", t.title_en), progressLine(st.topics[`v-${t.id}`]))),
        h("a.pick.en-topic", { href: "#/en/vocabulary/families", dataset: { theme: "families" } },
          h("span.pick-title", "სიტყვათწარმოება: სიტყვის ფორმები"), h("span.chip", "Word formation"),
          progressLine(st.topics["v-families"])))),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

// ============================================================== theme / families
export async function enVocabThemeView(root, { params }) {
  const t = await call("en_vocab_theme", params.id);
  const p = t.progress;
  const topic = `v-${t.id}`;
  const back = h("a.btn.btn-ghost.btn-sm", { href: "#/en/vocabulary" }, "← ლექსიკა");
  if (t.id === "families") {
    append(root, [
      h("div.page-head", back, h("h1", "სიტყვათწარმოება: სიტყვის ფორმები"),
        h("p.lead", "ერთი ფუძის არსებითი, ზმნა, ზედსართავი და ზმნიზედა. ვარჯიშში წინადადებას სწორი ფორმა უნდა შეურჩიო — "
          + "წესები (სუფიქსები და პრეფიქსები) გრამატიკის „სიტყვათწარმოების“ საკითხშია.")),
      h("div.result-actions",
        h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ scope: "topic", id: topic, count: 10 }, "vocab") },
          icon("play"), "ივარჯიშე"),
        p.seen > p.known ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "mistakes", id: topic, count: 10 }, "vocab") },
          "შეცდომები") : null,
        h("a.btn.btn-ghost", { href: "#/en/grammar/word-formation" }, "წესი")),
      h("div.en-families", { style: "margin-top:16px" }, t.families.map((f) => h("section.panel.en-family",
        h("div.panel-title", { lang: "en" }, f.key.toUpperCase()),
        h("table.en-words", h("tbody", f.forms.map((x) => h("tr",
          h("td", h("b", { lang: "en" }, x.en)), h("td.en-pos", POS_KA[x.pos]), h("td", x.ka)))))))),
      h("p.ka-essay-ctx", t.note_ka),
    ]);
    return;
  }
  append(root, [
    h("div.page-head", back, h("h1", t.title_ka),
      h("p.lead", h("span.chip", t.title_en), ` ${t.words.length} სიტყვა`, p.seen ? ` · ნასწავლი ${p.known} / ${p.total}` : "")),
    h("div.result-actions",
      h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ scope: "topic", id: topic, count: 10 }, "vocab") },
        icon("play"), "ივარჯიშე"),
      h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: topic, dir: "en_ka", count: 10 }, "vocab") }, "EN → KA"),
      h("button.btn", { type: "button", onclick: () => startPractice({ scope: "topic", id: topic, dir: "ka_en", count: 10 }, "vocab") }, "KA → EN"),
      p.seen > p.known ? h("button.btn", { type: "button", onclick: () => startPractice({ scope: "mistakes", id: topic, count: 10 }, "vocab") },
        "შეცდომები") : null),
    h("section.panel", { style: "margin-top:16px" },
      h("table.en-words.en-words-full",
        h("thead", h("tr", h("th", "სიტყვა"), h("th", ""), h("th", "მნიშვნელობა"), h("th", "მაგალითი"))),
        h("tbody", t.words.map((w) => h("tr",
          h("td", h("b", { lang: "en" }, w.en)), h("td.en-pos", POS_KA[w.pos]), h("td", w.ka),
          h("td.en-ex", { lang: "en" }, w.ex_en)))))),
    h("div.result-actions", { style: "margin-top:16px" },
      t.prev ? h("a.btn.btn-ghost", { href: `#/en/vocabulary/${t.prev}` }, "← წინა") : null,
      t.next ? h("a.btn.btn-ghost", { href: `#/en/vocabulary/${t.next}` }, "შემდეგი →") : null),
    h("p.ka-essay-ctx", t.note_ka),
  ]);
}

// ============================================================== task 4 text
export async function enTask4View(root, { params, onProfileChanged, router }) {
  const t = await call("en_task4_text", params.id);
  const started = Date.now();
  const chosen = {};                 // gap number → word
  const selects = {};
  let result = null;

  const bank = h("div.en-bank", t.words.map((w) => h("span.en-bank-word", { dataset: { word: w.word } },
    h("b", w.letter), h("span", { lang: "en" }, w.word))));

  const refresh = () => {
    const used = new Set(Object.values(chosen).filter(Boolean));
    for (const el of bank.children) el.classList.toggle("is-used", used.has(el.dataset.word));
    for (const [n, sel] of Object.entries(selects)) {
      for (const opt of sel.options) opt.disabled = opt.value !== "" && used.has(opt.value) && chosen[n] !== opt.value;
    }
    filled.textContent = `${used.size} / ${t.gaps}`;
  };

  const gapSelect = (n) => {
    const sel = h("select.en-gap", { "aria-label": `გამოტოვება ${n}`, dataset: { gap: String(n) },
      onchange: () => { chosen[n] = sel.value || null; refresh(); } },
      h("option", { value: "" }, `(${n}) —`),
      t.words.map((w) => h("option", { value: w.word }, `${w.letter}. ${w.word}`)));
    selects[n] = sel;
    return h("span.en-gap-wrap", h("small", String(n)), sel);
  };

  const paragraphs = [];
  let current = [];
  for (let part of t.parts) {
    if (typeof part === "number") { current.push(gapSelect(part)); continue; }
    const last = current[current.length - 1];
    const punct = /^[.,:;!?)]+/.exec(part);
    if (punct && last instanceof Element) { last.append(punct[0]); part = part.slice(punct[0].length); }
    const chunks = part.split(/\n\s*\n/);
    chunks.forEach((c, i) => {
      if (i > 0) { paragraphs.push(current); current = []; }
      if (c) current.push(c);
    });
  }
  paragraphs.push(current);

  const filled = h("span.chip", `0 / ${t.gaps}`);
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const resultBox = h("div");
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/en/vocabulary" }, "← ლექსიკა"),
      h("h1", { lang: "en" }, t.title_en),
      h("p.lead", "ჩასვი ტექსტში 12 სიტყვა 14-დან. თითო სიტყვა ერთხელ გამოიყენება, ორი ზედმეტია.",
        t.best != null ? ` საუკეთესო შედეგი: ${t.best} / ${t.gaps}.` : "")),
    h("div.en-task4",
      h("section.panel.en-task4-text", { lang: "en" }, paragraphs.map((p) => h("p", p))),
      h("aside.panel.en-task4-side",
        h("div.panel-title", "სიტყვები"), bank,
        h("div.setup-start", { style: "margin-top:16px" }, submitBtn, filled))),
    resultBox,
    h("p.ka-essay-ctx", t.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      result = await call("en_task4_submit", t.id, chosen, Date.now() - started);
    } catch (err) {
      toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000);
      submitBtn.disabled = false;
      return;
    }
    for (const g of result.gaps) {
      const sel = selects[g.n];
      sel.disabled = true;
      sel.parentElement.classList.add(g.correct ? "is-right" : "is-wrong");
      if (!g.correct) sel.parentElement.append(h("b.en-gap-answer", g.answer));
    }
    play(result.score === result.total ? "correct" : "wrong");
    if (result.level?.leveled_up) celebrate(`ახალი დონე: ${result.level.level}!`, "ასე გააგრძელე", "level");
    onProfileChanged?.();
    submitBtn.disabled = false;
    submitBtn.replaceChildren(icon("repeat"), "თავიდან");
    submitBtn.onclick = () => router.resolve();
    resultBox.replaceChildren(h("section.panel.summary.en-task4-result", { style: "margin-top:16px" },
      h("div.summary-stats",
        h("div.summary-stat", h("b", `${result.score} / ${result.total}`), h("span", "ქულა")),
        h("div.summary-stat", h("b", `+${result.xp}`), h("span", "XP"))),
      h("p.summary-advice", result.advice_ka),
      h("div.panel-title", "ახსნები"),
      h("ol.en-explain", result.gaps.map((g) => h("li", { class: g.correct ? "is-right" : "is-wrong" },
        h("b", { lang: "en" }, g.answer), g.correct ? null : h("span.en-chosen", g.chosen ? ` (შენ: ${g.chosen})` : " (ცარიელი)"),
        " — ", g.explain_ka))),
      h("p.ka-essay-ctx", "ზედმეტი სიტყვები: ", h("span", { lang: "en" }, result.extra.join(", ")))));
    resultBox.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
