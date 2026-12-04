// English reading (Phase 24 = English stage e4): the exam's task 2 (paragraph matching) and task 3 (multiple
// choice). #/en/reading — list; #/en/reading/:id — a text with its eight questions, checked at once.
// Texts come from content/english/reading.json (written for the app).

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";

const MC_LETTERS = ["A", "B", "C", "D"];
const TASK_INFO = {
  matching: ["მე-2 დავალება: აბზაცების შესაბამისობა", "ტექსტი ექვსი აბზაცისგან (A–F) შედგება; თითო კითხვისთვის იპოვე აბზაცი, სადაც პასუხია. ზოგი აბზაცი ერთზე მეტ კითხვას შეესაბამება."],
  mc: ["მე-3 დავალება: არჩევითპასუხიანი კითხვები", "წაიკითხე ტექსტი და თითო კითხვაზე ოთხი პასუხიდან (A–D) აირჩიე სწორი."],
};

function card(t) {
  return h("a.pick.en-topic", { href: `#/en/reading/${t.id}`, dataset: { text: t.id } },
    h("span.pick-title", { lang: "en" }, t.title_en),
    h("span.chip", t.topic_ka),
    h("span.pick-sub", t.best == null ? `${t.questions} კითხვა` : `საუკეთესო: ${t.best} / ${t.questions} · ${t.attempts}-ჯერ`));
}

export async function enReadingListView(root) {
  const o = await call("en_reading_list");
  append(root, [
    h("div.page-head", h("h1", "კითხვა"),
      h("p.lead", `გამოცდის მე-2 და მე-3 დავალებების ფორმატის ${o.texts.length} ტექსტი, თითოში 8 კითხვა (თითო — 1 ქულა). `
        + `უშეცდომოდ შესრულებული: ${o.done} / ${o.texts.length}.`)),
    ["matching", "mc"].map((task) => h("section.panel", { style: "margin-top:16px" },
      h("div.panel-title", TASK_INFO[task][0]),
      h("p.ka-essay-ctx", TASK_INFO[task][1]),
      h("div.en-topics", o.texts.filter((t) => t.task === task).map(card)))),
    h("div.notice", { style: "margin-top:16px" }, h("div", h("strong", "რჩევა: "),
      "ჯერ კითხვები წაიკითხე, მერე — ტექსტი. პასუხი ტექსტში სხვა სიტყვებით წერია, ამიტომ მნიშვნელობა მოძებნე და არა ერთნაირი სიტყვები.")),
    h("p.ka-essay-ctx", o.note_ka),
  ]);
}

// Paragraph text with the evidence of checked questions highlighted.
function markedText(text, marks) {
  const hits = [];
  for (const m of marks) {
    const at = text.indexOf(m.evidence);
    if (at >= 0) hits.push({ at, end: at + m.evidence.length, ...m });
  }
  hits.sort((a, b) => a.at - b.at);
  const out = [];
  let pos = 0;
  for (const hit of hits) {
    if (hit.at < pos) continue;                         // overlapping evidence: keep the first
    out.push(text.slice(pos, hit.at));
    out.push(h("mark.en-evidence", { id: `ev-${hit.n}`, class: hit.correct ? "is-right" : "is-wrong" },
      h("sup", String(hit.n)), text.slice(hit.at, hit.end)));
    pos = hit.end;
  }
  out.push(text.slice(pos));
  return out;
}

export async function enReadingTextView(root, { params, onProfileChanged, router }) {
  const t = await call("en_reading_text", params.id);
  const started = Date.now();
  const answers = new Array(t.questions.length).fill(null);
  let result = null;
  const matching = t.task === "matching";

  const paraEls = t.paragraphs.map((p) => {
    const body = h("p", { lang: "en" }, p.text);
    const el = h("div.en-para", matching ? h("b.en-para-letter", p.letter) : null,
      h("div", matching && p.who ? h("div.en-para-who", p.who) : null, body));
    return { p, el, body };
  });

  const qEls = t.questions.map((q, i) => {
    const btns = (matching ? "ABCDEF".split("") : q.options).map((label, k) => {
      const value = matching ? label : k;
      return h("button.en-opt" + (matching ? ".en-opt-letter" : ""), { type: "button", "aria-pressed": "false",
        dataset: { value: String(value) },
        onclick: (e) => {
          if (result) return;
          answers[i] = value;
          for (const b of e.currentTarget.parentElement.children) b.setAttribute("aria-pressed", String(b === e.currentTarget));
          count.textContent = `${answers.filter((a) => a !== null).length} / ${answers.length}`;
        } }, matching ? label : [h("b", MC_LETTERS[k]), h("span", { lang: "en" }, label)]);
    });
    const res = h("div.en-q-result");
    const el = h("div.en-rq", { dataset: { n: String(q.n) } },
      h("div.en-rq-head", h("span.en-rq-n", String(q.n)), h("span", { lang: "en" }, q.q_en)),
      h("div" + (matching ? ".en-letters" : ".en-mc"), { role: "group", "aria-label": `კითხვა ${q.n}` }, btns), res);
    return { el, res, btns };
  });

  const count = h("span.chip", `0 / ${answers.length}`);
  const submitBtn = h("button.btn.btn-primary", { type: "button", onclick: submit }, icon("check"), "შემოწმება");
  const summary = h("div");
  const [title, rule] = TASK_INFO[t.task];
  append(root, [
    h("div.page-head", h("a.btn.btn-ghost.btn-sm", { href: "#/en/reading" }, "← კითხვა"),
      h("h1", { lang: "en" }, t.title_en),
      h("p.lead", `${title}. ${rule}`, t.best != null ? ` საუკეთესო შედეგი: ${t.best} / ${t.questions.length}.` : "")),
    summary,
    h("div.en-reading",
      h("section.panel.en-reading-text",
        t.intro_en ? h("p.en-intro", { lang: "en" }, t.intro_en) : null,
        paraEls.map((x) => x.el)),
      h("section.panel.en-reading-qs",
        matching ? h("p.en-q-intro", { lang: "en" }, t.q_intro) : null,
        qEls.map((x) => x.el),
        h("div.setup-start", { style: "margin-top:16px" }, submitBtn, count))),
    h("p.ka-essay-ctx", t.note_ka),
  ]);

  async function submit() {
    submitBtn.disabled = true;
    try {
      result = await call("en_reading_submit", t.id, answers, Date.now() - started);
    } catch (err) {
      toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000);
      submitBtn.disabled = false;
      return;
    }
    result.questions.forEach((r, i) => {
      const q = qEls[i];
      for (const b of q.btns) {
        const v = matching ? b.dataset.value : Number(b.dataset.value);
        b.disabled = true;
        b.classList.toggle("is-right", v === r.answer);
        b.classList.toggle("is-wrong", v === r.chosen && !r.correct);
      }
      q.el.classList.add(r.correct ? "is-right" : "is-wrong");
      q.res.replaceChildren(...[
        h("b", r.correct ? "სწორია. " : r.chosen === null ? "პასუხი არ აგირჩევია. " : "არასწორია. "),
        matching && !r.correct ? h("span", `სწორი: ${r.answer}. `) : null,
        r.explain_ka, " ",
        h("a.en-ev-link", { href: "#", onclick: (e) => { e.preventDefault(); document.getElementById(`ev-${r.n}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); } },
          "ტექსტში ნახვა")].filter(Boolean));
    });
    for (const x of paraEls) {
      const marks = result.questions.filter((r) => x.p.text.includes(r.evidence));
      x.body.replaceChildren(...markedText(x.p.text, marks));
    }
    play(result.score === result.total ? "correct" : "wrong");
    if (result.level?.leveled_up) celebrate(`ახალი დონე: ${result.level.level}!`, "ასე გააგრძელე", "level");
    onProfileChanged?.();
    submitBtn.disabled = false;
    submitBtn.replaceChildren(icon("repeat"), "თავიდან");
    submitBtn.onclick = () => router.resolve();
    summary.replaceChildren(h("section.panel.summary.en-reading-result",
      h("div.summary-stats",
        h("div.summary-stat", h("b", `${result.score} / ${result.total}`), h("span", "ქულა")),
        h("div.summary-stat", h("b", `+${result.xp}`), h("span", "XP"))),
      h("p.summary-advice", result.advice_ka)));
    summary.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}
