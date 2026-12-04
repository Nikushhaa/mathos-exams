// Global search box in the top bar. Ctrl+K focuses it; arrows + Enter navigate.

import { call } from "../bridge.js";
import { debounce, h } from "../dom.js";
import { icon } from "../icons.js";
import { t } from "../i18n.js";
import { mathEl } from "../math.js";

const PLACEHOLDER_KA = "მოძებნე ნაწარმოები, ავტორი ან ტერმინი — მაგ. მერანი";
const PLACEHOLDER_EN = "მოძებნე გრამატიკული საკითხი ან დავალება — მაგ. Present Perfect";
const PLACEHOLDER_HI = "მოძებნე საკითხი, პირი ან მოვლენა — მაგ. დავით აღმაშენებელი";
const PLACEHOLDER_PH = "მოძებნე საკითხი, ფორმულა ან ტერმინი — მაგ. ლინზა, ომის კანონი";
const PLACEHOLDER_GEO = "მოძებნე საკითხი, ტერმინი ან რუკა — მაგ. მუსონი, ურბანიზაცია";

export function createSearch(router, subjectId = "math") {
  const placeholder = subjectId === "georgian" ? PLACEHOLDER_KA : subjectId === "english" ? PLACEHOLDER_EN
    : subjectId === "history" ? PLACEHOLDER_HI : subjectId === "geography" ? PLACEHOLDER_GEO : subjectId === "physics" ? PLACEHOLDER_PH : t("search.placeholder");
  const input = h("input", {
    type: "search", placeholder, "aria-label": placeholder,
    autocomplete: "off", spellcheck: "false",
  });
  const results = h("div.search-results", { role: "listbox", hidden: true });
  let items = [];
  let active = -1;

  const hrefFor = (r) => r.route || (r.kind === "formula" ? `/formulas/${r.id}` : `/learn/${r.id}`);

  const close = () => { results.hidden = true; active = -1; };
  const highlight = (i) => {
    active = i;
    [...results.querySelectorAll(".sr-item")].forEach((el, j) => el.setAttribute("aria-selected", String(j === i)));
  };
  const open = (r) => { close(); input.blur(); router.go(hrefFor(r)); };
  const showAll = () => {
    const q = input.value.trim();
    close(); input.blur();
    if (q) router.go(`/search?q=${encodeURIComponent(q)}`);
  };

  const run = debounce(async () => {
    const q = input.value.trim();
    if (!q) { close(); return; }
    try {
      items = await call("search", q, 12);
    } catch { items = []; }
    results.replaceChildren(...(
      items.length
        ? items.map((r, i) => h("div.sr-item", {
            role: "option", onmousedown: (e) => { e.preventDefault(); open(r); }, onmouseenter: () => highlight(i),
          },
            h("span.sr-kind", t(`search.kind.${r.kind}`)),
            h("span.sr-title", r.title),
            h("span.sr-sub", r.kind === "formula" ? mathEl(r.item.latex) : r.subtitle)))
        : [h("div.sr-empty", t("search.empty"))]),
      h("a.sr-all", { onmousedown: (e) => { e.preventDefault(); showAll(); } }, "ყველა შედეგის ნახვა"));
    results.hidden = false;
    highlight(items.length ? 0 : -1);
  }, 120);

  input.addEventListener("input", run);
  input.addEventListener("focus", () => { if (input.value.trim()) run(); });
  input.addEventListener("blur", () => setTimeout(close, 120));
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" && items.length) { e.preventDefault(); highlight((active + 1) % items.length); }
    else if (e.key === "ArrowUp" && items.length) { e.preventDefault(); highlight((active - 1 + items.length) % items.length); }
    else if (e.key === "Enter" && active >= 0) { e.preventDefault(); open(items[active]); }
    else if (e.key === "Enter") { e.preventDefault(); showAll(); }
    else if (e.key === "Escape") { close(); input.blur(); }
  });
  window.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); input.focus(); input.select(); }
  });

  return h("div.search", icon("search", "icon"), input, h("kbd", "Ctrl K"), results);
}
