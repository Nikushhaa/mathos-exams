// Slide-over calculator (Alt+C). Same safe parser as answers; exact + decimal results; history.
// Disabled during the exam simulation.

import { call } from "../bridge.js";
import { h } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";

const KEYS = [
  ["7", "8", "9", "/", "√"], ["4", "5", "6", "*", "^"], ["1", "2", "3", "-", "π"], ["0", ",", "(", ")", "+"],
  ["sin(", "cos(", "tg(", "lg(", "!"],
];
const HISTORY_KEY = "mathos.calc.history";

function loadHistory() { try { return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]"); } catch { return []; } }
function saveHistory(items) { try { localStorage.setItem(HISTORY_KEY, JSON.stringify(items.slice(0, 12))); } catch { /* optional */ } }

export function createCalculator() {
  let angle = "deg";
  let history = loadHistory();
  const input = h("input.input.is-math.calc-input", { type: "text", autocomplete: "off", spellcheck: "false",
    placeholder: "მაგ. sin 30 + √2 · 3", "aria-label": "გამოსახულება" });
  const out = h("div.calc-out", { "aria-live": "polite" });
  const hist = h("ol.calc-history");
  const angleBtns = [["deg", "გრადუსი"], ["rad", "რადიანი"]].map(([k, l]) => h("button.seg", { type: "button",
    "aria-pressed": String(k === angle), onclick: () => { angle = k; angleBtns.forEach((b, i) => b.setAttribute("aria-pressed", String(["deg", "rad"][i] === angle))); compute(); } }, l));

  const insert = (text) => {
    const s = input.selectionStart ?? input.value.length, e = input.selectionEnd ?? s;
    input.value = input.value.slice(0, s) + text + input.value.slice(e);
    input.focus();
    input.setSelectionRange(s + text.length, s + text.length);
  };

  const renderHistory = () => hist.replaceChildren(...history.map((it) => h("li",
    h("button", { type: "button", title: "ხელახლა გამოყენება", onclick: () => { input.value = it.input; compute(); } },
      h("span.calc-h-in", it.input), h("span.calc-h-eq", "= ", it.decimal)))));

  const compute = async (remember = false) => {
    const text = input.value.trim();
    if (!text) { out.replaceChildren(h("span.muted", "ჩაწერე გამოსახულება და დააჭირე Enter.")); return; }
    try {
      const r = await call("calculate", text, angle);
      out.replaceChildren(
        r.exact_latex ? h("div.calc-exact", mathEl(`= ${r.exact_latex}`, { display: false })) : null,
        h("div.calc-dec", h("b", `≈ ${r.decimal}`),
          h("button.btn.btn-ghost.btn-sm", { type: "button", title: "კოპირება",
            onclick: () => navigator.clipboard?.writeText(r.decimal).catch(() => {}) }, "კოპირება")));
      if (remember) {
        history = [{ input: text, decimal: r.decimal }, ...history.filter((x) => x.input !== text)];
        saveHistory(history); renderHistory();
      }
    } catch (err) {
      out.replaceChildren(h("span.is-warn", err.messageKa || "ვერ გამოვთვალე."));
    }
  };

  let timer = null;
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => compute(false), 300); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); compute(true); }
    if (e.key === "Escape") { e.preventDefault(); close(); }
  });

  const keypad = h("div.calc-keys", KEYS.flat().map((k) => h("button.key", { type: "button", tabindex: "-1",
    onclick: () => insert(k) }, k.length > 1 ? k.replace("(", "") : k)));

  const panel = h("aside.calc-panel", { "aria-label": "კალკულატორი", hidden: true },
    h("div.calc-head", icon("calc"), h("b", "კალკულატორი"),
      h("button.btn.btn-ghost.btn-sm.btn-icon", { type: "button", "aria-label": "დახურვა", onclick: () => close() }, icon("x"))),
    h("div.segmented.calc-angle", angleBtns),
    input, out,
    h("div.calc-actions",
      h("button.btn.btn-primary.btn-sm", { type: "button", onclick: () => compute(true) }, "="),
      h("button.btn.btn-sm", { type: "button", onclick: () => { input.value = ""; compute(); input.focus(); } }, "გასუფთავება")),
    keypad,
    h("p.calc-help", "ფუნქციები: sin, cos, tg, ctg, arcsin, arccos, arctg, √ ან sqrt, lg, ln, log_2(8), |x| → abs(x), 5!, π. ",
      "ათწილადი — მძიმით ან წერტილით."),
    h("div.calc-hist-title", "ისტორია"), hist);
  const blocked = h("div.calc-blocked", { hidden: true }, icon("alert"), "ეროვნული გამოცდის სიმულაციის დროს კალკულატორი გამორთულია — როგორც ნამდვილ გამოცდაზე.");
  panel.append(blocked);

  const open = () => {
    const exam = document.body.classList.contains("exam-mode");
    blocked.hidden = !exam;
    for (const el of [input, out, keypad]) el.hidden = exam;
    panel.hidden = false;
    document.body.classList.add("calc-open");
    if (!exam) setTimeout(() => input.focus(), 0);
  };
  const close = () => { panel.hidden = true; document.body.classList.remove("calc-open"); };
  const toggle = () => (panel.hidden ? open() : close());

  renderHistory();
  compute();
  const button = h("button.hud-chip.calc-toggle", { type: "button", title: "კალკულატორი (Alt+C)", "aria-label": "კალკულატორი",
    onclick: toggle }, icon("calc"));
  return { panel, button, toggle, close };
}
