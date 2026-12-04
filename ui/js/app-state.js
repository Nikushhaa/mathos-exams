// Global UI state that reacts to settings.

import { setSoundEnabled } from "./sound.js";

export function applySettings(settings) {
  document.documentElement.dataset.animations = settings.animations ? "on" : "off";
  document.documentElement.dataset.theme = settings.theme || "dark";
  setSoundEnabled(settings.sound);
}
