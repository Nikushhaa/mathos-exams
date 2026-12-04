// Top-bar HUD: streak + level/XP. Also runs the study-time heartbeat.

import { call } from "../bridge.js";
import { h, toast } from "../dom.js";
import { icon } from "../icons.js";

const HEARTBEAT_SECONDS = 30;
const IDLE_AFTER_MS = 2 * 60 * 1000;

export function createHud(slot, home = "/home") {
  const streak = h("a.hud-chip", { href: "#" + home, title: "დღე ზედიზედ" }, icon("flame"), h("span", "0"));
  const levelLabel = h("span", "დონე 1");
  const bar = h("i");
  const level = h("a.hud-chip.is-amber.hud-level", { href: "#/achievements", title: "დონე და გამოცდილება (XP)" },
    icon("star"), levelLabel, h("span.xp-bar", bar));
  slot.replaceChildren(streak, level);

  const render = (profile) => {
    if (!profile) return;
    streak.querySelector("span").textContent = String(profile.streak);
    streak.classList.toggle("is-hot", profile.studied_today);
    streak.title = profile.studied_today
      ? `${profile.streak} დღე ზედიზედ — დღევანდელი დღე ჩათვლილია`
      : `${profile.streak} დღე ზედიზედ — დღეს ჯერ არ გიმეცადინია`;
    const lv = profile.level;
    levelLabel.textContent = `დონე ${lv.level}`;
    bar.style.width = `${Math.round(lv.progress * 100)}%`;
    level.title = `${lv.xp} XP · შემდეგ დონემდე ${lv.next_level_at - lv.xp} XP`;
  };

  const refresh = async () => {
    try { render(await call("get_profile")); } catch { /* HUD is non-critical */ }
  };

  // Heartbeat: count study time only while the window is visible and the student is active.
  let lastInput = Date.now();
  for (const ev of ["mousemove", "keydown", "wheel", "pointerdown"]) {
    window.addEventListener(ev, () => { lastInput = Date.now(); }, { passive: true });
  }
  setInterval(async () => {
    if (document.visibilityState !== "visible" || Date.now() - lastInput > IDLE_AFTER_MS) return;
    try {
      const r = await call("heartbeat", HEARTBEAT_SECONDS);
      for (const a of r?.new_achievements || []) toast(`მიღწევა: ${a.name_ka}`, 4000);
      refresh();
    } catch { /* ignore */ }
  }, HEARTBEAT_SECONDS * 1000);

  refresh();
  return { refresh };
}
