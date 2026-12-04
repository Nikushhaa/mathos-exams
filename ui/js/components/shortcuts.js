// Keyboard shortcuts and the "?" help overlay.

import { h } from "../dom.js";

export const SHORTCUTS = [
  ["Ctrl + K", "ძიება"],
  ["Alt + H", "მთავარი"],
  ["Alt + L", "სასწავლო პროგრამა"],
  ["Alt + F", "ფორმულები"],
  ["Alt + P", "ვარჯიში"],
  ["Alt + D", "დღის დავალება"],
  ["Alt + R", "ფორმულების გამეორება"],
  ["Alt + E", "ეროვნული გამოცდა"],
  ["Alt + G", "პროგრესი"],
  ["Alt + M", "ჩემი შეცდომები"],
  ["Alt + C", "კალკულატორი"],
  ["Enter", "პასუხის შემოწმება / შემდეგი"],
  ["Space, 1–4", "ფორმულის ბარათი: პასუხი და შეფასება"],
  ["?", "ეს სია"],
];
const ROUTES = { h: "/home", l: "/learn", f: "/formulas", p: "/practice", d: "/daily", r: "/review", e: "/exam", g: "/progress", m: "/mistakes" };

// Georgian (Phase 13): only the sections that exist so far.
export const SHORTCUTS_KA = [
  ["Ctrl + K", "ძიება: ნაწარმოები, ავტორი, ტერმინი"],
  ["Alt + H", "მთავარი"],
  ["Alt + L", "ქართული ენა"],
  ["Alt + T", "ლიტერატურა"],
  ["Alt + E", "გამოცდის ფორმატი"],
  ["Alt + P", "ლიტერატურის ტესტები"],
  ["1–4", "ტესტში: პასუხის არჩევა"],
  ["?", "ეს სია"],
];
const ROUTES_KA = { h: "/ka", l: "/ka/language", t: "/ka/literature", e: "/ka/exam-format", p: "/ka/practice" };
// English (Phase 21): what exists so far.
export const SHORTCUTS_EN = [
  ["Ctrl + K", "ძიება: გრამატიკული საკითხი, დავალება"],
  ["Alt + H", "მთავარი"],
  ["Alt + L", "საგამოცდო პროგრამა"],
  ["Alt + E", "გამოცდის ფორმატი"],
  ["Alt + G", "გრამატიკა"],
  ["Alt + V", "ლექსიკა"],
  ["Alt + R", "კითხვა"],
  ["Alt + U", "გრამატიკული ტექსტი და დიალოგი"],
  ["Alt + W", "თხზულება"],
  ["Alt + X", "გამოცდის სიმულაცია"],
  ["1 – 4", "სავარჯიშოში: პასუხის არჩევა"],
  ["?", "ეს სია"],
];
const ROUTES_EN = { h: "/en", l: "/en/program", e: "/en/exam-format", g: "/en/grammar", v: "/en/vocabulary", r: "/en/reading", u: "/en/use", w: "/en/essay", x: "/en/exam" };
// History (h1–h8).
export const SHORTCUTS_HI = [
  ["Ctrl + K", "ძიება: საკითხი, პიროვნება, ტერმინი, თარიღი"],
  ["Alt + H", "მთავარი"],
  ["Alt + L", "საგამოცდო პროგრამა"],
  ["Alt + E", "გამოცდის ფორმატი"],
  ["Alt + B", "საკითხების ბარათები"],
  ["Alt + C", "ქრონოლოგია და პირები"],
  ["Alt + T", "დახურული დავალებები"],
  ["Alt + M", "ისტორიული რუკა"],
  ["Alt + A", "მოვლენის ანალიზი"],
  ["Alt + S", "წყაროს ანალიზი"],
  ["Alt + X", "გამოცდის სიმულაცია"],
  ["Alt + P", "პროგრესი"],
  ["1 – 4", "სავარჯიშოში: პასუხის არჩევა"],
  ["?", "ეს სია"],
];
const ROUTES_HI = { h: "/hi", l: "/hi/program", e: "/hi/exam-format", b: "/hi/cards", c: "/hi/chronology", t: "/hi/tests", m: "/hi/map", a: "/hi/event", s: "/hi/source", x: "/hi/exam", p: "/hi/progress" };
// Geography (g1–g8).
export const SHORTCUTS_GEO = [
  ["Ctrl + K", "ძიება: საკითხი, ტერმინი, რუკა, დავალება"],
  ["Alt + H", "მთავარი"],
  ["Alt + L", "საგამოცდო პროგრამა"],
  ["Alt + E", "გამოცდის ფორმატი"],
  ["Alt + B", "საკითხების ბარათები"],
  ["Alt + D", "ტერმინები და რიცხვები"],
  ["Alt + M", "რუკა და ნომენკლატურა"],
  ["Alt + T", "დახურული დავალებები"],
  ["Alt + C", "გამოთვლები"],
  ["Alt + G", "თვალსაჩინოებები"],
  ["Alt + O", "ღია დავალებები (28–37)"],
  ["Alt + R", "საქართველოს რეგიონები"],
  ["Alt + X", "გამოცდის სიმულაცია"],
  ["Alt + P", "პროგრესი"],
  ["1 – 4", "სავარჯიშოში: პასუხის არჩევა"],
  ["?", "ეს სია"],
];
const ROUTES_GEO = { h: "/geo", l: "/geo/program", e: "/geo/exam-format", b: "/geo/cards", d: "/geo/terms", m: "/geo/map", t: "/geo/tests",
  c: "/geo/calc", g: "/geo/charts", o: "/geo/open", r: "/geo/regions", x: "/geo/exam", p: "/geo/progress" };
// Physics (f1–f8).
export const SHORTCUTS_PH = [
  ["Ctrl + K", "ძიება: საკითხი, ფორმულა, ტერმინი, დავალება"],
  ["Alt + H", "მთავარი"],
  ["Alt + L", "საგამოცდო პროგრამა"],
  ["Alt + E", "გამოცდის ფორმატი"],
  ["Alt + B", "საკითხების ბარათები"],
  ["Alt + F", "ფორმულები, ერთეულები, ტერმინები"],
  ["Alt + M", "შესაბამისობის დავალებები (36–37)"],
  ["Alt + T", "დახურული დავალებები"],
  ["Alt + C", "ამოცანები"],
  ["Alt + G", "გრაფიკები და ნახაზები"],
  ["Alt + O", "ამოცანები 38–41"],
  ["Alt + X", "გამოცდის სიმულაცია"],
  ["Alt + P", "პროგრესი"],
  ["1 – 5", "სავარჯიშოში: პასუხის არჩევა"],
  ["?", "ეს სია"],
];
const ROUTES_PH = { h: "/ph", l: "/ph/program", e: "/ph/exam-format", b: "/ph/cards", f: "/ph/drill", m: "/ph/matching", t: "/ph/tests",
  c: "/ph/calc", g: "/ph/graphs", o: "/ph/problems", x: "/ph/exam", p: "/ph/progress" };
const LISTS = { georgian: [SHORTCUTS_KA, ROUTES_KA], english: [SHORTCUTS_EN, ROUTES_EN], history: [SHORTCUTS_HI, ROUTES_HI],
  geography: [SHORTCUTS_GEO, ROUTES_GEO], physics: [SHORTCUTS_PH, ROUTES_PH] };
let activeSubject = "math";

function showHelp(subjectId = activeSubject) {
  const list = (LISTS[subjectId] || [SHORTCUTS])[0];
  if (document.querySelector(".shortcuts")) return;
  const el = h("div.shortcuts", { role: "dialog", "aria-modal": "true", "aria-label": "კლავიშების კომბინაციები" },
    h("div.shortcuts-card",
      h("h2", "კლავიშების კომბინაციები"),
      h("dl", list.map(([k, v]) => [h("dt", h("kbd", k)), h("dd", v)])),
      h("button.btn.btn-primary", { type: "button", onclick: () => el.remove() }, "დახურვა")));
  el.addEventListener("click", (e) => { if (e.target === el) el.remove(); });
  document.body.append(el);
  el.querySelector("button").focus();
}

export function installShortcuts(router, calculator, subjectId = "math") {
  activeSubject = subjectId;
  const routes = (LISTS[subjectId] || [null, ROUTES])[1];
  window.addEventListener("keydown", (e) => {
    const typing = e.target.closest?.("input, textarea, select, [contenteditable]");
    if (e.key === "Escape") { document.querySelector(".shortcuts")?.remove(); return; }
    if (e.altKey && !e.ctrlKey && !e.metaKey) {
      const key = (e.code.startsWith("Key") ? e.code.slice(3) : e.key).toLowerCase();
      if (key === "c" && calculator) { e.preventDefault(); calculator.toggle(); return; }
      if (routes[key] && !document.body.classList.contains("exam-mode")) { e.preventDefault(); router.go(routes[key]); }
      return;
    }
    if (!typing && e.key === "?") { e.preventDefault(); showHelp(); }
  });
}

export { showHelp };
