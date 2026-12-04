// English tasks 5 and 6 (Phase 25 = English stage e5): grammar cloze (12 gaps, A–D) and dialogue completion
// (6 gaps, sentences A–H, two extra). #/en/use — list; #/en/use/:id — one text or dialogue, checked at once.
// Material comes from content/english/use_of_english.json (written for the app).

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";

const ABCD = ["A", "B", "C", "D"];
const INFO = {
  cloze: ["მე-5 დავალება: გრამატიკული ტექსტი", "ტექსტის 12 გამოტოვებულ ადგილას ოთხი ვარიანტიდან (A–D) აირჩიე სწორი დამხმარე სიტყვა — არტიკლი, წინდებული, კავშირი, ზმნის ფორმა, ფრაზული ზმნის ნაწილაკი."],
  dialogue: ["მე-6 დავალება: დიალოგის შევსება", "დიალოგის 6 გამოტოვებულ ადგილას ჩასვი წინადადებები 8-დან (A–H). თითო წინადადება ერთხელ გამოიყენება, ორი ზედმეტია."],
};

function card(t) {
  return h("a.pick.en-topic", { href: `#/en/use/${t.id}`, dataset: { item: t.id } },
    h("span.pick-title", { lang: "en" }, t.title_en),
    h("span.chip", t.topic_ka),
    h("span.pick-sub", t.best == null ? `${t.gaps} გამოტოვება` : `საუკეთესო: ${t.best} / ${t.gaps} · ${t.attempts}-ჯერ`));
}

export async function enUseListView(root) {
  const o = await call("en_use_list");
  append(root, [
    h("div.page-head", h("h1", "გრამატიკული ტექსტი და დიალოგი"),
      h("p.lead", `გამოცდის მე-5 და მე-6 დავალებების ფორმატი: ${o.items.filter((x) => x.kind === "cloze").length} ტექსტი და `
        + `${o.items.filter((x) => x.kind === "dialogue").length} დიალოგი. უშეცდომოდ შესრულებული: ${o.done} / ${o.items.length}.`)),
    ["cloze", "dialogue"].map((kind) => h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", INFO[kind][0]),
      h("p.ka-essay-ctx", INFO[kind][1]),
      h("div.en-topics", o.items.filter((x) => x.kind === kind).map(card)))),
    h("div.notice", { style: "margin-top:16px" }, h("div", h("strong", "რჩევა: "),
      "მე-5 დავალებაში ჯერ მთელი წინადადება წაიკითხე — ხშირად სწორ ვარიანტს გამოტოვების შემდეგი სიტყვა გვიჩვენებს ",
      "(wait for, such as, the same as). მე-6 დავალებაში ყურადღება მიაქციე, რას პასუხობს მეორე ადამიანი.")),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

// "text {1} more" parts → paragraphs of strings and gap elements (punctuation after a gap stays with it).
export function paragraphs(parts, makeGap) {
  const out = [];
  let current = [];
  for (let part of parts) {
    if (typeof part === "number") { current.push(makeGap(part)); continue; }
    const last = current[current.length - 1];
    const punct = /^[.,:;!?)]+/.exec(part);
    if (punct && last instanceof Element) { last.append(punct[0]); part = part.slice(punct[0].length); }
    part.split(/\n\s*\n/).forEach((chunk, i) => {
      if (i > 0) { out.push(current); current = []; }
      chunk.split("\n").forEach((line, j) => { if (j > 0) current.push(h("br")); if (line) current.push(line); });
    });
  }
  out.push(current);
  return out.filter((p) => p.length);
}

export async function enUseView(root, { params, onProfileChanged, router }) {
  const t = await call("en_use_item", params.id);
  const started = Date.now();
  const cloze = t.kind === "cloze";
  const chosen = {};
  const selects = {};
  let result = null;

  const count = h("span.chip", `0 / ${cloze ? t.gaps.length : t.gaps}`);
  const refresh = () => {
    const used = new Set(Object.values(chosen).filter((v) => v !== null && v !== undefined));
    if (!cloze) {
      for (const el of bank.children) el.classList.toggle("is-used", used.has(el.dataset.letter));
      for (const [n, sel] of Object.entries(selects)) {
        for (const opt of sel.options) opt.disabled = opt.value !== "" && used.has(opt.value) && chosen[n] !== opt.value;
      }
    }
    count.textContent = `${Object.values(chosen).filter((v) => v !== null && v !== undefined).length} / ${cloze ? t.gaps.length : t.gaps}`;
  };

  const gapSelect = (n, options) => {
    const sel = h("select.en-gap", { "aria-label": `გამოტოვება ${n}`, dataset: { gap: String(n) },
      onchange: () => { chosen[n] = sel.value === "" ? null : cloze ? Number(sel.value) : sel.value; refresh(); } },
      h("option", { value: "" }, `(${n}) —`), options);
    selects[n] = sel;
    return h("span.en-gap-wrap", h("small", String(n)), sel);
  };

  let body;
  let bank = h("div");
  if (cloze) {
    const gapOpts = Object.fromEntries(t.gaps.map((g) => [g.n, g.options]));
    body = h("section.panel.en-task4-text", { lang: "en" },
      paragraphs(t.parts, (n) => gapSelect(n, gapOpts[n].map((o, k) => h("option", { value: String(k) }, `${ABCD[k]}. ${o}`))))
        .map((p) => h("p", p)));
  } else {
    bank = h("div.en-bank.en-sentences", t.sentences.map((s) => h("div.en-bank-word", { dataset: { letter: s.letter } },
      h("b", s.letter), h("span", { lang: "en" }, s.text))));
    body = h("section.panel.en-dialogue", { lang: "en" },
      h("p.ka-essay-ctx", { lang: "ka" }, t.situation_ka),
      t.lines.map((l) => h("div.en-line" + ("gap" in l ? ".is-gap" : ""),
        h("b.en-who", l.who + ":"),
        "gap" in l ? gapSelect(l.gap, t.sentences.map((s) => h("option", { value: s.letter }, s.letter))) : h("span", l.text))));
  }

  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const resultBox = h("div");
  const [title, rule] = INFO[t.kind];
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/en/use" }, "← მე-5 და მე-6 დავალებები"),
      h("h1", { lang: "en" }, t.title_en),
      h("p.lead", `${title}. ${rule}`, t.best != null ? ` საუკეთესო შედეგი: ${t.best} / ${cloze ? t.gaps.length : t.gaps}.` : "")),
    cloze
      ? h("div", body, h("div.setup-start", { style: "margin-top:16px" }, submitBtn, count))
      : h("div.en-task4", body, h("aside.panel.en-task4-side.en-dialogue-side",
        h("div.panel-title", "წინადადებები"), bank,
        h("div.setup-start", { style: "margin-top:16px" }, submitBtn, count))),
    resultBox,
    h("p.ka-essay-ctx", t.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      result = await call("en_use_submit", t.id, chosen, Date.now() - started);
    } catch (err) {
      toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000);
      submitBtn.disabled = false;
      return;
    }
    for (const g of result.gaps) {
      const sel = selects[g.n];
      sel.disabled = true;
      sel.parentElement.classList.add(g.correct ? "is-right" : "is-wrong");
      if (!g.correct) sel.parentElement.append(h("b.en-gap-answer", cloze ? g.answer_text : g.answer));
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
      h("ol.en-explain", result.gaps.map((g) => h("li", { class: g.correct ? "is-right" : "is-wrong" }, [
        h("b", { lang: "en" }, cloze ? g.answer_text : `${g.answer}. ${g.answer_text}`),
        g.correct ? null : h("span.en-chosen", g.chosen === null || g.chosen === undefined ? " (ცარიელი)"
          : ` (შენ: ${cloze ? `${ABCD[g.chosen]}. ${t.gaps[g.n - 1].options[g.chosen]}` : g.chosen})`),
        " — ", g.explain_ka,
        cloze && !g.correct ? [" ", h("a", { href: `#/en/grammar/${g.topic}` }, "წესი")] : null,
      ].flat().filter(Boolean)))),
      result.extra ? h("p.ka-essay-ctx", `ზედმეტი წინადადებები: ${result.extra.join(", ")}`) : null));
    resultBox.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
