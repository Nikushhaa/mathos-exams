// Georgian essay (Phase 19 = Georgian stage 7): topics and my essays (#/ka/essay), the editor and the
// review of a submitted essay (#/ka/essay/:id) — automatic hints, self-assessment by the ten official
// criteria, optional AI review with the student's own API key.

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";

const WORD = /[ა-ჿ\w]+(?:-[ა-ჿ\w]+)*/g;
const countWords = (t) => (t.match(WORD) || []).length;
const countSentences = (t) => t.split(/[.!?…]+(?=\s|$)/).filter((s) => (s.match(WORD) || []).length >= 2).length;
const countParagraphs = (t) => t.split(/\n/).filter((p) => (p.match(WORD) || []).length >= 3).length;
const fmtTime = (ms) => { const m = Math.floor(ms / 60000); return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`; };
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("ka-GE", { dateStyle: "medium", timeStyle: "short" }) : "");

function celebrateLevel(res) {
  if (res?.level?.leveled_up) celebrate(`ახალი დონე: ${res.level.level}!`, "ასე გააგრძელე", "level");
}

// ---------------------------------------------------------------- list
export async function kaEssayListView(root, { router }) {
  const data = await call("ka_essay_overview");
  const exam = data.exam;
  const start = async (pid) => {
    try { const e = await call("ka_essay_start", pid); router.go(`/ka/essay/${e.id}`); }
    catch (err) { toast(err.messageKa || "ვერ დაიწყო.", 4000); }
  };
  const remove = async (id, row) => {
    if (!row.dataset.confirm) { row.dataset.confirm = "1"; toast("წასაშლელად კიდევ ერთხელ დააჭირე.", 3000); return; }
    await call("ka_essay_delete", id);
    row.remove();
  };
  append(root, [
    h("div.page-head", h("h1", "თხზულება"), h("p.lead", exam ? exam.description_ka : "")),
    h("div.notice", h("div",
      h("strong", `გამოცდაზე — ${exam ? exam.points : 34} ქულა, 10 კრიტერიუმით. `),
      ...data.rules_ka.map((r) => r + " "),
      "აქ წერ არჩეულ ტექსტზე და დებულებაზე; ჩაბარების შემდეგ ნახავ ავტომატურ მინიშნებებს, თვითონ შეაფასებ ნაშრომს ",
      "ოფიციალური კრიტერიუმებით და, თუ გინდა, მიიღებ AI-შეფასებასაც.")),
    h("div.panel-title", { style: "margin-top:20px" }, "თემები"),
    h("div.ka-edit-list", data.prompts.map((p) => h("div.ka-edit-card.ka-essay-card",
      h("span.ka-essay-statement", `„${p.statement_ka}“`),
      h("span.ka-edit-meta", h("span", `${p.author_ka} — „${p.work_title_ka}“`), h("span.chip", p.set_title_ka)),
      h("div.result-actions", { style: "margin-top:auto" },
        h("button.btn.btn-primary.btn-sm", { type: "button", onclick: () => start(p.id) }, icon("pen"), "წერა"),
        h("a.btn.btn-sm", { href: `#/ka/reading/${p.reading_set}` }, "ტექსტი და კითხვები"))))),
    h("div.panel-title", { style: "margin-top:24px" }, "ჩემი თხზულებები"),
    data.essays.length
      ? h("div.ka-essay-mine", data.essays.map((e) => {
        const row = h("div.ka-essay-row",
          h("a.ka-essay-row-main", { href: `#/ka/essay/${e.id}` },
            h("span.ka-essay-row-title", `„${e.statement_ka}“`),
            h("span.ka-edit-meta",
              h(`span.chip${e.submitted ? ".is-good" : ".is-amber"}`, e.submitted ? "ჩაბარებული" : "მონახაზი"),
              h("span", `${e.words} სიტყვა · ${fmtDate(e.updated_at)}`),
              e.self_total !== null ? h("span.chip", `თვითშეფასება: ${e.self_total} / 34`) : null,
              e.ai_total !== null ? h("span.chip.is-info", `AI: ${e.ai_total} / 34`) : null)),
          h("button.btn.btn-ghost.btn-sm", { type: "button", title: "წაშლა", onclick: () => remove(e.id, row) }, icon("x")));
        return row;
      }))
      : h("p.hint", "ჯერ არაფერი დაგიწერია — აირჩიე თემა და დაიწყე."),
  ]);
}

// ---------------------------------------------------------------- one essay
export async function kaEssayView(root, { params, router, onProfileChanged }) {
  let e = await call("ka_essay_get", params.id);
  const passage = h("div.ka-read-passage.ka-essay-passage", e.passage_ka.split("\n\n").map((para) =>
    h("p", para.split("\n").flatMap((line, i) => (i ? [h("br"), line] : [line])))));
  const head = h("div.ka-edit-head",
    h("a.btn.btn-ghost.btn-sm", { href: "#/ka/essay" }, "← თხზულებები"),
    h("h1.ka-essay-title", `„${e.statement_ka}“`),
    h("p.lead", e.prompt ? `${e.prompt.task_ka} (ტექსტი: ${e.prompt.author_ka}, „${e.prompt.work_title_ka}“ — ${e.prompt.set_title_ka})` : ""));
  const body = h("div");
  append(root, [head, body]);

  const render = () => (e.submitted ? renderReview() : renderEditor());

  // ------------------------------------------------------------ editor
  function renderEditor() {
    const area = h("textarea.ka-edit-area.ka-essay-area", { lang: "ka", spellcheck: "false", rows: 22,
      "aria-label": "თხზულების ტექსტი", placeholder: "შესავალი…\n\nტექსტის ანალიზი…\n\nაქტუალობა…\n\nდასკვნა…" });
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
      const w = countWords(area.value), s = countSentences(area.value), p = countParagraphs(area.value);
      stats.replaceChildren(...[
        h(`span.chip${w > 150 ? ".is-good" : ".is-warn"}`, `${w} სიტყვა`),
        h(`span.chip${s > 5 ? "" : ".is-warn"}`, `${s} წინადადება`),
        h(`span.chip${p >= 3 ? "" : ".is-amber"}`, `${p} აბზაცი`),
        w <= 150 ? h("span.ka-essay-ctx", "150 სიტყვამდე ნაშრომი ენობრივად არ ფასდება") : null].filter(Boolean));
    };
    const save = async () => {
      clearTimeout(saveTimer);
      if (!dirty || !root.isConnected) return;
      dirty = false;
      try {
        await call("ka_essay_save", e.id, area.value, timeMs);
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
      [["0", "ლიმიტის გარეშე"], ["45", "45 წუთი"], ["60", "60 წუთი"], ["90", "90 წუთი"]].map(([v, l]) => h("option", { value: v }, l)));

    const submitBtn = h("button.btn.btn-primary.btn-lg", { type: "button", onclick: async () => {
      const w = countWords(area.value);
      if (!w) { toast("თხზულება ცარიელია.", 3000); return; }
      if (!submitBtn.dataset.confirm) {
        submitBtn.dataset.confirm = "1";
        toast(w <= 150 ? `მხოლოდ ${w} სიტყვაა. ჩაბარების შემდეგ ტექსტი აღარ შეიცვლება — კიდევ ერთხელ დააჭირე, თუ მაინც ჩააბარებ.`
          : "ჩაბარების შემდეგ ტექსტი აღარ შეიცვლება. დასადასტურებლად კიდევ ერთხელ დააჭირე.", 5000);
        return;
      }
      submitBtn.disabled = true;
      try {
        clearInterval(clock);
        const res = await call("ka_essay_submit", e.id, area.value, timeMs);
        e = res;
        if (res.xp) toast(`+${res.xp} XP`, 2500);
        celebrateLevel(res);
        onProfileChanged?.();
        render();
      } catch (err) { toast(err.messageKa || "ვერ ჩაბარდა.", 4000); submitBtn.disabled = false; }
    } }, icon("check"), "ჩაბარება");

    body.replaceChildren(h("div.ka-read-layout",
      h("section.panel.ka-read-text", h("div.panel-title", "ტექსტი"), passage),
      h("div.ka-read-side",
        h("section.panel",
          h("div.ka-essay-bar", stats, h("span.ka-essay-bar-right", timer, limitSel)),
          area,
          h("div.setup-start", { style: "margin-top:12px" }, submitBtn, saved)),
        h("details.panel.ka-essay-tips", h("summary", "როგორ ავაგო თხზულება"),
          h("ul",
            h("li", "შესავალი: დებულების აზრი შენი სიტყვებით და შენი პოზიცია."),
            h("li", "ტექსტის ანალიზი: როგორ არის საკითხი წარმოჩენილი ნაწარმოებში — პერსონაჟები, ეპიზოდები, ავტორის დამოკიდებულება."),
            h("li", "აქტუალობა: რატომ არის საკითხი დღესაც მნიშვნელოვანი — მაგალითები ცხოვრებიდან, ისტორიიდან, სხვა წიგნებიდან."),
            h("li", "დასკვნა: მოკლედ შეაჯამე მსჯელობა."),
            h("li", "ყოველი ნაწილი — ცალკე აბზაცი (Enter). 150 სიტყვაზე მეტი; მსჯელობა 4–5 წინადადებაზე ვრცელი."))))));
    showStats();
    area.focus();
  }

  // ------------------------------------------------------------ review
  function renderReview() {
    const a = e.analysis;
    const levelIcon = { good: "check", warn: "alert", bad: "x" };
    const auto = h("section.panel",
      h("div.panel-title", "ავტომატური მინიშნებები"),
      h("p.hint", "ეს ქულა არ არის: პროგრამა ამოწმებს მხოლოდ იმას, რისი ამოცნობაც ზუსტად შეუძლია — მოცულობას, აგებას, ტექსტზე მითითებას და ცნობილ ენობრივ შეცდომებს."),
      h("div.ka-essay-stats",
        h(`span.chip${a.enough_words ? ".is-good" : ".is-warn"}`, `${a.words} სიტყვა`),
        h(`span.chip${a.gradable ? "" : ".is-warn"}`, `${a.sentences} წინადადება`),
        h("span.chip", `${a.paragraphs} აბზაცი`),
        h("span.chip", `დრო: ${fmtTime(e.time_ms)}`)),
      h("ul.ka-essay-notes", a.notes.map((n) => h(`li.is-${n.level}`, icon(levelIcon[n.level]), h("span", n.text_ka)))),
      a.refs_found.length ? h("p.ka-essay-ctx", "ტექსტზე მითითება: ", a.refs_found.join(", ")) : null,
      a.slips.length ? [h("div.panel-title", { style: "margin-top:12px" }, `ენობრივი შეცდომები (${a.slips.length})`),
        h("ul.ka-edit-extras", a.slips.map((x) => h("li",
          h("b.ka-wrong", x.found_ka), " → ", h("b", x.fix_ka), h("span", ` — ${x.why_ka} `),
          h("a", { href: `#/ka/language/${x.topic}` }, "წესი"),
          h("div.ka-essay-ctx", x.context_ka))))] : null,
      a.checks.length ? [h("div.panel-title", { style: "margin-top:12px" }, `შეამოწმე მძიმე (${a.checks.length})`),
        h("ul.ka-edit-extras", a.checks.map((x) => h("li", h("b", x.found_ka), h("span", ` — ${x.why_ka}`),
          h("div.ka-essay-ctx", x.context_ka))))] : null);

    // self-assessment
    const chosen = {};
    (e.self?.rows || []).forEach((r) => { if (r.chosen !== null) chosen[r.id] = r.chosen; });
    const totalEl = h("b.ka-essay-total");
    const recalc = () => {
      let t = 0;
      for (const c of e.criteria) {
        let p = chosen[c.id] ?? 0;
        if ((c.needs_150 && !a.enough_words) || !a.gradable) p = 0;
        t += p;
      }
      totalEl.textContent = `${t} / 34`;
    };
    const selfBox = h("section.panel.ka-essay-criteria-box",
      h("div.panel-title", "თვითშეფასება ოფიციალური კრიტერიუმებით"),
      h("p.hint", "წაიკითხე შენი ნაშრომი გამსწორებლის თვალით და თითოეულ კრიტერიუმში აირჩიე დონე. ",
        !a.enough_words ? "150 სიტყვამდე ნაშრომში VIII–X კრიტერიუმები 0 ქულაა. " : "",
        !a.gradable ? "4–5 წინადადებიანი ნაშრომი არ სწორდება — ყველა კრიტერიუმი 0-ია. " : ""),
      h("div.ka-essay-criteria", e.criteria.map((c) => h("fieldset.ka-essay-crit",
        h("legend", h("b", `${c.id}. ${c.name_ka}`), h("span.ka-essay-ctx", ` (0–${c.max})`)),
        c.levels.map((lv) => {
          const input = h("input", { type: "radio", name: `crit-${c.id}`, value: String(lv.points),
            checked: chosen[c.id] === lv.points ? true : null,
            onchange: () => { chosen[c.id] = lv.points; recalc(); } });
          return h("label.ka-essay-level", input, h("b", String(lv.points)), h("span", lv.text_ka));
        })))),
      h("div.setup-start", { style: "margin-top:12px" },
        h("button.btn.btn-primary", { type: "button", onclick: async () => {
          try {
            const res = await call("ka_essay_self_assess", e.id, chosen);
            e.self = res;
            toast(res.complete ? `თვითშეფასება შენახულია: ${res.total} / 34${res.xp ? ` · +${res.xp} XP` : ""}` : "შენახულია (ყველა კრიტერიუმი ჯერ არ არის შეფასებული).", 3500);
            celebrateLevel(res);
            onProfileChanged?.();
          } catch (err) { toast(err.messageKa || "ვერ შეინახა.", 4000); }
        } }, "შენახვა"), h("span", "ჯამი: ", totalEl)));
    recalc();

    // AI review
    const aiBox = h("section.panel.ka-essay-ai");
    const renderAi = () => {
      const st = e.ai_status;
      const r = e.ai;
      const btn = h("button.btn.btn-primary", { type: "button", onclick: async () => {
        btn.disabled = true;
        btn.textContent = "მიმდინარეობს… (შეიძლება ერთ წუთამდე)";
        try { e.ai = await call("ka_essay_ai_review", e.id); renderAi(); }
        catch (err) { toast(err.messageKa || "AI-შეფასება ვერ მოხერხდა.", 5000); renderAi(); }
      } }, r ? "AI-შეფასება თავიდან" : "AI-შეფასება");
      aiBox.replaceChildren(
        h("div.panel-title", "AI-შეფასება (სურვილისამებრ)"),
        !st.configured
          ? h("p.prose", "AI-შეფასებისთვის საჭიროა შენი Anthropic API გასაღები და ინტერნეტი. ",
            h("a", { href: "#/settings" }, "პარამეტრები → AI-შეფასება"))
          : h("p.hint", `ტექსტი, დებულება და ნაწარმოების მონაკვეთი გაიგზავნება Anthropic-ის სერვისზე (მოდელი: ${st.model}). `,
            "შეფასება სავარაუდოა — ის ოფიციალური გამსწორებლის შეფასება არ არის."),
        st.configured ? h("div.setup-start", btn) : null,
        r ? h("div.ka-essay-ai-result",
          h("div.ka-practice-stats", { style: "margin-top:12px" },
            h("div.summary-stat", h("b", `${r.total} / ${r.max}`), h("span", "AI-ს სავარაუდო ქულა")),
            e.self?.complete ? h("div.summary-stat", h("b", `${e.self.total} / 34`), h("span", "შენი თვითშეფასება")) : null),
          r.summary_ka ? h("p.prose", r.summary_ka) : null,
          h("table.ka-essay-ai-table", h("tbody", r.criteria.map((c) => h("tr",
            h("td", h("b", c.id)), h("td", c.name_ka), h("td.num", `${c.points} / ${c.max}`), h("td", c.comment_ka))))),
          r.errors.length ? [h("div.panel-title", { style: "margin-top:12px" }, `AI-ს მიერ ნაპოვნი შეცდომები (${r.errors.length})`),
            h("ul.ka-edit-extras", r.errors.map((x) => h("li", h("b.ka-wrong", x.quote), " → ", h("b", x.fix),
              x.kind ? h("span.chip", { style: "margin-left:6px" }, x.kind) : null, h("div.ka-essay-ctx", x.explain_ka))))] : null,
          r.strengths_ka.length ? [h("div.panel-title", { style: "margin-top:12px" }, "ძლიერი მხარეები"), h("ul", r.strengths_ka.map((x) => h("li", x)))] : null,
          r.improve_ka.length ? [h("div.panel-title", { style: "margin-top:12px" }, "რა გავაუმჯობესო"), h("ul", r.improve_ka.map((x) => h("li", x)))] : null,
          h("p.ka-essay-ctx", `მოდელი: ${r.model} · ${fmtDate(r.at)}`)) : null);
    };
    renderAi();

    body.replaceChildren(
      h("div.ka-read-layout",
        h("div.ka-read-side",
          h("section.panel", h("div.panel-title", `ჩემი თხზულება · ჩაბარდა ${fmtDate(e.submitted_at)}`),
            h("div.ka-edit-text.ka-essay-text", e.text),
            h("div.result-actions", { style: "margin-top:12px" },
              e.prompt ? h("button.btn", { type: "button", onclick: async () => {
                const n = await call("ka_essay_start", e.prompt.id); router.go(`/ka/essay/${n.id}`);
              } }, icon("pen"), "ახალი ვერსია") : null)),
          h("details.panel", h("summary", "ტექსტი"), passage)),
        h("div.ka-read-side", auto)),
      selfBox, aiBox);
  }

  render();
}
