// English essay (Phase 26 = English stage e7): prompts and my essays (#/en/essay), the editor and the review
// (#/en/essay/:id) — automatic hints, self-assessment by Fluency and Accuracy (bands from the NAEC guide,
// length caps applied), optional AI review with the student's own API key.

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";

const WORD = /[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*/g;
export const countWords = (t) => (t.match(WORD) || []).length;
const fmtTime = (ms) => { const m = Math.floor(ms / 60000); return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`; };
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { dateStyle: "medium", timeStyle: "short" }) : "");
const celebrateLevel = (res) => { if (res?.level?.leveled_up) celebrate(`ახალი დონე: ${res.level.level}!`, "ასე გააგრძელე", "level"); };

// Word-count chip with the exam's limits (120–170; < 110 low; ≤ 60 very low; > 170 not read).
export function wordChip(w) {
  const cls = w >= 120 && w <= 170 ? ".is-good" : w > 170 || w >= 110 ? ".is-amber" : ".is-warn";
  return h(`span.chip${cls}`, `${w} სიტყვა`);
}
export function wordHint(w) {
  if (w === 0) return "";
  if (w <= 60) return "60 სიტყვამდე — თითო კრიტერიუმში მაქსიმუმ 2 ქულა";
  if (w < 110) return "110-მდე — თითო კრიტერიუმში მაქსიმუმ 4 ქულა";
  if (w < 120) return "120-მდე ცოტა გაკლია";
  if (w > 170) return "170-ის შემდეგ ტექსტი არ ფასდება";
  return "მოცულობა სწორია";
}

export function usefulPanel(useful, tips) {
  return h("details.panel.ka-essay-tips", h("summary", "სასარგებლო ფრაზები და რჩევები"),
    tips?.length ? h("ul", tips.map((t) => h("li", t))) : null,
    h("div.en-useful", useful.map((g) => h("div",
      h("b", g.title_ka),
      h("ul", g.items.map((i) => h("li", h("span", { lang: "en" }, i.en), h("small", ` — ${i.ka}`))))))));
}

// ---------------------------------------------------------------- list
export async function enEssayListView(root, { router }) {
  const data = await call("en_essay_overview");
  const start = async (pid) => {
    try { const e = await call("en_essay_start", pid); router.go(`/en/essay/${e.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  const remove = async (id, row) => {
    if (!row.dataset.confirm) { row.dataset.confirm = "1"; toast("წასაშლელად კიდევ ერთხელ დააჭირე.", 3000); return; }
    await call("en_essay_delete", id);
    row.remove();
  };
  append(root, [
    h("div.page-head", h("h1", "თხზულება"),
      h("p.lead", `მე-7 დავალება: მოსაზრების თხზულება, ${data.words_min}–${data.words_max} სიტყვა, 16 ქულა (Fluency 8 + Accuracy 8).`)),
    h("div.notice", h("div", h("strong", "წესები: "), data.rules_ka.slice(0, 5).join(" "))),
    h("div.panel-title", { style: "margin-top:20px" }, "თემები"),
    h("div.ka-edit-list", data.prompts.map((p) => h("div.ka-edit-card.ka-essay-card", { dataset: { prompt: p.id } },
      h("span.chip", p.topic_ka),
      h("span.ka-essay-statement", { lang: "en" }, p.prompt_en),
      h("div.result-actions", { style: "margin-top:auto" },
        h("button.btn.btn-primary.btn-sm", { type: "button", onclick: () => start(p.id) }, icon("pen"), "წერა"))))),
    usefulPanel(data.useful, data.tips_ka),
    h("div.panel-title", { style: "margin-top:24px" }, "ჩემი თხზულებები"),
    data.essays.length
      ? h("div.ka-essay-mine", data.essays.map((e) => {
        const row = h("div.ka-essay-row",
          h("a.ka-essay-row-main", { href: `#/en/essay/${e.id}` },
            h("span.ka-essay-row-title", { lang: "en" }, e.prompt_en),
            h("span.ka-edit-meta",
              h(`span.chip${e.submitted ? ".is-good" : ".is-amber"}`, e.submitted ? "ჩაბარებული" : "მონახაზი"),
              h("span", `${e.words} სიტყვა · ${fmtDate(e.updated_at)}`),
              e.self_total !== null ? h("span.chip", `თვითშეფასება: ${e.self_total} / 16`) : null,
              e.ai_total !== null ? h("span.chip.is-info", `AI: ${e.ai_total} / 16`) : null)),
          h("button.btn.btn-ghost.btn-sm", { type: "button", title: "წაშლა", onclick: () => remove(e.id, row) }, icon("x")));
        return row;
      }))
      : h("p.hint", "ჯერ არაფერი დაგიწერია — აირჩიე თემა და დაიწყე."),
    h("p.ka-essay-ctx", data.note_ka),
  ]);
}

// ---------------------------------------------------------------- self-assessment + AI (shared with the exam result)
export function assessmentPanels(e, { onProfileChanged, onChange } = {}) {
  const a = e.analysis;
  const chosen = {};
  (e.self?.rows || []).forEach((r) => { if (r.chosen !== null) chosen[r.id] = r.chosen; });
  const totalEl = h("b.ka-essay-total");
  const recalc = () => {
    const t = e.criteria.reduce((n, c) => n + Math.min(chosen[c.id] ?? 0, a.cap), 0);
    totalEl.textContent = `${t} / 16`;
  };
  const selfBox = h("section.panel.ka-essay-criteria-box",
    h("div.panel-title", "თვითშეფასება: Fluency და Accuracy"),
    h("p.hint", "წაიკითხე ნაშრომი გამსწორებლის თვალით; თითო კრიტერიუმში აირჩიე ქულა დონის აღწერის მიხედვით. ",
      a.cap_ka ? `${a.cap_ka} ` : ""),
    h("div.ka-essay-criteria", e.criteria.map((c) => h("fieldset.ka-essay-crit",
      h("legend", h("b", c.name_ka), h("span.ka-essay-ctx", ` (0–${c.max})`)),
      c.bands.map((b) => {
        const pts = b.range.split("–").map(Number);
        return h("div.en-band",
          h("div.en-band-points", pts.map((p) => h("label.en-band-pt", h("input", { type: "radio", name: `crit-${c.id}`, value: String(p),
            checked: chosen[c.id] === p ? true : null, disabled: p > a.cap ? true : null,
            onchange: () => { chosen[c.id] = p; recalc(); } }), h("b", String(p))))),
          h("span", b.text_ka));
      })))),
    h("div.setup-start", { style: "margin-top:12px" },
      h("button.btn.btn-primary", { type: "button", onclick: async () => {
        try {
          const res = await call("en_essay_self_assess", e.id, chosen);
          e.self = res;
          toast(res.complete ? `თვითშეფასება შენახულია: ${res.total} / 16${res.xp ? ` · +${res.xp} XP` : ""}` : "შენახულია (ორივე კრიტერიუმი ჯერ არ არის შეფასებული).", 3500);
          celebrateLevel(res);
          onProfileChanged?.();
          onChange?.();
        } catch (err) { toast(err.messageKa || "ვერ შეინახა.", 4000); }
      } }, "შენახვა"), h("span", "ჯამი: ", totalEl)));
  recalc();

  const aiBox = h("section.panel.ka-essay-ai");
  const renderAi = () => {
    const st = e.ai_status;
    const r = e.ai;
    const btn = h("button.btn.btn-primary", { type: "button", onclick: async () => {
      btn.disabled = true;
      btn.textContent = "მიმდინარეობს… (შეიძლება ერთ წუთამდე)";
      try { e.ai = await call("en_essay_ai_review", e.id); renderAi(); onChange?.(); }
      catch (err) { toast(err.messageKa || "AI-შეფასება ვერ მოხერხდა.", 5000); renderAi(); }
    } }, r ? "AI-შეფასება თავიდან" : "AI-შეფასება");
    aiBox.replaceChildren(...[
      h("div.panel-title", "AI-შეფასება (სურვილისამებრ)"),
      !st.configured
        ? h("p.prose", "AI-შეფასებისთვის საჭიროა შენი Anthropic API გასაღები და ინტერნეტი. ", h("a", { href: "#/settings" }, "პარამეტრები → AI-შეფასება"))
        : h("p.hint", `ტექსტი და თემა გაიგზავნება Anthropic-ის სერვისზე (მოდელი: ${st.model}). შეფასება სავარაუდოა — ის ოფიციალური გამსწორებლის შეფასება არ არის.`),
      st.configured ? h("div.setup-start", btn) : null,
      r ? h("div.ka-essay-ai-result",
        h("div.ka-practice-stats", { style: "margin-top:12px" },
          h("div.summary-stat", h("b", `${r.total} / ${r.max}`), h("span", "AI-ს სავარაუდო ქულა")),
          e.self?.complete ? h("div.summary-stat", h("b", `${e.self.total} / 16`), h("span", "შენი თვითშეფასება")) : null),
        r.summary_ka ? h("p.prose", r.summary_ka) : null,
        h("table.ka-essay-ai-table", h("tbody", r.criteria.map((c) => h("tr",
          h("td", c.name_ka), h("td.num", `${c.points} / ${c.max}`), h("td", c.comment_ka))))),
        r.errors.length ? [h("div.panel-title", { style: "margin-top:12px" }, `AI-ს მიერ ნაპოვნი შეცდომები (${r.errors.length})`),
          h("ul.ka-edit-extras", r.errors.map((x) => h("li", h("b.ka-wrong", { lang: "en" }, x.quote), " → ", h("b", { lang: "en" }, x.fix),
            x.kind ? h("span.chip", { style: "margin-left:6px" }, x.kind) : null, h("div.ka-essay-ctx", x.explain_ka))))] : null,
        r.strengths_ka.length ? [h("div.panel-title", { style: "margin-top:12px" }, "ძლიერი მხარეები"), h("ul", r.strengths_ka.map((x) => h("li", x)))] : null,
        r.improve_ka.length ? [h("div.panel-title", { style: "margin-top:12px" }, "რა გავაუმჯობესო"), h("ul", r.improve_ka.map((x) => h("li", x)))] : null,
        h("p.ka-essay-ctx", `მოდელი: ${r.model} · ${fmtDate(r.at)}`)) : null].filter(Boolean));
  };
  renderAi();
  return [selfBox, aiBox];
}

export function autoPanel(e) {
  const a = e.analysis;
  const levelIcon = { good: "check", warn: "alert", bad: "x" };
  return h("section.panel",
    h("div.panel-title", "ავტომატური მინიშნებები"),
    h("p.hint", "ეს ქულა არ არის: პროგრამა ამოწმებს მხოლოდ იმას, რისი ამოცნობაც ზუსტად შეუძლია — მოცულობას, აზრის გამოთქმას, დამაკავშირებელ სიტყვებს, გამეორებებს და ცნობილ შეცდომებს."),
    h("div.ka-essay-stats", wordChip(a.words), h("span.chip", `${a.sentences} წინადადება`), h("span.chip", `${a.paragraphs} აბზაცი`),
      e.time_ms ? h("span.chip", `დრო: ${fmtTime(e.time_ms)}`) : null),
    h("ul.ka-essay-notes", a.notes.map((n) => h(`li.is-${n.level}`, icon(levelIcon[n.level]), h("span", n.text_ka)))),
    a.slips.length ? [h("div.panel-title", { style: "margin-top:12px" }, `შეცდომები (${a.slips.length})`),
      h("ul.ka-edit-extras", a.slips.map((x) => h("li",
        h("b.ka-wrong", { lang: "en" }, x.found), " → ", h("b", { lang: "en" }, x.fix), h("span", ` — ${x.why_ka} `),
        x.topic ? h("a", { href: `#/en/grammar/${x.topic}` }, "წესი") : null,
        h("div.ka-essay-ctx", { lang: "en" }, x.context))))] : null);
}

// ---------------------------------------------------------------- one essay
export async function enEssayView(root, { params, router, onProfileChanged }) {
  let e = await call("en_essay_get", params.id);
  const head = h("div.ka-edit-head",
    h("a.btn.btn-ghost.btn-sm", { href: "#/en/essay" }, "← თხზულებები"),
    h("h1.ka-essay-title", { lang: "en" }, e.prompt_en),
    h("p.lead", { lang: "en" }, e.task_en));
  const body = h("div");
  append(root, [head, body]);
  const render = () => (e.submitted ? renderReview() : renderEditor());

  function renderEditor() {
    const area = h("textarea.ka-edit-area.ka-essay-area", { lang: "en", spellcheck: "false", rows: 16,
      "aria-label": "თხზულების ტექსტი", placeholder: "In my opinion, …\n\nFirst of all, …\n\nIn conclusion, …" });
    area.value = e.text;
    const stats = h("div.ka-essay-stats");
    const saved = h("span.hint");
    const timer = h("span.ka-essay-timer");
    let timeMs = e.time_ms || 0;
    let tick = Date.now();
    let limit = 0;
    let dirty = false;
    let saveTimer = null;
    const showStats = () => {
      const w = countWords(area.value);
      stats.replaceChildren(wordChip(w), h("span.ka-essay-ctx", wordHint(w)));
    };
    const save = async () => {
      clearTimeout(saveTimer);
      if (!dirty || !root.isConnected) return;
      dirty = false;
      try {
        await call("en_essay_save", e.id, area.value, timeMs);
        saved.textContent = `შენახულია ${new Date().toLocaleTimeString("ka-GE", { hour: "2-digit", minute: "2-digit" })}`;
      } catch (err) { dirty = true; saved.textContent = err.messageKa || "ვერ შეინახა"; }
    };
    area.addEventListener("input", () => { dirty = true; showStats(); clearTimeout(saveTimer); saveTimer = setTimeout(save, 1500); });
    area.addEventListener("blur", save);
    const clock = setInterval(() => {
      if (!root.isConnected) { clearInterval(clock); save(); return; }
      const now = Date.now();
      if (document.hasFocus()) timeMs += now - tick;
      tick = now;
      timer.textContent = limit ? `დარჩა ${fmtTime(Math.max(0, limit - timeMs))}` : `დრო: ${fmtTime(timeMs)}`;
      timer.classList.toggle("is-over", limit && timeMs >= limit);
      if (limit && timeMs >= limit && !timer.dataset.warned) { timer.dataset.warned = "1"; toast("დრო ამოიწურა — დაასრულე და ჩააბარე.", 5000); }
    }, 1000);
    const limitSel = h("select.select.ka-essay-limit", { "aria-label": "დროის ლიმიტი",
      onchange: (ev) => { limit = Number(ev.target.value) * 60000; delete timer.dataset.warned; } },
      [["0", "ლიმიტის გარეშე"], ["30", "30 წუთი"], ["40", "40 წუთი"], ["50", "50 წუთი"]].map(([v, l]) => h("option", { value: v }, l)));
    const submitBtn = h("button.btn.btn-primary.btn-lg", { type: "button", onclick: async () => {
      const w = countWords(area.value);
      if (!w) { toast("თხზულება ცარიელია.", 3000); return; }
      if (!submitBtn.dataset.confirm) {
        submitBtn.dataset.confirm = "1";
        toast(w < 120 ? `მხოლოდ ${w} სიტყვაა. ჩაბარების შემდეგ ტექსტი აღარ შეიცვლება — კიდევ ერთხელ დააჭირე, თუ მაინც ჩააბარებ.`
          : "ჩაბარების შემდეგ ტექსტი აღარ შეიცვლება. დასადასტურებლად კიდევ ერთხელ დააჭირე.", 5000);
        return;
      }
      submitBtn.disabled = true;
      try {
        clearInterval(clock);
        const res = await call("en_essay_submit", e.id, area.value, timeMs);
        e = res;
        if (res.xp) toast(`+${res.xp} XP`, 2500);
        celebrateLevel(res);
        onProfileChanged?.();
        render();
      } catch (err) { toast(err.messageKa || "ვერ ჩაბარდა.", 4000); submitBtn.disabled = false; }
    } }, icon("check"), "ჩაბარება");
    body.replaceChildren(h("div.ka-read-layout",
      h("div.ka-read-side",
        h("section.panel",
          h("div.ka-essay-bar", stats, h("span.ka-essay-bar-right", timer, limitSel)),
          area,
          h("div.setup-start", { style: "margin-top:12px" }, submitBtn, saved))),
      h("div.ka-read-side", usefulPanel(e.useful, e.tips_ka))));
    showStats();
    area.focus();
  }

  function renderReview() {
    body.replaceChildren(
      h("div.ka-read-layout",
        h("div.ka-read-side",
          h("section.panel", h("div.panel-title", `ჩემი თხზულება · ჩაბარდა ${fmtDate(e.submitted_at)}`),
            h("div.ka-edit-text.ka-essay-text", { lang: "en" }, e.text),
            h("div.result-actions", { style: "margin-top:12px" },
              e.prompt ? h("button.btn", { type: "button", onclick: async () => {
                const n = await call("en_essay_start", e.prompt.id); router.go(`/en/essay/${n.id}`);
              } }, icon("pen"), "ახალი ვერსია") : null))),
        h("div.ka-read-side", autoPanel(e))),
      ...assessmentPanels(e, { onProfileChanged }));
  }
  render();
}
