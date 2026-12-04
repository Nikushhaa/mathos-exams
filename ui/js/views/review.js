// Formula review (#/review): flashcards with spaced repetition.

import { call } from "../bridge.js";
import { append, h, toast } from "../dom.js";
import { icon } from "../icons.js";
import { mathEl } from "../math.js";

function dueText(iso) {
  if (!iso) return "";
  const ms = new Date(iso) - Date.now();
  if (ms <= 0) return "ახლა";
  const hrs = Math.round(ms / 3600000);
  if (hrs < 1) return `${Math.max(1, Math.round(ms / 60000))} წუთში`;
  if (hrs < 24) return `${hrs} საათში`;
  return `${Math.round(hrs / 24)} დღეში`;
}

export async function reviewView(root, { onProfileChanged }) {
  let q = await call("review_queue");
  let reviewed = 0, remembered = 0;

  const head = h("div.page-head", h("div", h("h1", "ფორმულების გამეორება"),
    h("p", "ბარათზე წერია კითხვა — ჯერ თავად გაიხსენე ფორმულა, მერე ნახე პასუხი და პატიოსნად შეაფასე. " +
      "რაც გიჭირს, უფრო ხშირად დაბრუნდება; რაც კარგად იცი — უფრო იშვიათად.")));
  const stage = h("div.review-stage");
  const statsBar = h("div.review-stats");
  append(root, [head, statsBar, stage]);

  const renderStats = () => {
    const s = q.stats;
    statsBar.replaceChildren(
      h("span", h("b", String(s.due)), " გასამეორებელი"),
      h("span", h("b", String(s.total)), " ბარათი სიაში"),
      h("span", h("b", String(s.learned)), " ნასწავლი (3+ წარმატებული)"),
      h("span", h("b", String(s.done_today)), " დღეს გამეორებული"),
    );
  };

  const addNew = async (btn) => {
    btn.disabled = true;
    q = await call("review_add_new", 5);
    if (!q.added.length) toast("ახალი ბარათები ამ თემებისთვის აღარ არის.");
    next();
  };

  const emptyState = () => {
    const s = q.stats;
    const addBtn = h("button.btn.btn-primary", { type: "button" }, icon("sigma"), "5 ახალი ბარათის დამატება");
    addBtn.addEventListener("click", () => addNew(addBtn));
    stage.replaceChildren(h("div.panel.empty-state",
      h("div.empty-icon", icon("check")),
      h("h2", reviewed ? `მზადაა! გაიმეორე ${reviewed} ბარათი` : s.total ? "ახლა გასამეორებელი არაფერია" : "გამეორების სია ჯერ ცარიელია"),
      h("p", reviewed ? `გაიხსენე ${remembered} / ${reviewed}. ` : "",
        s.next_due ? `შემდეგი ბარათი დაბრუნდება ${dueText(s.next_due)}.` :
          "ბარათები სიაში ემატება, როცა ფორმულის გვერდს გახსნი, ან აქედან — შენი თემებისთვის."),
      h("div.result-actions", addBtn, h("a.btn", { href: "#/formulas" }, "ფორმულების ბიბლიოთეკა"))));
  };

  const showCard = (card) => {
    const answer = h("div.flash-answer", { hidden: true },
      mathEl(card.answer_latex, { display: true, tag: "div" }),
      card.formula_latex !== card.answer_latex ? h("div.flash-full", "სრული ფორმულა: ", mathEl(card.formula_latex)) : null,
      h("a.flash-link", { href: `#/formulas/${card.formula_id}` }, "ბარათის გახსნა →"));
    const grades = h("div.grade-row", { hidden: true }, card.grades.map((g) => h("button.grade", {
      type: "button", class: `g-${g.grade}`, title: `შემდეგი გამეორება: ${g.next_ka}`,
      onclick: async () => {
        const r = await call("review_grade", card.formula_id, g.grade);
        reviewed += 1;
        if (g.grade > 0) remembered += 1;
        for (const a of r.new_achievements || []) toast(`მიღწევა: ${a.name_ka}`, 4000);
        if (r.learned && g.grade > 0 && card.reps === 2) toast(`„${card.name_ka}“ — ნასწავლია!`);
        onProfileChanged?.();
        q = await call("review_queue");
        next();
      } }, h("b", g.label_ka), h("small", g.next_ka))));
    const showBtn = h("button.btn.btn-primary.btn-lg", { type: "button" }, icon("eye"), "პასუხის ჩვენება");
    const reveal = () => { answer.hidden = false; grades.hidden = false; showBtn.hidden = true; grades.querySelector(".g-2")?.focus(); };
    showBtn.addEventListener("click", reveal);
    stage.replaceChildren(h("article.flashcard",
      h("div.flash-meta", card.is_new ? h("span.chip.is-amber", "ახალი") : h("span.chip", `გამეორება ${card.reps + 1}`),
        h("span.flash-name", card.name_ka)),
      h("p.flash-prompt", card.prompt_ka),
      card.prompt_latex ? mathEl(card.prompt_latex, { display: true, tag: "div", cls: "flash-q" }) : null,
      h("div.flash-actions", showBtn),
      answer,
      h("div.grade-label", { hidden: true }, "რამდენად კარგად გაიხსენე?"),
      grades,
      h("p.flash-keys", "კლავიშები: Space — პასუხი, 1–4 — შეფასება")));
    const label = stage.querySelector(".grade-label");
    showBtn.addEventListener("click", () => { label.hidden = false; });
    const onKey = (e) => {
      if (!stage.isConnected) { window.removeEventListener("keydown", onKey); return; }
      if (e.target.closest?.("input, textarea")) return;
      if (e.code === "Space" && !showBtn.hidden) { e.preventDefault(); reveal(); label.hidden = false; }
      const n = Number(e.key);
      if (!grades.hidden && n >= 1 && n <= 4) { window.removeEventListener("keydown", onKey); grades.children[n - 1].click(); }
    };
    window.addEventListener("keydown", onKey);
  };

  const next = () => {
    renderStats();
    if (q.cards.length) showCard(q.cards[0]);
    else emptyState();
  };
  next();
}
