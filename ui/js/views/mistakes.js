// Mistake notebook (#/mistakes): every wrong answer with why it was wrong and the full solution.

import { call } from "../bridge.js";
import { append, debounce, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";
import { solutionPanel } from "../components/solution.js";

const STATUSES = [["open", "გასასწორებელი"], ["resolved", "გამოსწორებული"], ["all", "ყველა"]];

const MONTHS = ["იან", "თებ", "მარ", "აპრ", "მაი", "ივნ", "ივლ", "აგვ", "სექ", "ოქტ", "ნოე", "დეკ"];

function when(iso) {
  const d = new Date(iso);
  return `${d.getDate()} ${MONTHS[d.getMonth()]}`;
}

export async function mistakesView(root, { query, router }) {
  const status = STATUSES.some(([k]) => k === query.status) ? query.status : "open";
  const cat = query.cat || "";
  const data = await call("list_mistakes", status, cat || null, null);
  const go = (params) => {
    const q = new URLSearchParams({ status, ...(cat ? { cat } : {}), ...params });
    for (const [k, v] of [...q.entries()]) if (!v) q.delete(k);
    router.go(`/mistakes?${q}`);
  };

  const startPractice = async (cfg) => {
    try {
      const st = await call("start_practice", { scope: "mistakes", count: 10, ...cfg });
      router.go(`/practice/${st.session_id}`);
    } catch (err) { toast(err.messageKa || "ვერ დაიწყო."); }
  };

  const head = h("div.page-head",
    h("div", h("h1", "ჩემი შეცდომები"),
      h("p", "ყოველი არასწორი პასუხი აქ ინახება: რატომ იყო არასწორი და როგორ იხსნება სწორად. " +
        "ხელახლა ამოხსნისას სწორი პასუხი შეცდომას გამოსწორებულად მონიშნავს.")),
    data.counts.open ? h("div.actions",
      h("button.btn.btn-primary", { type: "button", onclick: () => startPractice({ variant: "exact" }) },
        icon("repeat"), `გაიმეორე შეცდომები (${Math.min(10, data.counts.open)})`),
      h("button.btn", { type: "button", title: "იგივე ტიპის ახალი ამოცანები",
        onclick: () => startPractice({ variant: "similar" }) }, "მსგავსი ამოცანები")) : null,
  );

  const filters = h("div.mistake-filters",
    h("div.segmented", STATUSES.map(([k, label]) => h("button.seg", { type: "button", "aria-pressed": String(k === status),
      onclick: () => go({ status: k }) }, `${label} · ${data.counts[k]}`))),
    data.categories.length ? h("select.select", { "aria-label": "განყოფილება",
      onchange: (e) => go({ cat: e.target.value }) },
      h("option", { value: "" }, "ყველა განყოფილება"),
      data.categories.map((c) => h("option", { value: c.id, selected: c.id === cat }, `${c.name_ka} (${c.open})`))) : null,
  );

  const topicsBar = data.topics.length && status === "open" ? h("div.panel.mistake-topics",
    h("div.panel-title", "სად გეშლება ყველაზე ხშირად"),
    h("div.chip-row", data.topics.slice(0, 8).map((t) => h("button.chip.chip-pick", { type: "button",
      title: "ივარჯიშე მხოლოდ ამ თემის შეცდომებზე",
      onclick: () => startPractice({ variant: "exact", mistake_ids: data.items.filter((i) => i.topic_id === t.id).map((i) => i.id) }) },
      `${t.name_ka} · ${t.open}`)))) : null;

  const list = h("div.mistake-list");
  if (!data.items.length) {
    list.append(h("div.panel.empty-state",
      h("div.empty-icon", icon(status === "open" ? "check" : "alert")),
      h("h2", status === "open" ? (data.counts.all ? "ყველა შეცდომა გამოსწორებულია!" : "შეცდომები ჯერ არ არის") : "აქ ჯერ არაფერია"),
      h("p", status === "open" ? "როცა ვარჯიშში არასწორად უპასუხებ, ამოცანა აქ გამოჩნდება — ახსნით და ხელახლა ამოხსნის შესაძლებლობით." : ""),
      h("a.btn.btn-primary", { href: "#/practice" }, "ვარჯიშზე გადასვლა")));
  }
  for (const item of data.items) list.append(mistakeCard(item, { startPractice, refresh: () => router.resolve() }));

  append(root, [head, filters, topicsBar, list]);
}

function mistakeCard(item, { startPractice, refresh }) {
  const detailSlot = h("div.mistake-detail");
  let open = false;
  const toggleBtn = h("button.btn.btn-ghost.btn-sm", { type: "button" }, icon("eye"), "ახსნა და ამოხსნა");
  toggleBtn.addEventListener("click", async () => {
    open = !open;
    if (!open) { detailSlot.replaceChildren(); toggleBtn.lastChild.textContent = "ახსნა და ამოხსნა"; return; }
    toggleBtn.lastChild.textContent = "დამალვა";
    const d = await call("get_mistake", item.id);
    detailSlot.replaceChildren(solutionPanel(d, { progressive: false }), noteEl(item));
  });

  const resolveBtn = h("button.btn.btn-ghost.btn-sm", { type: "button" },
    icon(item.resolved ? "repeat" : "check"), item.resolved ? "ისევ გასასწორებელი" : "გავიგე — გამოსწორებულია");
  resolveBtn.addEventListener("click", async () => {
    await call("resolve_mistake", item.id, !item.resolved);
    toast(item.resolved ? "დაბრუნდა გასასწორებლებში." : "მონიშნულია გამოსწორებულად.");
    refresh();
  });
  const delBtn = h("button.btn.btn-ghost.btn-sm.btn-icon", { type: "button", title: "წაშლა", "aria-label": "წაშლა" }, icon("x"));
  delBtn.addEventListener("click", async () => {
    if (delBtn.dataset.armed !== "1") { delBtn.dataset.armed = "1"; delBtn.title = "კიდევ ერთხელ დააჭირე წასაშლელად"; toast("წასაშლელად კიდევ ერთხელ დააჭირე."); return; }
    await call("delete_mistake", item.id);
    refresh();
  });

  return h("article.mk-card", { class: item.resolved ? "is-resolved" : "" },
    h("div.mistake-head",
      h("span.chip", item.topic_name_ka),
      item.difficulty ? h("span.chip", `სირთულე ${item.difficulty}`) : null,
      h("span.mistake-why", { class: item.why_id === "solution_viewed" ? "is-viewed" : "" }, icon("alert"), item.why_ka),
      h("span.mistake-date", when(item.created_at), item.times_retried ? ` · ცდა: ${item.times_retried}` : ""),
      item.resolved ? h("span.chip.is-right-chip", icon("check"), "გამოსწორებული") : null),
    h("p.mistake-prompt", item.prompt_ka),
    item.prompt_latex ? mathEl(item.prompt_latex, { display: true, tag: "div", cls: "mistake-math" }) : null,
    h("div.mistake-answers",
      h("span", "შენი პასუხი: ", item.user_answer ? h("code", item.user_answer) : h("span.muted", "—")),
      h("span", "სწორი: ", mathEl(item.correct_answer_latex))),
    h("div.mistake-actions",
      item.can_retry ? h("button.btn.btn-primary.btn-sm", { type: "button",
        onclick: () => startPractice({ variant: "exact", mistake_ids: [item.id] }) }, icon("repeat"), "ხელახლა ამოხსნა") : null,
      toggleBtn, resolveBtn, delBtn),
    detailSlot,
  );
}

function noteEl(item) {
  const area = h("textarea.input.note-input", { rows: 2, maxlength: 1000, placeholder: "ჩემი შენიშვნა: რა უნდა გავითვალისწინო შემდეგ ჯერზე…" });
  area.value = item.note || "";
  const status = h("span.note-status");
  const save = debounce(async () => {
    try { await call("note_mistake", item.id, area.value); status.textContent = "შენახულია"; } catch (e) { status.textContent = e.messageKa || "ვერ შეინახა"; }
  }, 600);
  area.addEventListener("input", () => { status.textContent = "…"; save(); });
  return h("div.note", h("label", "შენიშვნა"), area, status);
}
