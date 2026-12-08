// First launch: create the local profile. Shown full-screen, before the app shell.

import { call } from "../bridge.js";
import { h } from "../dom.js";
import { mathEl } from "../math.js";
import { env } from "../app-state.js";

const GOALS = [5, 10, 15, 20, 30];

export function renderWelcome(onDone) {
  let goal = 10;
  const name = h("input.input#name", { maxlength: 40, autocomplete: "off", placeholder: "მაგ. ნიკუშა" });
  const error = h("p.form-error", { role: "alert" });
  const goalButtons = h("div.goal-picker", { role: "radiogroup", "aria-label": "დღის მიზანი" },
    GOALS.map((g) => h("button.goal-option", {
      type: "button", role: "radio", "aria-checked": String(g === goal), dataset: { goal: g },
      onclick: (e) => {
        goal = g;
        for (const b of goalButtons.children) b.setAttribute("aria-checked", String(Number(b.dataset.goal) === g));
        e.currentTarget.focus();
      },
    }, h("b", String(g)), h("span", ({ 5: "მსუბუქი", 10: "ჩვეულებრივი", 15: "აქტიური", 20: "ინტენსიური", 30: "მარათონი" })[g]))));

  const submit = async (e) => {
    e.preventDefault();
    error.textContent = "";
    try {
      await call("create_profile", name.value, goal);
      onDone();
    } catch (err) {
      error.textContent = err.messageKa;
      name.focus();
    }
  };

  const page = h("div.welcome",
    h("form.welcome-card", { onsubmit: submit },
      h("div.brand-mark.big", "∑"),
      h("h1", "მოგესალმები MathOS-ში"),
      h("p.lead", env.web ? "ეს შენი პირადი სასწავლო სივრცეა. პროგრესი შენს ანგარიშზე ინახება — ნებისმიერი მოწყობილობიდან შესვლისას იგივე დაგხვდება."
        : "ეს შენი პირადი მათემატიკის სივრცეა. აქ ყველაფერი შენს კომპიუტერში ინახება — ინტერნეტი არ სჭირდება."),
      h("div.field", h("label", { for: "name" }, "რა გქვია?"), name),
      h("div.field", h("label", "რამდენი ამოცანა გინდა ამოხსნა დღეში?"), goalButtons,
        h("span.hint", "მიზნის შეცვლა ნებისმიერ დროს შეგიძლია პარამეტრებში.")),
      error,
      h("button.btn.btn-primary.btn-lg", { type: "submit" }, "დაწყება"),
    ),
    h("div.welcome-aside", mathEl("\\sin^2\\alpha + \\cos^2\\alpha = 1", { display: true })),
  );
  document.body.replaceChildren(page);
  name.focus();
}
