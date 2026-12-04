// UI strings live in ui/i18n/<lang>.json — never hard-coded in views.

let strings = {};

export async function loadStrings(lang = "ka") {
  const res = await fetch(`i18n/${lang}.json`);
  strings = await res.json();
}

/** t("phase.soon", {n: 5}) → "ფაზა 5". Missing keys show the key (visible in testing). */
export function t(key, vars = null) {
  let s = strings[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}
