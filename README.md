# MathOS — მათემატიკა და ქართული ეროვნული გამოცდისთვის

Personal learning desktop app for the Georgian Unified National Exams. Since v1.1 it holds several subjects:
mathematics (complete), Georgian language & literature (complete), English (complete except listening),
history (complete), geography (complete) and physics (complete). A subject chooser opens on start; profile, XP, streak and settings are shared.
Python + pywebview (native window on Edge WebView2) + vanilla HTML/CSS/JS + KaTeX + SQLite. Works fully offline.

Full design: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — stack, architecture, DB schema, UI map,
content format, generator & explanation design, mastery algorithm, 12-phase plan.
Change history: [`CHANGELOG.md`](CHANGELOG.md). Student guide (in Georgian): [`docs/USER_GUIDE_ka.md`](docs/USER_GUIDE_ka.md).

## Status: mathematics complete (12 phases) · Georgian complete · English complete except listening · history complete · geography complete · physics complete; website stage W1 (v1.25.0)

| Phase | What works |
|---|---|
| 1 — Foundation | content system (loader, validator, Georgian-aware search), 76-topic curriculum, 8 formula cards, answer-equivalence engine, desktop shell, build scripts |
| 2 — Database & profile | SQLite (WAL, versioned migrations), onboarding, name/daily goal, XP & levels, streak with 04:00 day boundary and streak freezes, study-time tracking, daily automatic snapshots (14 kept), JSON export / import, safe reset |
| 3 — Dashboard & HUD | "დღეს გირჩევთ" recommendation (weak topic → weak prerequisite first → next topic on the curriculum path), today's goal ring, streak / level / accuracy, weakest topics, continue learning, 7-day activity, mastery per section, achievements page, top-bar HUD |
| 4 — Formula library & search | 81 formula cards across all 10 sections (each: symbols, when to use, why it works, 3 worked examples, common mistakes, related cards, review prompt), library with section filter + live text filter, full search results page, Georgian-aware search, topic pages listing their formulas |
| 5 — Exercise system | 56 problem generators across all 10 sections, difficulty 1–6 (or adaptive), every answer verified by an independent second computation; practice setup (topic / section / mixed, count, time limit), problem player with live answer preview, math keys, 3 progressive hints, full step-by-step solution, "არასწორია. მოდი, ერთად გავარჩიოთ.", XP, summary with weak topics; answers recorded for mastery, streak, achievements and the mistake notebook |
| 6 — Explanations | wrong answers are diagnosed: 13 topic-specific misconception catalogues (fractions added across, percent from the wrong base, average of speeds, times added in work problems, cosine-term sign, sampling with replacement, unsorted median …) plus generic patterns (wrong sign, forgotten ½ or π, root not taken, complementary/supplementary angle, reciprocal, ×100, lost or extraneous root, swapped x; y) → "რატომ არის ეს არასწორი"; after a mistake the solution unfolds one step at a time; every solution also as a national-exam write-up (მოცემულია / საპოვნელია / ფორმულა / ამოხსნა / პასუხი) |
| 7 — Progress & statistics | progress page: overall mastery, solved/accuracy, study time, active days, topics started/mastered, best streak; problems per day (correct/wrong) and study minutes for 7 days / 30 days / all time (weekly buckets for long histories) with hover details and a table view; 26-week activity heatmap; mastery per section (click → its topics); accuracy per difficulty level; strongest/weakest topics; sortable topic table with mastery level, reliable difficulty, average time and "ივარჯიშე" |
| 8 — Mistake notebook | ჩემი შეცდომები: every wrong answer / viewed solution with the student's answer, the correct one and why it was wrong; filters (to fix / fixed / all, by section), "where you go wrong most"; full explanation and exam write-up re-created from the deterministic problem; retry the *exact* problem (a correct retry marks it fixed, no duplicates) or practise *similar* problems; practise only one topic's mistakes; personal notes; mark fixed / delete |
| 9 — Daily mission, formula review, achievements | დღის დავალება: a personal plan each day (open mistakes, weakest topics one step above their reliable level, the next curriculum topic, fading strong topics; basics for new students), progress on the dashboard, +50 XP bonus on completion, 14-day history; ფორმულების გამეორება: flashcards with spaced repetition (SM-2: again 10 min → 1 → 3 → ~7 → ~18 days…), cards added when a formula is opened or 5 at a time for your topics, keyboard (Space, 1–4); 7 new achievements (first mission, 7 missions, 10 mistakes fixed, 10 national-exam-level problems, 50 reviews, 10 formulas learned, 3-day streak) |
| 10 — National exam simulation | three formats (full: 30 questions / 150 min; short: 15 / 60; one-section test: 10 / 30) with three parts — multiple choice (1 pt), short answer (2 pt), hard problems (4 pt); topics weighted by exam frequency; multiple-choice distractors are typical mistakes; strict mode (no hints or solutions, free navigation, change answers, flag questions, server-side timer, auto-finish); report: score, band, comparison with the previous attempt, per part / per section / per topic, time analysis (slowest questions, unanswered), advice, every question with the full solution and "why it is wrong"; history of all exams |
| 11 — Polish | calculator panel (Alt+C; degrees/radians, √ π ^ ! lg ln log_2, exact + decimal result with Georgian comma, history; switched off during the exam simulation), optional feedback sounds, level-up / mission celebration, keyboard shortcuts (Alt+H/L/F/P/D/R/E/G/M, ? for the list), skip link and focus management, text contrast ≥ WCAG AA (tested), cached mastery so a year of history (6000 answers) loads in well under a second |
| 12 — Release | full regression (journey test through the whole API, export → import into a fresh installation, restart keeps everything, every endpoint survives malformed input), automatic repair of a damaged database from the newest healthy snapshot (the damaged file is kept) with a notice on start, WebView2 window with automatic browser fallback, installer checks WebView2 and closes a running MathOS before upgrading, Georgian user guide |
| 13 — Subjects + Georgian 1 | subject chooser on start (math and Georgian open; history, geography, physics, English shown as "coming"), "always ask" switch, subject switch in the sidebar, sidebar / search / shortcuts per subject; Georgian: the complete official **2026 NAEC exam program** (5 language sections with 39 items, 67 literary terms, 7 periods, 27 authors, 66 works with the program's notes such as "school abridged version", "VII chapter", "I and IV acts", included parts), **exam format** of the 2026 test (editing 16 + 10 reading questions + essay 34 = 60 points, 3 hours, rules), Georgian search; every list is checked against the official documents by tests |
| 14 — Georgian 2 | a **card for every one of the 66 works** (short summary, characters, theme, idea, artistic features, context, what to remember for the exam, sources), **27 author cards** (years, period, key facts), **definitions of all 67 literary terms**; a **reader** with 44 public-domain texts (authors who died more than 70 years ago — Wikisource and other open copies, source shown) with search and font size, and the student's own .md/.txt file for any work (kept only on their computer); 108 quotations, each checked word for word against the bundled text by the validator; works still under copyright get no text and no quotes |
| 15 — Georgian 3 | **literature tests**: 587 four-option questions — 220 hand-written on plot, characters, theme and idea, devices and context of every work, plus questions generated from the validated program and cards (author, kind of work, source of a verified quotation, term from its definition, work of a character, period); practice by work, author, topic, mixed, new questions or **"my mistakes"**; unknown and wrongly answered questions come first; first answer counts, XP and streak shared with mathematics, answers kept apart from mathematics statistics (schema v2, `ka_attempts`); progress per work on the setup page and the Georgian home; keys 1–4 |
| 16 — Georgian 4 | **language rules** for all 39 program items (lexicology, stylistics, morphology, syntax, punctuation) with examples and typical mistakes, and **156 language exercises** (2–4 options, explanation and a link to the rule after each answer); practice everything, a section, an item, or the language "my mistakes"; progress per item; search finds language items |
| 17 — Georgian 5 | **text editing** (exam task 1): 12 self-written texts with 108 seeded errors of all four kinds (morphological-orthographic, syntactic, punctuation, stylistic); the student corrects the text or, in exam mode, rewrites it from an empty field; the check aligns the rewrite with the corrected text word by word, shows the corrected text with every error marked fixed/missed, explains each error with a link to its rule, and lists changes made where there was no error; history and best result per text (schema v3, `ka_edits`), XP only for improvement |
| 18 — Georgian 6 | **reading comprehension** (exam tasks 2–11): 7 passages cut word for word from bundled public-domain program texts („ვეფხისტყაოსანი“ — the hunt, „ოთარაანთ ქვრივი“, „კაცია-ადამიანი?!“, „ალუდა ქეთელაური“, „მგზავრის წერილები“, „ჯაყოს ხიზნები“, „მერანი“) with 68 self-written four-option questions; text and questions side by side, all answers checked at once; every answer explained and the proving words highlighted in the text; options reshuffled for every try; option lengths balanced so the answer is not the longest one; best score per set (schema v4, `ka_reading`) |
| 19 — Georgian 7 | **essay** (exam task 12, 34 points): 7 prompts in the exam's format, each on a reading passage shown beside the editor; autosaved drafts, word / sentence / paragraph counters, timer with optional limit; after submission — automatic hints (the exam's formal rules: > 150 words, more than 4–5 sentences; paragraphs; reference to the text; relevance; reliably recognisable language slips with links to the rules; places to check a comma), **self-assessment by the ten official NAEC criteria** (2025 scheme: 2+2+6+5+3+3+1+3+5+4), optional **AI review** with the student's own Anthropic API key (validated, clamped, labelled as an estimate); versions per prompt (schema v5, `ka_essays`) |
| 20 — Georgian 8 | **exam simulation**: the whole July test in one 3-hour session with a running deadline (survives closing the app) — I. a text rewritten in full from an empty field, scored by the exam's scheme (8 + 2 + 6, a point per error left or added); II. choose one of two texts and answer its 10 questions; III. the essay on the chosen text, scored by the self-assessment (or the AI estimate) and added to the total whenever it exists; drafts autosaved; time running out finishes the exam; history of results (schema v6, `ka_exams`). **Progress page** (`/ka/progress`): literature and language by part and topic, best results per editing text and reading set, essays, the exams' totals as a chart. Editing practice now also shows the exam-scheme points |
| 21 — English 1 | **English opens** in the subject chooser: the official **2026 NAEC program for foreign languages** (level B1; reading, listening, writing and language skills; the English grammar list — 18 headings from nouns to spelling), the **test format** (7 tasks, 55 items, 70 points, 2 h 30 min: listening 8, paragraph matching 8, reading MC 8, vocabulary cloze 12, grammar cloze 12, dialogue 6, essay 16) and the essay's two criteria (Fluency 8, Accuracy 8, with bands) and rules (120–170 words, < 110 words scored low, names → 0); English home with the build plan, search, shortcuts; section anchors in routes now work |
| 22 — English 2 | **Grammar** (`/en/grammar`): one topic for each of the program's 18 grammar headings — rules in Georgian with English examples, typical mistakes (wrong → right) and 186 multiple-choice exercises with explanations (written for the app, labelled so); practice by topic, all topics, unseen or own mistakes (first answer counts, XP, streak; history in `en_attempts`, schema v7); progress per topic; links from the program and search |
| 23 — English 3 | **Vocabulary** (`/en/vocabulary`): 12 themes × 20 B1 words (Georgian meaning, part of speech, example sentence), practice English → Georgian and Georgian → English (520 generated items; distractors from the same theme never share a stem with the right meaning), 26 word families with 40 word-formation exercises, and **6 texts in the format of task 4** (12 gaps, 14 words A–N, two extra) graded with an explanation for each gap (`en_tasks`, schema v8); all written for the app; search finds words and themes |
| 24 — English 4 | **Reading** (`/en/reading`): 4 texts in the format of task 2 (six paragraphs A–F, 8 questions, every paragraph used) and 4 in the format of task 3 (8 questions, options A–D; right answers spread over A–D and not the longest option); every question has an evidence quote checked against the text, highlighted after checking with a Georgian explanation; results in `en_tasks`; texts written for the app, characters invented |
| 25 — English 5 | **Tasks 5 and 6** (`/en/use`): 6 grammar-cloze texts (12 gaps, options A–D, right answers spread evenly over A–D; each gap tagged with its grammar topic, and a wrong answer links to the rule) and 6 dialogues (6 gaps, sentences A–H, two extra; a sentence cannot be used twice); checked whole with an explanation per gap; results in `en_tasks`; written for the app |
| 26 — English 7–8 | **Essay** (`/en/essay`): 12 self-written opinion prompts, editor with the exam's word count (120–170; contractions and hyphenated words are one word), timer, useful linking language; after submitting: hints (length caps — < 110 words max 4, ≤ 60 max 2 per criterion; > 170 not read — opinion, linking words, repetition, possible names, reliable slips with links to the grammar rules), self-assessment by Fluency and Accuracy bands, optional AI review (same key as Georgian). **Exam simulation** (`/en/exam`): tasks 2–7 in one 150-minute session, 62 points (listening, 8 points, is not in the app — stage e6 skipped), least-used material, autosave, graded through the practice services; **progress** page (`/en/progress`). Schema v9 (`en_essays`, `en_exams`) |
| 27 — History 1 | **History opens** in the subject chooser: the official **2026 NAEC history program** (11 exam topics, 79 detailed items, text as in the document), the **test format** (60 points, 2 h 40 min: 35 closed tasks, historical map 6, analysis of an event 5 with its four parts and rules, written source 14; pass mark above 25 %), history home with the 8-stage plan, search over topics and items, shortcuts; search results of every subject now show their kind label |
| 28 — History 2–4 | **Topic cards** (`/hi/cards`) for all 11 exam topics: overview, key facts (141), dates (144, approximate ones marked), persons (91), terms (65); **chronology and persons** (`/hi/chronology`): 688 questions generated from the cards — date → event, event → date, which came first, order of three events, person ↔ role, term ↔ definition; distractor dates never overlap the right one; **closed questions** (`/hi/tests`): 85 hand-written A–D questions with explanations (exam tasks 1–35 style, not copied from NAEC tests); practice by topic / type / unseen / mistakes in the shared player (schema v10: `hi_attempts`, `hi_test_attempts`); search over persons, terms and dates; Alt+B/C/T |
| 29 — History 5 | **Historical map** (`/hi/map`, exam task 36): 9 schematic maps drawn for the app — Colchis and Kartli with Pompey's campaign, the Greco-Persian wars, Georgian kingdoms of the X century, Georgia under Tamar, Georgia in the second half of the XVIII century, the Georgian lands joining the Russian Empire (1801–1878), Napoleon's 1812 campaign, the southern Soviet–German front in 1942, Europe in the Cold War — each with a legend and six closed questions with explanations (54); coasts, rivers and present-day borders from Natural Earth (public domain), historical borders schematic and labelled so; map beside the questions or full width; best score, XP for improvement (schema v11: `hi_tasks`); Alt+M |
| 30 — History 6–8 | **Event analysis** (`/hi/event`, task 37): 12 events with the four official questions (cause/result 1, positive for whom + argument 1, negative 1, analogy with two arguments 2), NAEC's scoring rules, model answers; **written source** (`/hi/source`, task 38): 5 public-domain sources — Leonti Mroveli on Pharnavaz, Juansher on Vakhtang Gorgasali, Zhamtaaghmtsereli on Tbilisi in 1226, the 1918 Act of Independence and the 1991 Restoration Act (official texts from matsne.gov.ge) — each with a glossary and ten questions worth 14 points; after "check": model answers, an automatic first estimate from key elements, self-assessment (the score that counts) and an optional AI examiner; **exam simulation** (`/hi/exam`): 35 closed questions from every topic + map + event + source, 160 minutes, 60 points, autosave, deadline survives closing the app, results with every mistake and assessment of tasks 37–38; **progress** (`/hi/progress`); schema v12 (`hi_exams`); Alt+A/S/X/P |
| 31 — Geography 1 | **Geography opens** in the subject chooser: the official **2026 NAEC geography program** (the five skills checked; 4 sections — introduction, physical geography, human geography, geography of Georgia — with 20 topics and 62 items, text as in the document), the **test format** (59 points, 2 h 40 min: 27 closed questions + open tasks 28–37 worth 32, with the July 2025 test's composition and the scoring rules from NAEC's guide), home with the 8-stage plan, search over topics and items, Alt+H/L/E |
| 32 — Geography 2–6 | **Topic cards** for all 20 topics (overview, 157 facts, 113 terms, 62 key numbers) and 288 generated term/number questions; **map and nomenclature**: 9 contour maps with numbered objects (world oceans and continents, mountains, rivers and lakes, seas/straits/peninsulas, the largest countries; Georgia's relief, waters, 12 administrative units, protected areas) built from Natural Earth, six questions each; **114 closed questions** (tasks 1–27); **79 calculations** with worked solutions (scale, meridian distance, local/zone time, temperature/pressure with altitude, river slope, amplitude, density, natural increase, GDP per head, resource years, shares); **48 figure questions** (climate diagrams, pyramids, bar/line/pie charts on practice data); schema v13; Alt+B/D/M/T/C/G |
| 33 — Geography 7–8 | **Open tasks 28–37**: 32 tasks in the 2025 test's composition (topographic map, GDP per head, income graph, hazard maps, illustrated disasters, past landscapes from coordinates, pyramids, political map, energy with four diagrams, a region of Georgia), model answers, automatic first estimate, self-assessment and optional AI examiner; **regions of Georgia** — Tbilisi, 9 regions and Adjara with 2014 census population, official area, density, nature, economy, challenges; **exam simulation** (27 closed + one open task per position, 160 min, 59 points, autosave); **progress**; schema v14 (`geo_exams`); Alt+O/R/X/P |
| 34 — Physics 1–2 | **Physics opens**: the official **2026 NAEC physics program** (4 skills, 10 topics, 189 items), the **test format** (63 points, 3 h: 35 multiple choice with five options, 2 matching tasks, 4 problems with the solution shown; pass mark 16), **topic cards** with laws, 92 formulas (KaTeX), quantities with SI units, terms and constants, and a **drill** of 403 generated questions (formulas, units, terms, constants); schema v15; Alt+H/L/E/B/F |
| 35 — Physics 3–5 | **Matching tasks 36–37** (20: ten "how does it change" tasks derived in the explanations, ten quantity–unit tasks), scored as in the exam (correct columns − 1); **74 closed questions** with five options; **116 calculation problems** of 29 types with worked solutions; five-option player; schema v16; Alt+M/T/C |
| 36 — Physics 6–8 | **Graphs and diagrams**: 119 generated questions with SVG figures (motion graphs, forces, lever, lens, mirror, oscillation, wave, heating curve, p–V, gas processes, I(U), circuits, Φ(t)); **problems 38–41**: 24 problems written for the app with 1-point-step scoring schemes, self-assessment or AI examiner; **exam simulation** 63 points / 3 h with pass mark 16; **progress**; schema v17; Alt+G/O/X/P |

Correctness safeguards (run by `python -m mathos --validate` and by the tests):
* every worked example is recomputed (`check`) — a wrong answer key fails the build;
* every formula is verified by an **independent derivation** (`formula_checks`) at random points;
* every LaTeX string in every card is typeset by KaTeX in a headless browser test;
* every generator × difficulty is property-tested: the stored answer must agree with an independent
  recomputation (SymPy solve, coordinates, integrals, brute-force enumeration), problems are deterministic,
  Georgian, have 3 hints and step-by-step solutions, and all their LaTeX typesets.

The app itself runs a fast structural check at start-up (milliseconds); the full mathematical
verification (a few seconds, SymPy) runs in `--validate`, in the tests and in `build_windows.bat`.

## Build the Windows app (once)

Requirements: Windows 10/11, Python 3.11+ (python.org, tick "Add to PATH"). Optional: Inno Setup 6 for a real installer.

```bat
build_windows.bat
```

This creates a virtual env, validates content, runs tests, and builds `dist\MathOS\MathOS.exe`.
With Inno Setup installed you get `dist\MathOS-Setup-1.25.0.exe` (per-user install, Desktop + Start-menu icons);
without it, a Desktop shortcut to `MathOS.exe` is created. After that, just double-click **MathOS** on the Desktop.

## Website (stage W1)

The same app as a website with accounts — see **docs/WEB.md** (in Georgian). Locally:

```bat
pip install -r requirements-web.txt
python -m mathos.web serve --data C:\mathos-site
```

On a server with a domain: `docker compose up -d` (Caddy gets the HTTPS certificate; set the domain in `Caddyfile`).

## Update to a new version

Download the new `mathos-vX.Y.Z.zip` into **Downloads**, close MathOS and double-click **`update.bat`** in the MathOS folder
(or drag the zip onto it). It unpacks the zip over the program files, rebuilds `MathOS.exe` and keeps the Desktop icon.
Your progress is not touched.

Your progress lives in `%APPDATA%\MathOS\` (`mathos.db`, `settings.json`, `backups\`, `logs\`, `texts\` — your own Georgian text files) —
reinstalling or upgrading never touches it.

## Run from source (development)

```bat
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python -m mathos              :: native window
python -m mathos --dev        :: UI in your browser with DevTools (same Python API)
python -m mathos --validate   :: check all content files
python -m mathos --backup-now :: write a database snapshot
python -m pytest
```

## Adding content

* **Topic** → add an entry to `content/curriculum.json`.
* **Formula** → add `content/formulas/<category>/<id>.json` (copy an existing card). Every example needs a
  `check` list (`{"expr": "1/2*8*5", "equals": "20"}`) and every card needs `formula_checks`
  (`{"lhs": "a/b + c/d", "rhs": "(a*d + c*b)/(b*d)", "vars": {"a": [-9, 9], ...}}`).
* **Achievement** → `content/achievements.json`.
* **UI text** → `ui/i18n/ka.json`.

## Layout

```
mathos/      core/ (paths, config, clock, logging)  content/  mathcore/  data/ (db, migrations, repositories)
             services/ (profile, progression, mastery, stats, recommend, achievements, backup, dashboard)
             api.py  app.py  devserver.py
ui/          index.html, css/, js/ (bridge, router, components, views), i18n/, vendor/ (KaTeX, fonts)
content/     curriculum.json, achievements.json, formulas/**.json
tests/       pytest suite (unit + headless UI)
build/       PyInstaller spec, Inno Setup script, icon
docs/        ARCHITECTURE.md
```

Licenses: KaTeX (MIT), Noto Sans Georgian & JetBrains Mono (OFL) — see `ui/vendor/`.
