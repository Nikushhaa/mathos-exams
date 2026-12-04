// Progress & statistics (#/progress).

import { call } from "../bridge.js";
import { append, h, meter } from "../dom.js";
import { heatmap, timeBars } from "../components/charts.js";

// Chart colors (validated for CVD separation on the dark panel surface, see ARCHITECTURE §9).
const C_RIGHT = "#1FA7A0";
const C_WRONG = "#D9605A";
const C_TIME = "#7AA2FF";

const RANGES = [["week", "7 დღე"], ["month", "30 დღე"], ["all", "მთელი პერიოდი"]];
const pct = (v) => (v === null || v === undefined ? "—" : `${Math.round(v * 100)}%`);
const MONTHS = ["იან", "თებ", "მარ", "აპრ", "მაი", "ივნ", "ივლ", "აგვ", "სექ", "ოქტ", "ნოე", "დეკ"];

function dayLabel(iso) {
  const d = new Date(iso + "T12:00:00");
  return `${d.getDate()} ${MONTHS[d.getMonth()]}`;
}

function hours(seconds) {
  const m = Math.round(seconds / 60);
  return m < 60 ? `${m} წთ` : `${Math.floor(m / 60)} სთ ${m % 60} წთ`;
}

function tile(value, label, sub) {
  return h("div.stat-tile", h("b", value), h("span", label), sub ? h("small", sub) : null);
}

export async function progressView(root, { query, router }) {
  const range = RANGES.some(([k]) => k === query.range) ? query.range : "month";
  const d = await call("get_progress", range);
  const o = d.overview;

  const rangeSeg = h("div.segmented", RANGES.map(([k, label]) => h("button.seg", { type: "button", "aria-pressed": String(k === range),
    onclick: () => router.go(`/progress?range=${k}`) }, label)));

  const tiles = h("div.stat-tiles",
    tile(pct(o.overall_mastery), "საერთო ათვისება", "საგამოცდო წონით"),
    tile(`${o.correct}/${o.attempted}`, "სწორი / სულ", o.attempted ? `სიზუსტე ${pct(o.accuracy)}` : "ჯერ არ გივარჯიშია"),
    tile(hours(o.study_seconds), "სწავლის დრო", `${o.days_active} აქტიური დღე`),
    tile(`${o.topics_started}/${o.topics_total}`, "დაწყებული თემა", `${o.topics_mastered} ათვისებული (≥ 90%)`),
    tile(String(o.streak_best), "საუკეთესო სერია", `ახლა: ${o.streak} დღე`),
    tile(`დონე ${o.level.level}`, `${o.level.xp} XP`, `მინიშნება: ${o.hints_used} · ამოხსნა ნანახი: ${o.solutions_viewed}`),
  );

  // ---- activity over time
  const s = d.series;
  const points = s.points.map((p) => ({
    label: dayLabel(p.day),
    tip: s.bucket === "week" ? `${dayLabel(p.day)} – ${dayLabel(p.to)}` : dayLabel(p.day),
    values: { correct: p.correct, wrong: p.attempted - p.correct, minutes: Math.round(p.seconds / 60) },
  }));
  const legend = h("div.legend", h("span", h("i", { style: `background:${C_RIGHT}` }), "სწორი"),
    h("span", h("i", { style: `background:${C_WRONG}` }), "არასწორი"));
  const tableView = (rows, heads) => h("details.table-view", h("summary", "ცხრილის სახით"),
    h("table.data-table", h("thead", h("tr", heads.map((x) => h("th", x)))),
      h("tbody", rows.map((r) => h("tr", r.map((c) => h("td", String(c))))))));
  const activity = h("section.panel",
    h("div.panel-head", h("div.panel-title", s.bucket === "week" ? "ამოცანები კვირების მიხედვით" : "ამოცანები დღეების მიხედვით"),
      h("span.panel-meta", s.totals.attempted ? `${s.totals.correct}/${s.totals.attempted} · ${pct(s.totals.accuracy)} · +${s.totals.xp} XP` : "ამ პერიოდში ამოცანები არ ყოფილა")),
    legend,
    timeBars(points, [{ key: "correct", label: "სწორი", color: C_RIGHT }, { key: "wrong", label: "არასწორი", color: C_WRONG }],
      { ariaLabel: "ამოხსნილი ამოცანები დროის მიხედვით" }),
    tableView(s.points.map((p) => [p.day, p.attempted, p.correct, p.xp]), ["დღე", "ამოცანა", "სწორი", "XP"]),
  );
  const time = h("section.panel",
    h("div.panel-head", h("div.panel-title", "სწავლის დრო (წუთები)"), h("span.panel-meta", `სულ: ${hours(s.totals.seconds)} · ${s.totals.active_days} აქტიური დღე`)),
    timeBars(points, [{ key: "minutes", label: "წუთი", color: C_TIME }], { height: 140, unit: " წთ", ariaLabel: "სწავლის დრო" }),
  );

  const heat = h("section.panel",
    h("div.panel-head", h("div.panel-title", "აქტივობა ბოლო 26 კვირაში"),
      h("span.hm-legend", "ნაკლები", [0, 1, 2, 3, 4].map((l) => h("i", { class: `hm-${l}` })), "მეტი")),
    heatmap(d.heatmap.cells, d.heatmap.weeks),
  );

  // ---- sections and difficulty
  let catFilter = query.cat || null;
  const cats = h("section.panel",
    h("div.panel-title", "ათვისება განყოფილებების მიხედვით"),
    h("div.cat-list", d.categories.map((c) => h("button.cat-row", { type: "button", "aria-pressed": String(catFilter === c.id),
      title: "აჩვენე ამ განყოფილების თემები", onclick: () => { catFilter = catFilter === c.id ? null : c.id; renderTopics(); markCats(); } },
      h("span.cat-row-name", c.name_ka), meter(c.mastery, "wide"), h("b.meter-value", pct(c.mastery)),
      h("small", `${c.started}/${c.topics} თემა · ${c.attempts} ამოცანა`)))),
  );
  const markCats = () => cats.querySelectorAll(".cat-row").forEach((el, i) =>
    el.setAttribute("aria-pressed", String(d.categories[i].id === catFilter)));

  const diff = h("section.panel",
    h("div.panel-title", "სირთულის დონეები"),
    h("div.diff-rows", d.difficulty.map((r) => h("div.diff-row",
      h("span.diff-lvl", String(r.level)), h("span.diff-name", r.name_ka),
      r.attempted ? [meter(r.accuracy || 0), h("b.meter-value", pct(r.accuracy)), h("small", `${r.attempted} ამოცანა`)]
        : h("small.muted", "ჯერ არ გიცდია")))),
  );

  const topicLink = (t) => h("a.row", { href: `#/learn/${t.topic_id}` },
    h("div.row-main", h("div.row-title", t.name_ka), h("div.row-sub", `${t.attempts} ამოცანა · ${t.label_ka}`)),
    h("div.row-end", meter(t.mastery), h("b.meter-value", pct(t.mastery))));
  const strongWeak = h("div.grid-2",
    h("section.panel", h("div.panel-title", "ძლიერი თემები"),
      d.strongest.length ? h("div.row-list", d.strongest.map(topicLink)) : h("p.empty", "აქ გამოჩნდება თემები, რომლებშიც 3+ ამოცანა ამოხსენი.")),
    h("section.panel", h("div.panel-title", "სუსტი თემები — გაიმეორე"),
      d.weakest.length ? h("div.row-list", d.weakest.map(topicLink)) : h("p.empty", "სუსტი თემები გამოჩნდება ვარჯიშის შემდეგ.")),
  );

  // ---- topic table
  const sortSel = h("select.select", { "aria-label": "დალაგება" },
    [["mastery-asc", "ჯერ სუსტი"], ["mastery-desc", "ჯერ ძლიერი"], ["attempts", "ყველაზე ბევრი ამოცანა"], ["recent", "ბოლოს ნავარჯიშები"], ["curriculum", "პროგრამის მიხედვით"]]
      .map(([v, l]) => h("option", { value: v }, l)));
  sortSel.value = "curriculum";
  const onlyStarted = h("input", { type: "checkbox" });
  const tbody = h("tbody");
  const renderTopics = () => {
    let rows = d.topics.filter((t) => (!catFilter || t.category_id === catFilter) && (!onlyStarted.checked || t.attempts));
    const by = sortSel.value;
    if (by === "mastery-asc") rows = rows.slice().sort((a, b) => a.mastery - b.mastery);
    if (by === "mastery-desc") rows = rows.slice().sort((a, b) => b.mastery - a.mastery);
    if (by === "attempts") rows = rows.slice().sort((a, b) => b.attempts - a.attempts);
    if (by === "recent") rows = rows.slice().sort((a, b) => (b.last_practiced || "").localeCompare(a.last_practiced || ""));
    tbody.replaceChildren(...rows.map((t) => h("tr",
      h("td", h("a", { href: `#/learn/${t.topic_id}` }, t.name_ka)),
      h("td.num", h("span.cell-meter", meter(t.mastery), pct(t.mastery))),
      h("td", h("span.level-chip", { class: `lv-${levelKey(t.mastery, t.attempts)}` }, t.label_ka)),
      h("td.num", String(t.attempts)),
      h("td.num", t.accuracy === null ? "—" : pct(t.accuracy)),
      h("td.num", t.ceiling ? String(t.ceiling) : "—"),
      h("td.num", t.avg_time_s ? `${Math.round(t.avg_time_s)} წმ` : "—"),
      h("td", t.has_practice ? h("a.btn.btn-sm", { href: `#/practice?topic=${t.topic_id}` }, "ივარჯიშე") : null))));
    tableTitle.textContent = catFilter ? `თემები — ${d.categories.find((c) => c.id === catFilter).name_ka}` : "ყველა თემა";
  };
  sortSel.addEventListener("change", renderTopics);
  onlyStarted.addEventListener("change", renderTopics);
  const tableTitle = h("div.panel-title");
  const topicsPanel = h("section.panel",
    h("div.panel-head", tableTitle, h("div.table-tools",
      h("label.switch", onlyStarted, "მხოლოდ დაწყებული"), sortSel)),
    h("div.table-wrap", h("table.data-table.topics-table",
      h("thead", h("tr", ["თემა", "ათვისება", "დონე", "ამოცანა", "სიზუსტე", "სირთულე", "საშ. დრო", ""].map((x) => h("th", x)))),
      tbody)),
    h("p.table-note", "ათვისება ითვალისწინებს სიზუსტეს (ბოლო მცდელობები უფრო მეტს იწონის), სირთულეს, მინიშნებებს, ამოცანების რაოდენობას და დავიწყებას: " +
      "დიდი ხნის განმავლობაში გაუმეორებელი თემის ათვისება თანდათან მცირდება. „სირთულე“ — უმაღლესი დონე, რომელსაც საიმედოდ ხსნი."),
  );
  renderTopics();

  append(root, [
    h("div.page-head", h("div", h("h1", "პროგრესი"), h("p", "სად ხარ ახლა, რა გამოგდის კარგად და რას სჭირდება გამეორება.")),
      h("div.actions", rangeSeg)),
    tiles,
    h("div.grid-2", { style: "margin-top:16px" }, activity, time),
    h("div.grid-2", { style: "margin-top:16px" }, heat, diff),
    h("div", { style: "margin-top:16px" }, cats),
    h("div", { style: "margin-top:16px" }, strongWeak),
    h("div", { style: "margin-top:16px" }, topicsPanel),
  ]);
}

function levelKey(m, attempts) {
  if (!attempts) return "none";
  return m >= 0.9 ? "top" : m >= 0.7 ? "good" : m >= 0.4 ? "mid" : "low";
}
