// Formula library list + formula card (all ten sections from the spec).

import { call } from "../bridge.js";
import { h } from "../dom.js";
import { t } from "../i18n.js";
import { mathEl } from "../math.js";
import { icon } from "../icons.js";

export async function formulasView(root, { query, router }) {
  const [formulas, tree] = await Promise.all([call("list_formulas"), call("get_curriculum")]);
  const active = query.cat || "all";
  const norm = (x) => String(x).toLowerCase();

  // category chips: curriculum order, only categories that have cards
  const counts = new Map();
  for (const f of formulas) counts.set(f.category_id, (counts.get(f.category_id) || 0) + 1);
  const cats = tree.filter((c) => counts.get(c.id));
  const chip = (id, label, n) => h("a.chip.chip-link.filter-chip", {
    href: id === "all" ? "#/formulas" : `#/formulas?cat=${id}`, "aria-current": id === active ? "true" : null,
  }, label, h("span.chip-count", String(n)));

  const filterInput = h("input.input.library-filter", {
    type: "search", placeholder: "გაფილტრე: სახელი, ფორმულა ან სიტყვა (მაგ. ფართობი, sin, პროცენტი)",
    "aria-label": "ფორმულების ფილტრი", value: query.q || "",
  });
  const results = h("div");
  const empty = h("p.empty", { hidden: true }, "ამ ფილტრით ფორმულა ვერ მოიძებნა. სცადე სხვა სიტყვა ან გლობალური ძიება (Ctrl K).");

  const render = () => {
    const q = norm(filterInput.value.trim());
    const visible = formulas.filter((f) => (active === "all" || f.category_id === active) &&
      (!q || norm(f.name_ka).includes(q) || norm(f.latex).includes(q) || f.aliases.some((a) => norm(a).includes(q))));
    const groups = cats.map((c) => [c, visible.filter((f) => f.category_id === c.id)]).filter(([, list]) => list.length);
    results.replaceChildren(...groups.map(([cat, list]) => h("section.cat-block",
      h("div.cat-head", h("h2", cat.name_ka), h("span", `${list.length} ფორმულა`)),
      h("div.grid-3", list.map((f) =>
        h("a.topic-tile.formula-tile", { href: `#/formulas/${f.id}` },
          h("h3", f.name_ka),
          h("div.tile-math", mathEl(f.latex)),
        ))),
    )));
    empty.hidden = visible.length > 0;
  };
  filterInput.addEventListener("input", render);

  root.append(
    h("div.page-head", h("div",
      h("h1", t("formulas.title")),
      h("p", `${formulas.length} ფორმულა. ყოველ ბარათზე: რას ნიშნავს თითოეული ასო, როდის ვიყენებთ, რატომ მუშაობს, სამი ამოხსნილი მაგალითი და ხშირი შეცდომები.`),
    )),
    h("div.library-controls",
      h("div.filter-chips", chip("all", "ყველა", formulas.length), cats.map((c) => chip(c.id, c.name_ka, counts.get(c.id)))),
      filterInput),
    results, empty,
  );
  render();
}

const LEVELS = ["simple", "medium", "hard"];

export async function formulaView(root, { params }) {
  const f = await call("get_formula", params.id);
  call("log_view", "formula", f.id).catch(() => {});
  let section = 0;
  const title = (label) => h("div.section-title", h("span.n", String(++section)), label);

  // 1–2: formula + name
  const deckNote = h("div.deck-note", icon("repeat"),
    h("span", "ბარათი შენს გამეორების სიაშია — გაიხსენებ ინტერვალებით, რომ არ დაგავიწყდეს. "),
    h("a", { href: "#/review" }, "ფორმულების გამეორება →"));
  const hero = h("div.formula-hero", mathEl(f.latex, { display: true }), h("h1", f.name_ka), f.review ? deckNote : null);

  // 3: symbols
  const symbols = h("div.panel", title(t("formula.symbols")),
    h("dl.symbols", f.symbols.map((s) => [
      h("dt", mathEl(s.symbol_latex)),
      h("dd", s.meaning_ka, s.unit_ka ? h("span.unit", s.unit_ka) : null),
    ])));

  // 4–5: when + why
  const when = h("div.panel", title(t("formula.when")), h("p.prose", f.when_to_use_ka));
  const why = h("div.panel", title(t("formula.why")), h("p.prose", f.why_it_works_ka));

  // 6–8: examples (tabbed)
  const exBody = h("div");
  const tabs = h("div.ex-tabs", { role: "tablist" });
  const showExample = (level) => {
    for (const b of tabs.children) b.setAttribute("aria-selected", String(b.dataset.level === level));
    exBody.replaceChildren(renderExample(f.examples[level]));
  };
  for (const level of LEVELS) {
    tabs.append(h("button.ex-tab", { role: "tab", dataset: { level }, onclick: () => showExample(level) },
      t(`example.${level}`)));
  }
  const examples = h("div.panel", title(t("formula.examples")), tabs, exBody);
  showExample("simple");

  // 9: mistakes
  const mistakes = h("div.panel", title(t("formula.mistakes")),
    f.common_mistakes.map((m) => h("div.mistake",
      m.wrong_latex ? h("div.wrong", "✗ ", mathEl(m.wrong_latex)) : null,
      h("p", m.explanation_ka))));

  // 10: related + topics
  const related = h("div.panel", title(t("formula.related")),
    f.related_cards.length
      ? h("div.row-list", f.related_cards.map((r) =>
          h("a.row", { href: `#/formulas/${r.id}` }, h("div.row-title", r.name_ka), h("div.row-end", mathEl(r.latex)))))
      : h("p", { style: "color:var(--c-muted);font-size:14px" }, "დაკავშირებული ბარათები ბიბლიოთეკის გაზრდასთან ერთად დაემატება."),
    h("div", { style: "display:flex;gap:8px;flex-wrap:wrap;margin-top:16px" },
      f.topic_cards.map((tp) => h("a.chip.chip-link", { href: `#/learn/${tp.id}` }, tp.name_ka))),
  );

  // quick self-check (full spaced-repetition review comes in Phase 9)
  const answer = h("div", { hidden: true, style: "margin-top:12px" }, mathEl(f.review.answer_latex, { display: true }));
  const review = h("div.panel.review-card",
    h("div.panel-title", t("formula.review")),
    h("p", { style: "color:var(--c-chalk-2)" }, f.review.prompt_ka),
    h("div", { style: "margin:12px 0" }, mathEl(f.review.prompt_latex, { display: true })),
    h("button.btn", { onclick: (e) => { answer.hidden = false; e.currentTarget.remove(); } }, t("formula.show_answer")),
    answer,
  );

  root.append(
    h("div.crumbs", h("a", { href: "#/formulas" }, t("formulas.title"))),
    hero,
    h("div", { style: "height:16px" }),
    symbols, when, why, examples, mistakes, h("div.grid-2", { style: "margin-top:16px" }, related, review),
  );
}

function renderExample(ex) {
  return h("div",
    h("p.ex-statement", ex.statement_ka),
    h("div.given-find",
      h("div", h("b", t("example.given")), ex.given.map((g, i) => [i ? ",  " : "", mathEl(g)])),
      h("div", h("b", t("example.find")), mathEl(ex.find)),
    ),
    h("ol.steps", ex.steps.map((s) => h("li.step",
      s.title_ka ? h("div.step-title", s.title_ka) : null,
      h("p.step-text", s.text_ka),
      s.latex ? mathEl(s.latex, { display: true, tag: "div", cls: "step-math" }) : null,
    ))),
    h("div.answer-line", h("b", t("example.answer")), mathEl(ex.answer_latex)),
    h("div.why", h("b", t("example.why") + " "), ex.why_this_formula_ka),
  );
}
