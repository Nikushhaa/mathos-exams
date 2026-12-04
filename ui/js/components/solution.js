// Solution panel shared by practice and the mistake notebook:
//   • "რატომ არის ეს არასწორი" box when a misconception was recognised;
//   • two views — ნაბიჯ-ნაბიჯ (optionally unfolding one step at a time) and
//     the national-exam write-up (მოცემულია / საპოვნელია / ფორმულა / ამოხსნა / პასუხი).

import { h } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";

function stepItem(s, i) {
  return h("li.sol-step",
    h("div.sol-num", `ნაბიჯი ${i + 1}`),
    h("div.sol-body", h("p", s.text_ka), s.latex ? mathEl(s.latex, { display: true, tag: "div" }) : null));
}

export function diagnosisEl(d) {
  if (!d) return null;
  return h("div.diagnosis", { role: "note" },
    h("div.diagnosis-head", icon("alert"), h("b", "რატომ არის ეს არასწორი: "), d.title_ka),
    h("p", d.explanation_ka));
}

function stepsView(steps, progressive) {
  const list = h("ol.sol-steps");
  let shown = progressive ? 1 : steps.length;
  const moreLabel = h("span", "შემდეგი ნაბიჯი");
  const more = h("button.btn.btn-sm.step-more", { type: "button" }, moreLabel, icon("arrow"));
  const all = h("button.btn.btn-ghost.btn-sm", { type: "button" }, "ყველა ნაბიჯის ჩვენება");
  const controls = h("div.step-controls", more, all);
  const render = () => {
    list.replaceChildren(...steps.slice(0, shown).map(stepItem));
    const done = shown >= steps.length;
    controls.hidden = done;
    moreLabel.textContent = `შემდეგი ნაბიჯი (${Math.min(shown + 1, steps.length)}/${steps.length})`;
  };
  more.addEventListener("click", () => { shown = Math.min(steps.length, shown + 1); render(); list.lastChild?.scrollIntoView({ block: "nearest", behavior: "smooth" }); });
  all.addEventListener("click", () => { shown = steps.length; render(); });
  render();
  return h("div.steps-view", list, controls);
}

function writeupView(w) {
  const row = (label, ...content) => h("div.wu-row", h("div.wu-label", label), h("div.wu-body", ...content));
  return h("div.writeup",
    row("მოცემულია:", w.given.map((g) => h("div.wu-line", g.text_ka || null,
      g.latex ? mathEl(g.latex, { display: !g.text_ka, tag: "div" }) : null))),
    row("საპოვნელია:", h("div.wu-line", w.find_ka)),
    w.formula ? row("ფორმულა:", h("div.wu-line", w.formula.latex ? mathEl(w.formula.latex, { display: true, tag: "div" }) : w.formula.text_ka)) : null,
    row("ამოხსნა:", h("ol.wu-steps", w.solution.map((s) => h("li", s.text_ka ? h("span", s.text_ka) : null,
      s.latex ? mathEl(s.latex, { display: true, tag: "div" }) : null)))),
    row("პასუხი:", mathEl(w.answer_latex, { display: false, cls: "wu-answer" })),
  );
}

/** sol: {steps, writeup, answer_latex, diagnosis, formula_cards}; progressive: unfold steps one at a time. */
export function solutionPanel(sol, { progressive = false } = {}) {
  const tabs = h("div.segmented.sol-tabs", { role: "tablist" });
  const body = h("div.sol-view");
  const views = [["steps", "ნაბიჯ-ნაბიჯ"], ["writeup", "ეროვნული გამოცდის ჩანაწერი"]];
  let current = "steps";
  const stepsEl = stepsView(sol.steps, progressive);
  const writeupEl = sol.writeup ? writeupView(sol.writeup) : null;
  const render = () => {
    tabs.replaceChildren(...views.filter(([k]) => k === "steps" || writeupEl).map(([key, label]) =>
      h("button.seg", { type: "button", role: "tab", "aria-pressed": String(key === current),
        onclick: () => { current = key; render(); } }, label)));
    body.replaceChildren(current === "steps" ? stepsEl : writeupEl);
  };
  render();
  return h("div.solution",
    diagnosisEl(sol.diagnosis),
    h("div.answer-final", h("span", "სწორი პასუხი:"), mathEl(sol.answer_latex, { display: false })),
    tabs, body,
    sol.formula_cards?.length ? h("div.result-formulas", h("span", "გამოყენებული ფორმულები:"),
      sol.formula_cards.map((f) => h("a.chip.chip-link", { href: `#/formulas/${f.id}` }, f.name_ka))) : null,
  );
}
