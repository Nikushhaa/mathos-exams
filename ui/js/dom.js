// Tiny DOM helpers. Text is always set via textContent (never innerHTML) unless
// it is KaTeX output, so content can never inject markup.

/**
 * h("div.panel#main", {onclick, dataset, attrs...}, ...children)
 * children: Node | string | number | null | false | array
 */
export function h(tag, props = null, ...children) {
  // Props are optional: h("p", "text") and h("div", childNode) work too.
  if (props !== null && (typeof props !== "object" || props instanceof Node || Array.isArray(props))) {
    children.unshift(props);
    props = null;
  }
  const [name, ...rest] = tag.split(/(?=[.#])/);
  const el = document.createElement(name || "div");
  for (const part of rest) {
    if (part.startsWith(".")) el.classList.add(part.slice(1));
    else if (part.startsWith("#")) el.id = part.slice(1);
  }
  if (props) {
    for (const [key, value] of Object.entries(props)) {
      if (value === null || value === undefined || value === false) continue;
      if (key.startsWith("on") && typeof value === "function") el.addEventListener(key.slice(2), value);
      else if (key === "dataset") Object.assign(el.dataset, value);
      else if (key === "class") el.className += " " + value;
      else if (key === "html") throw new Error("use mathEl() for markup");
      else el.setAttribute(key, value === true ? "" : value);
    }
  }
  append(el, children);
  return el;
}

export function append(parent, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    parent.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return parent;
}

export function clear(el) { while (el.firstChild) el.firstChild.remove(); return el; }

export function toast(message, ms = 2600) {
  const el = h("div.toast", { role: "status" }, message);
  document.body.append(el);
  setTimeout(() => el.remove(), ms);
}

export function weightDots(weight) {
  return h("span.weight", { title: `საგამოცდო მნიშვნელობა: ${weight}/3` },
    [1, 2, 3].map((i) => h("i", { class: i <= weight ? "on" : "" })));
}

export function debounce(fn, ms) {
  let t = null;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
}

/** Horizontal mastery meter; value 0..1. */
export function meter(value, cls = "") {
  const fill = h("i");
  fill.style.width = `${Math.round((value || 0) * 100)}%`;
  const level = value >= 0.9 ? "is-top" : value >= 0.7 ? "is-good" : value >= 0.4 ? "is-mid" : "is-low";
  return h("span.meter", { class: `${cls} ${level}`.trim() }, fill);
}
