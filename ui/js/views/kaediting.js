// Georgian text editing (Phase 17 = Georgian stage 5): the list (#/ka/editing) and the editor
// (#/ka/editing/:id). The student rewrites a text with seeded errors; the server compares the rewrite with
// the corrected text and explains every error.

import { call } from "../bridge.js";
import { append, h, meter, toast } from "../dom.js";
import { icon } from "../icons.js";
import { celebrate } from "../components/celebrate.js";
import { play } from "../sound.js";

const LEVEL_KA = { 1: "მარტივი", 2: "საშუალო", 3: "რთული" };
const KIND_CLS = { morph: "is-info", syntax: "is-amber", punct: "", style: "is-warn" };

// ---------------------------------------------------------------- list
export async function kaEditingListView(root) {
  const data = await call("ka_editing_list");
  const exam = data.exam;
  append(root, [
    h("div.page-head", h("h1", "ტექსტის რედაქტირება"),
      h("p.lead", exam ? exam.description_ka : "")),
    h("div.notice", h("div",
      h("strong", `გამოცდაზე — ${exam ? exam.points : 16} ქულა. `),
      ...(exam ? exam.rules_ka.map((r) => r + " ") : []),
      "აქ ტექსტები აპისთვის არის დაწერილი: თითოეულში შეცდომებია ჩადებული, შემოწმებისას ნახავ, რა გაასწორე, ",
      "რა გამოგრჩა და სად შეცვალე ის, რაც სწორი იყო.")),
    h("div.ka-practice-stats", { style: "margin-top:16px" },
      h("div.summary-stat", h("b", String(data.texts.length)), h("span", "ტექსტი")),
      h("div.summary-stat", h("b", String(data.texts.reduce((n, t) => n + t.errors, 0))), h("span", "შეცდომა სულ")),
      h("div.summary-stat", h("b", String(data.texts.filter((t) => t.attempts).length)), h("span", "ნაცადი")),
      h("div.summary-stat", h("b", String(data.done)), h("span", "უშეცდომოდ გასწორებული"))),
    h("div.ka-edit-list", data.texts.map((t) => h("a.ka-edit-card", { href: `#/ka/editing/${t.id}` },
      h("span.ka-edit-title", t.title_ka),
      h("span.ka-edit-meta",
        h("span.chip", LEVEL_KA[t.level]), h("span", `${t.words} სიტყვა · ${t.errors} შეცდომა`)),
      h("span.ka-edit-best", t.best === null ? "ჯერ არ გიცდია"
        : [meter(t.best / t.errors), ` საუკეთესო: ${t.best} / ${t.errors}`])))),
  ]);
}

// ---------------------------------------------------------------- editor
export async function kaEditingView(root, { params, onProfileChanged }) {
  const t = await call("ka_editing_text", params.id);
  let mode = "edit";
  let started = Date.now();
  let checking = false;

  const area = h("textarea.ka-edit-area", { lang: "ka", spellcheck: "false", rows: 16,
    "aria-label": "შენი გასწორებული ტექსტი" });
  area.value = t.text_ka;
  const original = h("div.panel.ka-edit-original", { hidden: true },
    h("div.panel-title", "ტექსტი შეცდომებით"), h("div.ka-edit-text", t.text_ka));
  const hint = h("p.hint.ka-edit-hint", { hidden: true },
    `ტექსტში ${t.error_count} შეცდომაა: `,
    Object.entries(t.kind_counts).filter(([, n]) => n).map(([k, n]) => `${t.kinds[k]} — ${n}`).join(", "), ".");
  const modeSeg = h("div.segmented", { role: "tablist", "aria-label": "რეჟიმი" });
  const result = h("div.ka-edit-result");
  const checkBtn = h("button.btn.btn-primary.btn-lg", { type: "button", onclick: () => submit() }, icon("check"), "შემოწმება");

  const setMode = (m) => {
    if (m === mode) return;
    if (area.value.trim() && area.value !== t.text_ka && !confirmReset()) return;
    mode = m;
    area.value = m === "exam" ? "" : t.text_ka;
    original.hidden = m !== "exam";
    started = Date.now();
    renderMode();
    area.focus();
  };
  const confirmReset = () => {
    toast("რეჟიმის შესაცვლელად ჯერ დააჭირე „თავიდან“ — ასე შენი ტექსტი შემთხვევით არ წაიშლება.", 3500);
    return false;
  };
  const renderMode = () => modeSeg.replaceChildren(...[["edit", "ტექსტის გასწორება"], ["exam", "გამოცდის რეჟიმი (გადაწერა)"]].map(([v, label]) =>
    h("button.seg", { type: "button", "aria-pressed": String(v === mode), onclick: () => setMode(v) }, label)));
  renderMode();

  const reset = () => {
    area.value = mode === "exam" ? "" : t.text_ka;
    result.replaceChildren();
    started = Date.now();
    area.focus();
  };

  async function submit() {
    if (checking) return;
    if (!area.value.trim()) { toast("ჯერ გადაწერე ტექსტი — ველი ცარიელია.", 3000); return; }
    checking = true;
    checkBtn.disabled = true;
    try {
      const res = await call("ka_editing_check", t.id, area.value, mode, Date.now() - started);
      renderResult(res);
      play(res.fixed === res.total && !res.extra_count ? "correct" : "wrong");
      if (res.level?.leveled_up) celebrate(`ახალი დონე: ${res.level.level}!`, "ასე გააგრძელე", "level");
      onProfileChanged?.();
      result.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (err) {
      toast(err.messageKa || "შემოწმება ვერ მოხერხდა.", 4000);
    } finally {
      checking = false;
      checkBtn.disabled = false;
    }
  }

  area.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); submit(); }
  });

  function renderResult(r) {
    const byIndex = new Map(r.errors.map((e) => [e.index, e]));
    const corrected = h("div.ka-edit-text.ka-edit-corrected", r.pieces.map((p) => {
      if (p.e === undefined) return p.t;
      const e = byIndex.get(p.e);
      return h(`mark.ka-fix.${e.fixed ? "is-ok" : "is-miss"}`, { title: e.fixed ? "გაასწორე" : `იყო: ${e.wrong_ka}` },
        p.t.trim() ? p.t : "∅", h("sup", String(p.e + 1)));
    }));
    result.replaceChildren(h("section.panel.ka-edit-summary",
      h("h2", "შედეგი"),
      h("div.ka-practice-stats",
        h("div.summary-stat", h("b", `${r.fixed} / ${r.total}`), h("span", "გასწორებული შეცდომა")),
        h("div.summary-stat", h("b", String(r.extra_count)), h("span", "ზედმეტი ცვლილება")),
        h("div.summary-stat", h("b", String(r.total - r.fixed)), h("span", "გამორჩენილი")),
        h("div.summary-stat", h("b", `+${r.xp}`), h("span", "XP"))),
      h(`p.ka-edit-msg${r.complete ? "" : ".ka-wrong"}`, r.message_ka),
      r.exam ? h("p.ka-edit-exam", h("b", `გამოცდის სქემით: ${r.exam.points} / ${r.exam.max} ქულა`), " — ",
        r.exam.groups.map((g) => `${g.name_ka}: ${g.points}/${g.max}`).join("; "), ".",
        h("span.ka-essay-ctx", " ", r.exam.note_ka)) : null,
      h("div.ka-edit-kinds", Object.entries(r.kinds).filter(([, v]) => v.total).map(([k, v]) =>
        h(`span.chip.${KIND_CLS[k] || ""}`.replace(/\.$/, ""), `${t.kinds[k]}: ${v.fixed} / ${v.total}`))),
      h("div.panel-title", { style: "margin-top:16px" }, "სწორი ტექსტი"),
      h("p.hint", "მწვანე — გაასწორე, წითელი — გამოგრჩა (∅ — აქ ზედმეტი ნიშანი ან სიტყვა უნდა წაშლილიყო)."),
      corrected,
      h("div.panel-title", { style: "margin-top:16px" }, "შეცდომები და წესები"),
      h("ol.ka-edit-errors", r.errors.map((e) => h(`li.${e.fixed ? "is-ok" : "is-miss"}`,
        h("div.ka-edit-err-head",
          icon(e.fixed ? "check" : "x"),
          ...(e.kind === "punct" || !/[\u10D0-\u10FF]/.test(e.wrong_ka + e.right_ka)
            ? [h("span.ka-wrong", e.wrong_ctx_ka), " → ", h("b", e.right_ctx_ka)]
            : [h("span.ka-wrong", e.wrong_ka), " → ", h("b", e.right_ka)]),
          e.alts_ka.length ? h("span.hint", ` (ან: ${e.alts_ka.join("; ")})`) : null,
          h(`span.chip.${KIND_CLS[e.kind] || ""}`.replace(/\.$/, ""), e.kind_ka)),
        e.tried ? h("div.ka-edit-yours", "შენ დაწერე: ", h("span.ka-wrong", e.yours_ka)) : null,
        h("div.ka-edit-explain", e.explain_ka,
          e.route ? [" ", h("a", { href: "#" + e.route }, `წესი: ${e.topic_title_ka}`)] : null)))),
      r.extras.length ? [h("div.panel-title", { style: "margin-top:16px" }, "ზედმეტი ცვლილებები"),
        h("p.hint", "ამ ადგილებში ტექსტი სწორი იყო. გამოცდაზე ასეთი ცვლილება, თუ ის შეცდომაა, ქულას აკლებს."),
        h("ul.ka-edit-extras", r.extras.map((x) => h("li",
          h("span", "იყო: "), h("b", x.was_ka), h("span", " → შენთან: "), h("b.ka-wrong", x.now_ka),
          h("div.hint", "…", x.context_ka, "…"))))] : null,
      h("div.result-actions",
        h("button.btn", { type: "button", onclick: () => { result.replaceChildren(); area.focus(); } }, "კიდევ ვცდი"),
        t.next ? h("a.btn.btn-primary", { href: `#/ka/editing/${t.next}` }, "შემდეგი ტექსტი", icon("arrow")) : null,
        h("a.btn", { href: "#/ka/editing" }, "ყველა ტექსტი"))));
  }

  append(root, [
    h("div.ka-edit-head",
      h("a.btn.btn-ghost.btn-sm", { href: "#/ka/editing" }, "← ტექსტები"),
      h("h1", t.title_ka),
      h("div.ka-edit-meta", h("span.chip", LEVEL_KA[t.level]),
        t.best !== null ? h("span.chip.is-good", `საუკეთესო: ${t.best} / ${t.error_count}`) : null,
        h("button.btn.btn-ghost.btn-sm", { type: "button", onclick: () => { hint.hidden = !hint.hidden; } }, "მინიშნება"))),
    h("p.lead.ka-edit-lead", "გაასწორე მორფოლოგიურ-ორთოგრაფიული, სინტაქსური, პუნქტუაციური შეცდომები და სტილისტური ხარვეზები. ",
      "შინაარსი არ შეცვალო. შემოწმება — ღილაკით ან Ctrl+Enter."),
    hint,
    h("section.panel",
      modeSeg,
      h("p.hint", { style: "margin:8px 0" }, "„გამოცდის რეჟიმში“ ველი ცარიელია: მთელი ტექსტი თვითონ უნდა გადაწერო, როგორც გამოცდაზე."),
      original,
      area,
      h("div.setup-start", { style: "margin-top:12px" }, checkBtn,
        h("button.btn", { type: "button", onclick: reset }, "თავიდან"),
        t.last_answer ? h("button.btn.btn-ghost", { type: "button", onclick: () => { area.value = t.last_answer; area.focus(); } },
          "ჩემი ბოლო პასუხი") : null)),
    result,
    h("div.ka-prevnext", { style: "margin-top:16px" },
      t.prev ? h("a.btn.btn-ghost", { href: `#/ka/editing/${t.prev}` }, "← წინა ტექსტი") : h("span"),
      t.next ? h("a.btn.btn-ghost", { href: `#/ka/editing/${t.next}` }, "შემდეგი ტექსტი →") : h("span")),
  ]);
}
