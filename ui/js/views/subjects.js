// Phase 13: the subject chooser shown when the app opens (and from the sidebar).
// Mathematics and Georgian can be opened; future subjects are shown honestly as "coming later".

import { call } from "../bridge.js";
import { h } from "../dom.js";

const STATUS_KA = { ready: "მზადაა", building: "ეტაპობრივად ივსება", planned: "მალე" };

/** Full-screen chooser. Resolves the chosen subject (dict) via onChosen. */
export async function renderSubjectChooser(onChosen, { profileName = "" } = {}) {
  const data = await call("list_subjects");
  const error = h("p.form-error", { role: "alert" });
  const ask = h("input#ask-subject", { type: "checkbox", checked: data.ask_on_start });
  ask.addEventListener("change", async () => {
    try { await call("save_settings", { ask_subject_on_start: ask.checked }); } catch { /* non-critical */ }
  });

  const choose = async (subject) => {
    error.textContent = "";
    try {
      onChosen(await call("select_subject", subject.id));
    } catch (err) {
      error.textContent = err.messageKa;
    }
  };

  const card = (s) => {
    const current = s.id === data.current;
    const el = h(s.available ? "button.subject-card" : "div.subject-card.is-planned", {
      ...(s.available ? { type: "button", onclick: () => choose(s) } : { "aria-disabled": "true" }),
      dataset: { subject: s.id },
      ...(current ? { "aria-current": "true" } : {}),
    },
      h("div.subject-mark", s.mark),
      h("div.subject-body",
        h("div.subject-name", s.name_ka),
        h("p.subject-desc", s.description_ka),
        h("span.chip" + (s.status === "ready" ? ".is-good" : s.status === "building" ? ".is-amber" : ""), STATUS_KA[s.status]),
        current ? h("span.chip.subject-last", "ბოლოს გახსნილი") : null),
    );
    return el;
  };

  const page = h("div.chooser",
    h("div.chooser-inner",
      h("h1", profileName ? `გამარჯობა, ${profileName}! რას ისწავლი დღეს?` : "რას ისწავლი დღეს?"),
      h("p.lead", "აირჩიე საგანი. პროფილი, დონე, სერია და დღის მიზანი ყველა საგანს აქვს საერთო."),
      h("div.subject-grid", data.subjects.map(card)),
      error,
      h("label.chooser-ask", ask, h("span", "აპლიკაციის ყოველ გახსნაზე მკითხე, რომელი საგანი გავხსნა")),
    ));
  document.body.replaceChildren(page);
  (page.querySelector("button.subject-card[aria-current]") || page.querySelector("button.subject-card"))?.focus();
}
