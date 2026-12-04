// Inline SVG from our own content files (validated on load: a plain <svg>, no scripts). Placed inline so the
// drawing uses the app's Georgian font. Used by the history and geography maps and the geography figures.

import { h } from "./dom.js";

export function svgNode(text, fallback = "სურათი ვერ ჩაიტვირთა.") {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const svg = doc.documentElement;
  if (svg.nodeName !== "svg") return h("p", fallback);
  svg.removeAttribute("width");
  svg.removeAttribute("height");
  return document.importNode(svg, true);
}
