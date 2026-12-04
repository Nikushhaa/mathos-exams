// Level-up / mission-complete celebration: a short overlay, skipped when animations are off.

import { h } from "../dom.js";
import { icon } from "../icons.js";
import { play } from "../sound.js";

export function celebrate(title, sub, kind = "level") {
  play(kind === "level" ? "level" : "done");
  if (document.documentElement.dataset.animations === "off") return;
  const sparks = Array.from({ length: 14 }, (_, i) => {
    const s = h("i.spark");
    s.style.setProperty("--a", `${(360 / 14) * i}deg`);
    s.style.setProperty("--d", `${70 + (i % 3) * 22}px`);
    return s;
  });
  const el = h("div.celebrate", { role: "status", "aria-live": "polite" },
    h("div.celebrate-card", h("div.celebrate-burst", sparks, icon(kind === "level" ? "star" : "trophy")),
      h("b", title), sub ? h("span", sub) : null));
  const close = () => { el.classList.add("is-out"); setTimeout(() => el.remove(), 250); };
  el.addEventListener("click", close);
  document.body.append(el);
  setTimeout(close, 2600);
}
