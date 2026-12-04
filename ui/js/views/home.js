// Dashboard: what to study today, today's goal, streak, level, weak topics, progress.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";
import { ring, weekBars } from "../components/charts.js";

const WEEKDAYS = ["კვ", "ორ", "სა", "ოთ", "ხუ", "პა", "შა"];

const pct = (v) => (v === null || v === undefined ? "—" : `${Math.round(v * 100)}%`);

function minutes(seconds) {
  const m = Math.round(seconds / 60);
  if (m < 60) return `${m} წთ`;
  return `${Math.floor(m / 60)} სთ ${m % 60} წთ`;
}

export async function homeView(root) {
  const d = await call("get_dashboard");
  const p = d.profile;
  for (const a of d.new_achievements || []) toast(`მიღწევა: ${a.name_ka}`, 4000);

  // --- greeting + today -----------------------------------------------------
  const goalDone = d.goal.done >= d.goal.target;
  const greeting = h("div.panel.greeting",
    h("h1", `გამარჯობა, ${p.name}`),
    h("p.today-line", goalDone
      ? "დღევანდელი მიზანი შესრულებულია. ყოჩაღ!"
      : `დღეს შენი მიზანია: ${d.goal.target} ამოცანა`),
    h("div.today-row",
      ring(d.goal.progress, { label: `${d.goal.done}/${d.goal.target}`, sub: "დღეს" }),
      h("div.mini-stats",
        miniStat(icon("flame"), `${p.streak}`, p.streak === 1 ? "დღე ზედიზედ" : "დღე ზედიზედ",
          p.studied_today ? "დღე ჩათვლილია" : "დღეს ჯერ არ გიმეცადინია"),
        miniStat(icon("star"), `დონე ${p.level.level}`, `${p.level.xp} XP`,
          `შემდეგამდე ${p.level.next_level_at - p.level.xp} XP`),
        miniStat(icon("target"), pct(p.accuracy), "სიზუსტე",
          p.totals.attempted ? `${p.totals.correct} სწორი / ${p.totals.attempted}` : "ამოცანები ჯერ არ ამოგიხსნია"),
      ),
    ),
    d.mission ? h("a.mission-strip", { href: "#/daily", class: d.mission.completed ? "is-done" : "" },
      icon(d.mission.completed ? "check" : "calendar"),
      h("span.mission-text", d.mission.completed ? "დღის დავალება შესრულებულია"
        : d.mission.done ? `დღის დავალება: ${d.mission.done}/${d.mission.total} — გააგრძელე` : `დღის დავალება: ${d.mission.total} ამოცანა შენთვის`),
      meter(d.mission.total ? d.mission.done / d.mission.total : 0),
      d.mission.completed ? null : h("span.mission-bonus", `+${d.mission.bonus_xp} XP`)) : null,
    d.reviews_due ? h("a.mission-strip.is-review", { href: "#/review" }, icon("repeat"),
      h("span.mission-text", `ფორმულების გამეორება: ${d.reviews_due} ბარათი`), h("span.mission-bonus", "2–3 წთ")) : null,
  );

  // --- recommendation (the one amber card on the page) ------------------------
  const rec = d.recommendation;
  const recommendation = h("div.panel.rec-card",
    h("div.rec-kicker", icon("calendar"), `დაახლოებით ${rec.minutes} წუთი`),
    h("h2", rec.headline_ka),
    h("p", rec.reason_ka),
    rec.formulas.length
      ? h("div.rec-formulas", rec.formulas.slice(0, 2).map((f) =>
          h("a.rec-formula", { href: `#/formulas/${f.id}` }, mathEl(f.latex))))
      : null,
    h("div.rec-actions",
      rec.has_practice
        ? h("a.btn.btn-primary", { href: `#/practice?topic=${rec.topic_id}` }, "ივარჯიშე")
        : h("a.btn.btn-primary", { href: `#/learn/${rec.topic_id}` }, "დაწყება"),
      rec.has_practice
        ? h("a.btn.btn-ghost", { href: `#/learn/${rec.topic_id}` }, "თემის გახსნა")
        : rec.formulas[0] ? h("a.btn.btn-ghost", { href: `#/formulas/${rec.formulas[0].id}` }, "ფორმულის გამეორება") : null),
  );

  // --- weak topics -------------------------------------------------------------
  const weak = h("div.panel",
    h("div.panel-title", "სუსტი თემები"),
    d.weakest.length
      ? h("div.row-list", d.weakest.map((w) => h("a.row", { href: `#/learn/${w.topic_id}` },
          h("div.row-main", h("div.row-title", w.name_ka), h("div.row-sub", `${w.attempts} მცდელობა · ${w.label_ka}`)),
          h("div.row-end", meter(w.mastery), h("b.meter-value", pct(w.mastery))))))
      : h("p.empty", "სუსტი თემები აქ გამოჩნდება, როცა თითოეულ თემაში რამდენიმე ამოცანას ამოხსნი. " +
          "დაიწყე ვარჯიშის რეჟიმში."),
  );

  // --- continue + quick actions --------------------------------------------------
  const cont = d.continue;
  const actions = h("div.panel",
    h("div.panel-title", "სწრაფი მოქმედებები"),
    cont
      ? h("a.continue", { href: cont.kind === "formula" ? `#/formulas/${cont.id}` : `#/learn/${cont.id}` },
          h("span.continue-label", "გაგრძელება"),
          h("span.continue-title", cont.name_ka),
          cont.latex ? mathEl(cont.latex) : null)
      : null,
    h("div.quick-grid",
      quick("#/learn", "book", "სასწავლო პროგრამა"),
      quick("#/formulas", "sigma", "ფორმულები"),
      quick("#/practice", "target", "ვარჯიში"),
      quick("#/daily", "calendar", "დღის დავალება"),
      quick("#/progress", "chart", "პროგრესი"),
      quick("#/settings", "gear", "პარამეტრები"),
    ),
    (d.reviews_due || d.open_mistakes)
      ? h("p.empty", { style: "margin-top:12px" },
          [d.reviews_due ? `გასამეორებელი: ${d.reviews_due}` : null,
           d.open_mistakes ? `გაურჩეველი შეცდომა: ${d.open_mistakes}` : null].filter(Boolean).join(" · "),
          d.open_mistakes ? [" — ", h("a", { href: "#/mistakes" }, "გაიმეორე")] : null)
      : null,
  );

  // --- week ----------------------------------------------------------------------
  const todayIso = p.today.day;
  const week = h("div.panel",
    h("div.panel-title", "ბოლო 7 დღე"),
    weekBars(d.week.map((day) => {
      const dt = new Date(day.day + "T12:00:00");
      return { label: WEEKDAYS[dt.getDay()], value: day.seconds + day.attempted * 60, today: day.day === todayIso,
        title: `${day.day}: ${minutes(day.seconds)}, ${day.attempted} ამოცანა` };
    })),
    h("div.week-foot", h("span", `დღეს: ${minutes(p.study_seconds_today)}`),
      h("span", `სულ: ${minutes(p.study_seconds_total)}`)),
  );

  // --- mastery by category ----------------------------------------------------------
  const mastery = h("div.panel",
    h("div.panel-head", h("div.panel-title", "ათვისება განყოფილებების მიხედვით"),
      h("span.panel-meta", `საერთო: ${pct(d.overall_mastery)}`)),
    h("div.cat-bars", d.categories.map((c) => h("div.cat-bar",
      h("span.cat-bar-name", c.name_ka), meter(c.mastery, "wide"), h("b.meter-value", pct(c.mastery))))),
  );

  const achievements = h("a.panel.ach-teaser", { href: "#/achievements" },
    h("div.panel-title", "მიღწევები"),
    h("div.ach-count", h("b", String(d.achievements_unlocked)), ` / ${d.achievements_total}`),
    d.recent_achievements.length
      ? h("div.row-sub", d.recent_achievements.map((a) => a.name_ka).join(" · "))
      : h("p.empty", "პირველი მიღწევა — პირველი სწორად ამოხსნილი ამოცანა."),
  );

  append(root, [
    h("div.dash-top", greeting, recommendation),
    h("div.grid-3", { style: "margin-top:16px" }, weak, actions, week),
    h("div.dash-bottom", mastery, achievements),
  ]);
}

function miniStat(ic, value, label, title) {
  return h("div.mini-stat", { title }, ic, h("div", h("b", value), h("span", label)));
}

function quick(href, ic, label) {
  return h("a.quick", { href }, icon(ic), h("span", label));
}
