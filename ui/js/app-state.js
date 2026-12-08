// Global UI state that reacts to settings.

import { setSoundEnabled } from "./sound.js";

/** Where the UI runs: { web: true } on the website (mathos.web), set from app_info at start-up. */
export const env = { web: false, account: null };

export function applySettings(settings) {
  document.documentElement.dataset.animations = settings.animations ? "on" : "off";
  document.documentElement.dataset.theme = settings.theme || "dark";
  setSoundEnabled(settings.sound);
}
