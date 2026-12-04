// Daily mission (#/daily): today's personal plan, progress and result.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { ring } from "../components/charts.js";

const KIND_ICON = { mistake: "alert", weak: "target", next: "book", keep: "repeat", start: "book" };

export async function dailyView(root, { router }) {
  const d = await call("get_daily");
  const progress = d.total ? d.done / d.total : 0;

  const start = async () => {
    try {
      const st = await call("start_daily");
      router.go(`/practice/${st.session_id}`);
    } catch (err) { toast(err.messageKa || "ვერ დაიწყო."); }
  };

  const hero = h("section.panel.daily-hero", { class: d.completed ? "is-done" : "" },
    ring(progress, { label: `${d.done}/${d.total}`, sub: "ამოცანა", size: 132 }),
    h("div.daily-hero-body",
      h("h1", d.completed ? "დღის დავალება შესრულებულია!" : d.done ? "გააგრძელე დღის დავალება" : "დღის დავალება"),
      h("p", d.completed
        ? `სიზუსტე ${Math.round((d.accuracy || 0) * 100)}% · +${d.xp_earned + d.bonus_xp} XP (მათ შორის ბონუსი ${d.bonus_xp}). ხვალ ახალი გეგმა დაგხვდება.`
        : `შენთვის შედგენილი ${d.total} ამოცანა: სუსტი თემები, შეცდომების გამეორება და ახალი თემა. ბოლომდე შესრულებაზე — ბონუსი +${d.bonus_xp} XP.`),
      d.completed ? null : h("button.btn.btn-primary.btn-lg", { type: "button", onclick: start },
        icon("play"), d.done ? `გაგრძელება (${d.total - d.done} დარჩა)` : "დაწყება"),
    ),
  );

  const plan = h("section.panel",
    h("div.panel-title", "დღევანდელი გეგმა"),
    h("div.row-list", d.groups.map((g) => h("div.row.plan-row",
      h("span.plan-icon", { class: `k-${g.kind}` }, icon(KIND_ICON[g.kind] || "target")),
      h("div.row-main", h("div.row-title", g.name_ka), h("div.row-sub", `${g.reason_ka} · სირთულე ${g.difficulty}`)),
      h("div.row-end", meter(g.count ? g.done / g.count : 0), h("b.meter-value", `${g.done}/${g.count}`))))),
  );

  const review = h("a.panel.review-teaser", { href: "#/review" },
    h("div.panel-title", icon("repeat"), " ფორმულების გამეორება"),
    h("p", d.reviews_due ? `დღეს გასამეორებელია ${d.reviews_due} ბარათი — 2–3 წუთი.` : "ახლა გასამეორებელი ბარათი არ არის."),
    h("span.btn.btn-sm", d.reviews_due ? "გამეორება" : "ბარათების ნახვა"));

  const hist = h("section.panel",
    h("div.panel-title", "ბოლო დღეები"),
    d.history.length ? h("div.mission-history", d.history.slice().reverse().map((x) => h("div.mh-day", {
      title: `${x.day}: ${x.done}/${x.total}${x.completed ? " — შესრულებულია" : ""}`,
      class: x.completed ? "is-done" : x.done ? "is-partial" : "" },
      h("i", x.completed ? icon("check") : null), h("small", x.day.slice(8))))) : h("p.empty", "ისტორია აქ გამოჩნდება."),
    h("p.table-note", `სერია: ${d.streak} დღე ზედიზედ.`));

  append(root, [hero, h("div.grid-2", { style: "margin-top:16px" }, plan, h("div", review, hist))]);
}
