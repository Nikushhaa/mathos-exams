// Honest placeholder for sections that are scheduled for a later phase.
// It states what the section will do — no fake data.

import { h } from "../dom.js";
import { t } from "../i18n.js";

export function plannedView(phase, title, description, features) {
  return (root) => {
    root.append(h("div.panel.planned",
      h("span.chip.is-amber.phase-badge", t("phase.soon", { n: phase })),
      h("h1", title),
      h("p", description),
      h("ul", features.map((f) => h("li", f))),
    ));
  };
}
