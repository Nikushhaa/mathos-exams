// KaTeX rendering. Georgian text inside \text{...} is supported because KaTeX
// falls back to the page font for non-Latin glyphs (strict: "ignore").

import { h } from "./dom.js";

const OPTIONS = { throwOnError: false, strict: "ignore", trust: false, output: "html" };

/** Render LaTeX into a new element (inline by default). */
export function mathEl(latex, { display = false, tag = "span", cls = "" } = {}) {
  const el = h(tag, cls ? { class: cls } : null);
  if (latex === null || latex === undefined || latex === "") return el;
  if (window.katex) {
    window.katex.render(String(latex), el, { ...OPTIONS, displayMode: display });
  } else {
    el.textContent = latex; // KaTeX failed to load: still show something readable
  }
  return el;
}

/** Text with inline math written as $…$ (physics): returns a list of text nodes and KaTeX elements. */
export function richText(text) {
  const parts = String(text ?? "").split(/\$([^$]+)\$/);
  return parts.map((part, i) => (i % 2 ? mathEl(part) : document.createTextNode(part))).filter((n) => n.textContent !== "" || n.nodeType !== 3);
}
