// Application bootstrap: first-run onboarding, then the shell, HUD and routes.

import { call, isUnloading, reportError } from "./bridge.js";
import { h } from "./dom.js";
import { icon } from "./icons.js";
import { loadStrings, t } from "./i18n.js";
import { Router } from "./router.js";
import { applySettings, env } from "./app-state.js";
import { createSearch } from "./components/search.js";
import { createHud } from "./components/hud.js";
import { createCalculator } from "./components/calculator.js";
import { installShortcuts, showHelp } from "./components/shortcuts.js";
import { homeView } from "./views/home.js";
import { learnView, topicView } from "./views/learn.js";
import { formulasView, formulaView } from "./views/formulas.js";
import { settingsView } from "./views/settings.js";
import { achievementsView } from "./views/achievements.js";
import { searchView } from "./views/search.js";
import { practiceSessionView, practiceSetupView } from "./views/practice.js";
import { progressView } from "./views/progress.js";
import { mistakesView } from "./views/mistakes.js";
import { reviewView } from "./views/review.js";
import { dailyView } from "./views/daily.js";
import { examReportView, examRunView, examView } from "./views/exam.js";
import { renderWelcome } from "./views/welcome.js";
import { renderSubjectChooser } from "./views/subjects.js";
import { kaEditingListView, kaEditingView } from "./views/kaediting.js";
import { kaReadingListView, kaReadingView } from "./views/kareading.js";
import { kaEssayListView, kaEssayView } from "./views/kaessay.js";
import { kaExamListView, kaExamView, kaProgressView } from "./views/kaexam.js";
import { enExamFormatView, enHomeView, enProgramView, enSoonView } from "./views/english.js";
import { enGrammarTopicView, enGrammarView, enPracticeSessionView } from "./views/engrammar.js";
import { enTask4View, enVocabThemeView, enVocabView } from "./views/envocab.js";
import { enReadingListView, enReadingTextView } from "./views/enreading.js";
import { enUseListView, enUseView } from "./views/enuse.js";
import { enEssayListView, enEssayView } from "./views/enessay.js";
import { enExamListView, enExamView, enProgressView } from "./views/enexam.js";
import { phCardView, phCardsView, phDrillView, phExamFormatView, phHomeView, phMatchingListView, phMatchingView, phPracticeView,
  phProgramView } from "./views/physics.js";
import { phExamListView, phExamView, phProblemListView, phProblemView, phProgressView } from "./views/phopen.js";
import { geoExamListView, geoExamView, geoOpenListView, geoOpenView, geoProgressView, geoRegionsView } from "./views/geoopen.js";
import { geoCardView, geoCardsView, geoExamFormatView, geoHomeView, geoMapListView, geoMapView, geoPracticeView, geoProgramView,
  geoSoonView } from "./views/geography.js";
import { hiExamListView, hiExamView, hiOpenListView, hiOpenView, hiProgressView } from "./views/hiopen.js";
import { hiCardView, hiCardsView, hiChronoView, hiExamFormatView, hiHomeView, hiMapListView, hiMapView, hiProgramView, hiSoonView, hiTestsView } from "./views/history.js";
import { kaPracticeSessionView, kaPracticeSetupView } from "./views/kapractice.js";
import { kaAuthorView, kaExamFormatView, kaHomeView, kaLangTopicView, kaLanguageView, kaLiteratureView, kaReaderView, kaTermView, kaWorkView } from "./views/georgian.js";

window.addEventListener("error", (e) => reportError(e.message, `${e.filename}:${e.lineno}`));
window.addEventListener("unhandledrejection", (e) => {
  if (isUnloading()) { e.preventDefault(); return; }       // requests cut off by a reload are not errors
  reportError(e.reason?.stack || e.reason, "promise");
});

// Navigation model per subject: [route, i18n key or Georgian label, icon, available?]
// Mathematics uses the phase number in which a section shipped (all shipped by now).
const MATH_NAV = [
  ["nav.study", [
    ["/home", "nav.home", "home", 1],
    ["/learn", "nav.learn", "book", 1],
    ["/formulas", "nav.formulas", "sigma", 1],
  ]],
  ["nav.practice", [
    ["/practice", "nav.practice_mode", "target", 5],
    ["/daily", "nav.daily", "calendar", 9],
    ["/exam", "nav.exam", "pen", 10],
    ["/review", "nav.review", "repeat", 9],
  ]],
  ["nav.me", [
    ["/progress", "nav.progress", "chart", 7],
    ["/mistakes", "nav.mistakes", "alert", 8],
    ["/achievements", "nav.achievements", "trophy", 3],
    ["/settings", "nav.settings", "gear", 1],
  ]],
];

const GEORGIAN_NAV = [
  ["nav.study", [
    ["/ka", "მთავარი", "home", true],
    ["/ka/language", "ქართული ენა", "book", true],
    ["/ka/literature", "ლიტერატურა", "pen", true],
    ["/ka/exam-format", "გამოცდის ფორმატი", "target", true],
  ]],
  ["nav.practice", [
    ["/ka/language-practice", "ენის სავარჯიშოები", "pen", true],
    ["/ka/practice", "ლიტერატურის ტესტები", "check", true],
    ["/ka/editing", "ტექსტის რედაქტირება", "pen", true],
    ["/ka/reading", "წაკითხულის გააზრება", "eye", true],
    ["/ka/essay", "თხზულება", "book", true],
    ["/ka/exam", "გამოცდის სიმულაცია", "clock", true],
  ]],
  ["nav.me", [
    ["/ka/progress", "პროგრესი", "chart", true],
    ["/achievements", "nav.achievements", "trophy", true],
    ["/settings", "nav.settings", "gear", true],
  ]],
];

const ENGLISH_NAV = [
  ["nav.study", [
    ["/en", "მთავარი", "home", true],
    ["/en/program", "საგამოცდო პროგრამა", "book", true],
    ["/en/exam-format", "გამოცდის ფორმატი", "target", true],
    ["/en/grammar", "გრამატიკა", "pen", true],
    ["/en/vocabulary", "ლექსიკა", "book", true],
  ]],
  ["nav.practice", [
    ["/en/reading", "კითხვა", "eye", true],
    ["/en/use", "გრამატიკული ტექსტი და დიალოგი", "check", true],
    ["/en/essay", "თხზულება", "pen", true],
    ["/en/exam", "გამოცდის სიმულაცია", "clock", true],
  ]],
  ["nav.me", [
    ["/en/progress", "პროგრესი", "chart", true],
    ["/achievements", "nav.achievements", "trophy", true],
    ["/settings", "nav.settings", "gear", true],
  ]],
];
const HISTORY_NAV = [
  ["nav.study", [
    ["/hi", "მთავარი", "home", true],
    ["/hi/program", "საგამოცდო პროგრამა", "book", true],
    ["/hi/exam-format", "გამოცდის ფორმატი", "target", true],
    ["/hi/cards", "საკითხების ბარათები", "book", true],
  ]],
  ["nav.practice", [
    ["/hi/chronology", "ქრონოლოგია და პირები", "clock", true],
    ["/hi/tests", "დახურული დავალებები", "check", true],
    ["/hi/map", "ისტორიული რუკა", "eye", true],
    ["/hi/event", "მოვლენის ანალიზი", "pen", true],
    ["/hi/source", "წყაროს ანალიზი", "book", true],
    ["/hi/exam", "გამოცდის სიმულაცია", "clock", true],
    ["/hi/progress", "პროგრესი", "chart", true],
  ]],
  ["nav.me", [
    ["/achievements", "nav.achievements", "trophy", true],
    ["/settings", "nav.settings", "gear", true],
  ]],
];
const GEOGRAPHY_NAV = [
  ["nav.study", [
    ["/geo", "მთავარი", "home", true],
    ["/geo/program", "საგამოცდო პროგრამა", "book", true],
    ["/geo/exam-format", "გამოცდის ფორმატი", "target", true],
    ["/geo/cards", "საკითხების ბარათები", "book", true],
  ]],
  ["nav.practice", [
    ["/geo/terms", "ტერმინები და რიცხვები", "clock", true],
    ["/geo/map", "რუკა და ნომენკლატურა", "eye", true],
    ["/geo/tests", "დახურული დავალებები", "check", true],
    ["/geo/calc", "გამოთვლები", "calc", true],
    ["/geo/charts", "თვალსაჩინოებები", "chart", true],
    ["/geo/open", "ღია დავალებები (28–37)", "pen", true],
    ["/geo/regions", "საქართველოს რეგიონები", "book", true],
    ["/geo/exam", "გამოცდის სიმულაცია", "clock", true],
    ["/geo/progress", "პროგრესი", "chart", true],
  ]],
  ["nav.me", [
    ["/achievements", "nav.achievements", "trophy", true],
    ["/settings", "nav.settings", "gear", true],
  ]],
];
const PHYSICS_NAV = [
  ["nav.study", [
    ["/ph", "მთავარი", "home", true],
    ["/ph/program", "საგამოცდო პროგრამა", "book", true],
    ["/ph/exam-format", "გამოცდის ფორმატი", "target", true],
    ["/ph/cards", "საკითხების ბარათები", "book", true],
  ]],
  ["nav.practice", [
    ["/ph/drill", "ფორმულები, ერთეულები, ტერმინები", "calc", true],
    ["/ph/matching", "შესაბამისობა (36–37)", "target", true],
    ["/ph/tests", "დახურული დავალებები", "check", true],
    ["/ph/calc", "ამოცანები", "pen", true],
    ["/ph/graphs", "გრაფიკები და ნახაზები", "chart", true],
    ["/ph/problems", "ამოცანები 38–41", "pen", true],
    ["/ph/exam", "გამოცდის სიმულაცია", "clock", true],
    ["/ph/progress", "პროგრესი", "chart", true],
  ]],
  ["nav.me", [
    ["/achievements", "nav.achievements", "trophy", true],
    ["/settings", "nav.settings", "gear", true],
  ]],
];
const NAV_BY_SUBJECT = { georgian: GEORGIAN_NAV, english: ENGLISH_NAV, history: HISTORY_NAV, geography: GEOGRAPHY_NAV, physics: PHYSICS_NAV };
const PREFIX_BY_SUBJECT = { georgian: "/ka", english: "/en", history: "/hi", geography: "/geo", physics: "/ph" };

// Honest placeholders for Georgian sections that arrive in later stages.
const GEORGIAN_SOON = {
};

function kaSoonView(root, { params }) {
  if (params.what === "tests") { location.hash = "#/ka/practice"; return; }   // shipped in Phase 15
  if (params.what === "editing") { location.hash = "#/ka/editing"; return; }  // shipped in Phase 17
  if (params.what === "essay") { location.hash = "#/ka/essay"; return; }      // shipped in Phase 19
  if (params.what === "exam") { location.hash = "#/ka/exam"; return; }        // shipped in Phase 20
  const item = GEORGIAN_SOON[params.what];
  if (!item) { location.hash = "#/ka"; return; }
  const [title, stage, features] = item;
  root.append(h("div.panel.planned",
    h("span.chip.is-amber.phase-badge", `ქართული — ${stage}`),
    h("h1", title),
    h("p", "ეს ნაწილი ჯერ მზადდება და მომდევნო ეტაპებზე დაემატება:"),
    h("ul", features.map((f) => h("li", f)))));
}

const label = (key) => (key.startsWith("nav.") ? t(key) : key);

function buildShell(phase, subject) {
  const links = [];
  const nav = NAV_BY_SUBJECT[subject.id] || MATH_NAV;
  const sidebar = h("nav.sidebar", { "aria-label": "მთავარი მენიუ" },
    h("div.brand", h("div.brand-mark", subject.mark),
      h("div.brand-text", h("div.brand-name", t("app.name")), h("div.brand-sub", subject.tagline_ka))),
    h("button.subject-switch", { type: "button", title: "საგნის შეცვლა", onclick: () => switchSubject() },
      h("span", subject.short_ka), h("small", "შეცვლა")),
    nav.map(([group, items]) => [
      h("div.nav-group-label", t(group)),
      items.map(([path, key, ic, avail]) => {
        const soon = typeof avail === "number" ? avail > phase : !avail;
        const a = h("a.nav-link", { href: "#" + path, dataset: { path },
          title: soon ? `${label(key)} — მალე` : label(key) },
          icon(ic), h("span", label(key)),
          soon ? h("span.soon") : null);
        links.push(a);
        return a;
      }),
    ]),
    h("div.sidebar-foot", env.web ? [h("a", { href: "#/settings" }, env.account?.email || "ანგარიში"), ` · ${env.account?.plan === "paid" ? "PAID" : "FREE"}`]
      : "ოფლაინ რეჟიმი · მონაცემები შენს კომპიუტერშია"),
  );

  const main = h("main.main#main", { tabindex: "-1" });
  const shell = h("div.shell",
    h("a.skip-link", { href: "#main", onclick: (e) => { e.preventDefault(); main.focus(); } }, "მთავარ შინაარსზე გადასვლა"),
    sidebar,
    h("header.topbar", h("div#search-slot"), h("div.topbar-tools#tools"), h("div.hud#hud")),
    main);

  const markActive = (rawPath) => {
    const path = /^\/ka\/(work|author|term|read)\//.test(rawPath) ? "/ka/literature" : rawPath;   // detail pages belong to their list
    // the longest matching link wins ("/ka/literature" over "/ka")
    const best = links.filter((a) => path === a.dataset.path || path.startsWith(a.dataset.path + "/"))
      .sort((x, y) => y.dataset.path.length - x.dataset.path.length)[0];
    for (const a of links) {
      if (a === best) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
  };
  return { shell, main, markActive };
}

// Opening another subject reloads the page with ?subject=… so every listener starts clean.
function switchSubject() {
  location.href = `${location.pathname}?choose=1`;
}

function startShell(info, subject) {
  document.body.dataset.subject = subject.id;
  const { shell, main, markActive } = buildShell(info.phase, subject);
  document.body.replaceChildren(shell);
  const hud = createHud(shell.querySelector("#hud"), subject.home);
  const calculator = subject.id === "math" ? createCalculator() : null;
  shell.querySelector("#tools").append(calculator ? calculator.button : "",
    h("button.hud-chip", { type: "button", title: "კლავიშების კომბინაციები (?)", "aria-label": "კლავიშების კომბინაციები",
      onclick: () => showHelp(subject.id) }, "?"));
  if (calculator) document.body.append(calculator.panel);

  const onProfileChanged = (full = false) => {
    if (full) { location.href = location.pathname; return; } // full restart after import/reset
    hud.refresh();
  };

  const router = new Router(main, {
    home: subject.home,
    context: { onProfileChanged, subject },
    onNavigate: (_pattern, path) => {
      markActive(path); hud.refresh();
      main.focus({ preventScroll: true });        // screen readers start reading the new page
    },
  });
  installShortcuts(router, calculator, subject.id);
  for (const text of info.notices_ka || []) {           // e.g. database restored from a snapshot
    const dlg = h("div.shortcuts", { role: "alertdialog", "aria-modal": "true" },
      h("div.shortcuts-card", h("h2", "შეტყობინება"), h("p.prose", text),
        h("button.btn.btn-primary", { type: "button", style: "margin-top:16px", onclick: () => dlg.remove() }, "გასაგებია")));
    document.body.append(dlg);
  }
  shell.querySelector("#search-slot").replaceWith(createSearch(router, subject.id));

  router
    .add("/home", homeView)
    .add("/learn", learnView)
    .add("/learn/:id", topicView)
    .add("/formulas", formulasView)
    .add("/formulas/:id", formulaView)
    .add("/achievements", achievementsView)
    .add("/search", searchView)
    .add("/settings", settingsView)
    .add("/practice", practiceSetupView)
    .add("/practice/:id", practiceSessionView)
    .add("/daily", dailyView)
    .add("/exam", examView)
    .add("/exam/:id", examRunView)
    .add("/exam/report/:rid", examReportView)
    .add("/review", reviewView)
    .add("/progress", progressView)
    .add("/mistakes", mistakesView)
    .add("/ka", kaHomeView)
    .add("/ka/language", kaLanguageView)
    .add("/ka/literature", kaLiteratureView)
    .add("/ka/work/:id", kaWorkView)
    .add("/ka/author/:id", kaAuthorView)
    .add("/ka/term/:term", kaTermView)
    .add("/ka/read/:id", kaReaderView)
    .add("/ka/exam-format", kaExamFormatView)
    .add("/ka/practice", kaPracticeSetupView)
    .add("/ka/language-practice", (root, ctx) => kaPracticeSetupView(root, { ...ctx, area: "lang" }))
    .add("/ka/language/:id", kaLangTopicView)
    .add("/ka/practice/:id", kaPracticeSessionView)
    .add("/ka/language-practice/:id", (root, ctx) => kaPracticeSessionView(root, { ...ctx, area: "lang" }))
    .add("/ka/editing", kaEditingListView)
    .add("/ka/editing/:id", kaEditingView)
    .add("/ka/reading", kaReadingListView)
    .add("/ka/reading/:id", kaReadingView)
    .add("/ka/essay", kaEssayListView)
    .add("/ka/essay/:id", kaEssayView)
    .add("/ka/exam", kaExamListView)
    .add("/ka/exam/:id", kaExamView)
    .add("/ka/progress", kaProgressView)
    .add("/ka/soon/:what", kaSoonView)
    .add("/en", enHomeView)
    .add("/en/program", enProgramView)
    .add("/en/exam-format", enExamFormatView)
    .add("/en/grammar", enGrammarView)
    .add("/en/grammar/session/:id", enPracticeSessionView)
    .add("/en/grammar/:id", enGrammarTopicView)
    .add("/en/vocabulary", enVocabView)
    .add("/en/vocabulary/session/:id", enPracticeSessionView)
    .add("/en/vocabulary/texts/:id", enTask4View)
    .add("/en/vocabulary/:id", enVocabThemeView)
    .add("/en/reading", enReadingListView)
    .add("/en/reading/:id", enReadingTextView)
    .add("/en/use", enUseListView)
    .add("/en/use/:id", enUseView)
    .add("/en/essay", enEssayListView)
    .add("/en/essay/:id", enEssayView)
    .add("/en/exam", enExamListView)
    .add("/en/exam/:id", enExamView)
    .add("/en/progress", enProgressView)
    .add("/en/soon/:what", enSoonView)
    .add("/hi", hiHomeView)
    .add("/hi/program", hiProgramView)
    .add("/hi/exam-format", hiExamFormatView)
    .add("/hi/cards", hiCardsView)
    .add("/hi/cards/:id", hiCardView)
    .add("/hi/chronology", hiChronoView)
    .add("/hi/chronology/session/:id", enPracticeSessionView)
    .add("/hi/tests", hiTestsView)
    .add("/hi/tests/session/:id", enPracticeSessionView)
    .add("/hi/map", hiMapListView)
    .add("/hi/map/:id", hiMapView)
    .add("/hi/event", (root, ctx) => hiOpenListView(root, { ...ctx, kind: "event" }))
    .add("/hi/event/:id", (root, ctx) => hiOpenView(root, { ...ctx, kind: "event" }))
    .add("/hi/source", (root, ctx) => hiOpenListView(root, { ...ctx, kind: "source" }))
    .add("/hi/source/:id", (root, ctx) => hiOpenView(root, { ...ctx, kind: "source" }))
    .add("/hi/exam", hiExamListView)
    .add("/hi/exam/:id", hiExamView)
    .add("/hi/progress", hiProgressView)
    .add("/geo", geoHomeView)
    .add("/geo/program", geoProgramView)
    .add("/geo/exam-format", geoExamFormatView)
    .add("/geo/cards", geoCardsView)
    .add("/geo/cards/:id", geoCardView)
    .add("/geo/terms", (root, ctx) => geoPracticeView(root, ctx, "terms"))
    .add("/geo/terms/session/:id", enPracticeSessionView)
    .add("/geo/tests", (root, ctx) => geoPracticeView(root, ctx, "tests"))
    .add("/geo/tests/session/:id", enPracticeSessionView)
    .add("/geo/calc", (root, ctx) => geoPracticeView(root, ctx, "calc"))
    .add("/geo/calc/session/:id", enPracticeSessionView)
    .add("/geo/charts", (root, ctx) => geoPracticeView(root, ctx, "charts"))
    .add("/geo/charts/session/:id", enPracticeSessionView)
    .add("/geo/map", geoMapListView)
    .add("/geo/map/:id", geoMapView)
    .add("/geo/open", geoOpenListView)
    .add("/geo/open/:id", geoOpenView)
    .add("/geo/regions", geoRegionsView)
    .add("/geo/exam", geoExamListView)
    .add("/geo/exam/:id", geoExamView)
    .add("/geo/progress", geoProgressView)
    .add("/geo/soon/:what", geoSoonView)
    .add("/ph", phHomeView)
    .add("/ph/program", phProgramView)
    .add("/ph/exam-format", phExamFormatView)
    .add("/ph/cards", phCardsView)
    .add("/ph/cards/:id", phCardView)
    .add("/ph/drill", phDrillView)
    .add("/ph/drill/session/:id", enPracticeSessionView)
    .add("/ph/tests", (root, ctx) => phPracticeView(root, ctx, "tests"))
    .add("/ph/tests/session/:id", enPracticeSessionView)
    .add("/ph/calc", (root, ctx) => phPracticeView(root, ctx, "calc"))
    .add("/ph/calc/session/:id", enPracticeSessionView)
    .add("/ph/matching", phMatchingListView)
    .add("/ph/matching/:id", phMatchingView)
    .add("/ph/graphs", (root, ctx) => phPracticeView(root, ctx, "graphs"))
    .add("/ph/graphs/session/:id", enPracticeSessionView)
    .add("/ph/problems", phProblemListView)
    .add("/ph/problems/:id", phProblemView)
    .add("/ph/exam", phExamListView)
    .add("/ph/exam/:id", phExamView)
    .add("/ph/progress", phProgressView)
    .add("/hi/soon/:what", hiSoonView);

  // A route of the other subject (e.g. an old bookmark) opens this subject's home instead.
  const path = location.hash.slice(1).split("?")[0];
  const routeSubject = Object.keys(PREFIX_BY_SUBJECT).find((id) => path === PREFIX_BY_SUBJECT[id] || path.startsWith(PREFIX_BY_SUBJECT[id] + "/")) || "math";
  const shared = ["/settings", "/achievements", "/search"].some((p) => path === p || path.startsWith(p + "/"));
  if (!path || (!shared && routeSubject !== subject.id)) location.hash = "#" + subject.home;
  router.resolve();
}

async function boot() {
  try {
    await loadStrings("ka");
  } catch (err) {
    if (isUnloading()) return;
    throw err;
  }
  let info;
  try {
    info = await call("app_info");
    env.web = Boolean(info.web);
    env.account = info.web || null;
    applySettings(await call("get_settings"));
  } catch (err) {
    document.body.replaceChildren(h("div.notice.is-error", { style: "margin:40px" }, err.messageKa || t("error.generic")));
    return;
  }
  const params = new URLSearchParams(location.search);
  const open = (subject) => {
    history.replaceState(null, "", location.pathname + "#" + subject.home);   // no hashchange → one render
    startShell({ ...info, has_profile: true }, subject);
  };
  const choose = async () => {
    let name = "";
    try { name = (await call("get_profile")).name; } catch { /* greeting is optional */ }
    renderSubjectChooser(open, { profileName: name });
  };
  if (!info.has_profile) {
    renderWelcome(choose);
    return;
  }
  if (params.get("choose") || info.ask_subject_on_start) {
    await choose();
    return;
  }
  const { subjects } = await call("list_subjects");
  const subject = subjects.find((s) => s.id === info.subject && s.available) || subjects.find((s) => s.id === "math");
  if (!location.hash || location.hash === "#") location.hash = "#" + subject.home;
  startShell(info, subject);
}

boot();
