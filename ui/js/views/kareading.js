// Georgian reading comprehension (Phase 18 = Georgian stage 6): the list (#/ka/reading) and a set
// (#/ka/reading/:id) — the passage beside its questions, answered all at once like on the exam.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";

const LEVEL_KA = { 1: "მარტივი", 2: "საშუალო", 3: "რთული" };
const LETTERS = ["ა", "ბ", "გ", "დ"];

// ---------------------------------------------------------------- list
export async function kaReadingListView(root) {
  const data = await call("ka_reading_list");
  const exam = data.exam;
  append(root, [
    h("div.page-head", h("h1", "წაკითხულის გააზრება"),
      h("p.lead", exam ? exam.description_ka : "")),
    h("div.notice", h("div",
      h("strong", `გამოცდაზე — ${exam ? exam.points : 10} ქულა. `),
      "აქ თითო ვარჯიში ერთი ტექსტია პროგრამის ნაწარმოებიდან და მასზე დასმული კითხვები. ",
      "პასუხები ტექსტიდან უნდა გამომდინარეობდეს: შემოწმების შემდეგ ტექსტში მოინიშნება ადგილი, რომელიც პასუხს ამტკიცებს. ",
      "ტექსტები აპში ჩართული საჯარო ტექსტებიდანაა, კითხვები კი აპისთვის არის დაწერილი.")),
    h("div.ka-practice-stats", { style: "margin-top:16px" },
      h("div.summary-stat", h("b", String(data.sets.length)), h("span", "ტექსტი")),
      h("div.summary-stat", h("b", String(data.sets.reduce((n, s) => n + s.questions, 0))), h("span", "კითხვა სულ")),
      h("div.summary-stat", h("b", String(data.sets.filter((s) => s.attempts).length)), h("span", "ნაცადი")),
      h("div.summary-stat", h("b", String(data.done)), h("span", "უშეცდომოდ"))),
    h("div.ka-edit-list", data.sets.map((s) => h("a.ka-edit-card.ka-read-card", { href: `#/ka/reading/${s.id}` },
      h("span.ka-edit-title", s.title_ka),
      h("span.ka-edit-meta", h("span", `${s.author_ka} — „${s.work_title_ka}“`)),
      h("span.ka-edit-meta", h("span.chip", LEVEL_KA[s.level]), h("span", `${s.words} სიტყვა · ${s.questions} კითხვა`)),
      h("span.ka-edit-best", s.best === null ? "ჯერ არ გიცდია"
        : [meter(s.best / s.questions), ` საუკეთესო: ${s.best} / ${s.questions}`])))),
  ]);
}

// ---------------------------------------------------------------- passage with highlights
function segmentsOf(evidence) {
  return evidence.split(" / ").map((x) => x.trim()).filter((x) => x.length >= 6);
}

function renderPassage(el, text, marks) {
  // marks: [{seg, n}] — every occurrence of seg is wrapped in <mark data-n>
  el.replaceChildren(...text.split("\n\n").map((para) => {
    const p = h("p");
    para.split("\n").forEach((line, li) => {
      if (li) p.append(h("br"));
      let rest = line;
      while (rest) {
        let best = null;
        for (const m of marks) {
          const i = rest.indexOf(m.seg);
          if (i >= 0 && (best === null || i < best.i)) best = { i, m };
        }
        if (!best) { p.append(rest); break; }
        if (best.i) p.append(rest.slice(0, best.i));
        p.append(h("mark.ka-ev", { dataset: { n: String(best.m.n) }, title: `კითხვა ${best.m.n}` },
          best.m.seg, h("sup", String(best.m.n))));
        rest = rest.slice(best.i + best.m.seg.length);
      }
    });
    return p;
  }));
}

// ---------------------------------------------------------------- one set
export async function kaReadingView(root, { params, onProfileChanged }) {
  let s = await call("ka_reading_set", params.id);
  let started = Date.now();
  let chosen = s.questions.map(() => null);
  let done = false;

  const passage = h("div.ka-read-passage", { lang: "ka" });
  const qBox = h("div.ka-read-questions");
  const summary = h("div.ka-read-summary");
  const submitBtn = h("button.btn.btn-primary.btn-lg", { type: "button", onclick: () => submit() }, icon("check"), "შემოწმება");
  const counter = h("span.hint");
  const submitBar = h("div.setup-start.ka-read-submit", submitBtn, counter);

  const updateCounter = () => {
    const n = chosen.filter((c) => c !== null).length;
    counter.textContent = `ნაპასუხები: ${n} / ${s.questions.length}`;
  };

  function renderQuestions(result) {
    qBox.replaceChildren(...s.questions.map((q, qi) => {
      const r = result?.results[qi];
      const choices = h("div.ka-read-choices.ka-choices", { role: "radiogroup", "aria-label": `კითხვა ${q.n}` },
        q.options.map((opt, oi) => {
          const b = h("button.exam-choice", { type: "button", role: "radio",
            "aria-checked": String(chosen[qi] === opt), disabled: done ? true : null,
            onclick: () => { chosen[qi] = opt; renderQuestions(); updateCounter(); } },
          h("b", LETTERS[oi]), h("span", opt));
          if (r) {
            b.classList.toggle("is-right", opt === r.answer_ka);
            b.classList.toggle("is-wrong", opt === r.chosen_ka && !r.correct);
          }
          return b;
        }));
      return h(`section.panel.ka-read-q${r ? (r.correct ? ".is-ok" : ".is-miss") : ""}`, { id: `q-${q.n}` },
        h("p.ka-read-qtext", h("b", `${q.n}. `), q.q_ka),
        choices,
        r ? h("div.ka-read-explain",
          h("div.ka-edit-err-head", icon(r.correct ? "check" : "x"),
            h("b", r.correct ? "სწორია" : (r.chosen_ka ? "არასწორია" : "უპასუხოდ დარჩა"))),
          h("p", r.explain_ka),
          r.evidence_ka ? h("p.ka-read-evidence", "ტექსტში: ",
            h("a", { href: `#/ka/reading/${s.id}`, onclick: (e) => { e.preventDefault(); showMark(q.n); } }, `„${r.evidence_ka}“`)) : null)
          : null);
    }));
  }

  function showMark(n) {
    const m = passage.querySelector(`mark[data-n="${n}"]`);
    if (!m) return;
    passage.querySelectorAll("mark.is-focus").forEach((x) => x.classList.remove("is-focus"));
    m.classList.add("is-focus");
    m.scrollIntoView({ behavior: "smooth", block: "center" });
  }

  async function submit() {
    if (done) return;
    if (chosen.every((c) => c === null)) { toast("ჯერ უპასუხე კითხვებს.", 3000); return; }
    const empty = chosen.filter((c) => c === null).length;
    if (empty && !submitBtn.dataset.confirm) {
      submitBtn.dataset.confirm = "1";
      toast(`${empty} კითხვა უპასუხოა. კიდევ ერთხელ დააჭირე „შემოწმებას“, თუ მაინც გინდა შემოწმება.`, 4500);
      return;
    }
    submitBtn.disabled = true;
    try {
      const res = await call("ka_reading_submit", s.id, chosen, Date.now() - started);
      done = true;
      renderQuestions(res);
      renderPassage(passage, s.passage_ka, res.results.filter((r) => r.evidence_ka)
        .flatMap((r) => segmentsOf(r.evidence_ka).map((seg) => ({ seg, n: r.n }))));
      summary.replaceChildren(h("section.panel.ka-edit-summary",
        h("h2", "შედეგი"),
        h("div.ka-practice-stats",
          h("div.summary-stat", h("b", `${res.score} / ${res.total}`), h("span", "სწორი პასუხი")),
          h("div.summary-stat", h("b", `${Math.round((res.score / res.total) * 100)}%`), h("span", "სიზუსტე")),
          h("div.summary-stat", h("b", res.best_before === null ? "—" : `${res.best_before} / ${res.total}`), h("span", "აქამდე საუკეთესო")),
          h("div.summary-stat", h("b", `+${res.xp}`), h("span", "XP"))),
        h("p.ka-edit-msg", res.message_ka),
        h("div.result-actions",
          h("button.btn", { type: "button", onclick: () => retry() }, "თავიდან (სხვა თანმიმდევრობით)"),
          s.next ? h("a.btn.btn-primary", { href: `#/ka/reading/${s.next}` }, "შემდეგი ტექსტი", icon("arrow")) : null,
          h("a.btn", { href: "#" + res.work_route }, "ნაწარმოების ბარათი"),
          h("a.btn", { href: "#" + res.read_route }, "მთელი ტექსტი"))));
      submitBar.hidden = true;
      play(res.score === res.total ? "correct" : "wrong");
      if (res.level?.leveled_up) celebrate(`ახალი დონე: ${res.level.level}!`, "ასე გააგრძელე", "level");
      onProfileChanged?.();
      summary.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000);
      submitBtn.disabled = false;
    }
  }

  async function retry() {
    s = await call("ka_reading_set", s.id);
    chosen = s.questions.map(() => null);
    done = false;
    started = Date.now();
    delete submitBtn.dataset.confirm;
    submitBar.hidden = false;
    submitBtn.disabled = false;
    summary.replaceChildren();
    renderPassage(passage, s.passage_ka, []);
    renderQuestions();
    updateCounter();
    root.scrollIntoView?.({ block: "start" });
  }

  renderPassage(passage, s.passage_ka, []);
  renderQuestions();
  updateCounter();

  append(root, [
    h("div.ka-edit-head",
      h("a.btn.btn-ghost.btn-sm", { href: "#/ka/reading" }, "← ტექსტები"),
      h("h1", s.title_ka),
      h("div.ka-edit-meta", h("span.chip", LEVEL_KA[s.level]),
        s.best !== null ? h("span.chip.is-good", `საუკეთესო: ${s.best} / ${s.questions.length}`) : null)),
    h("p.lead.ka-edit-lead", s.intro_ka, " წაიკითხე ტექსტი და უპასუხე კითხვებს; ყოველ კითხვას ერთი სწორი პასუხი აქვს."),
    summary,
    h("div.ka-read-layout",
      h("section.panel.ka-read-text", h("div.panel-title", "ტექსტი"), passage, h("p.hint", s.source_ka)),
      h("div.ka-read-side", qBox,
        submitBar)),
    h("div.ka-prevnext", { style: "margin-top:16px" },
      s.prev ? h("a.btn.btn-ghost", { href: `#/ka/reading/${s.prev}` }, "← წინა ტექსტი") : h("span"),
      s.next ? h("a.btn.btn-ghost", { href: `#/ka/reading/${s.next}` }, "შემდეგი ტექსტი →") : h("span")),
  ]);
}
