# Changelog

## 1.25.0 — Website stage W1: the same app on the web, with accounts
- **`python -m mathos.web serve`** — the website: the same content, UI and services as the desktop app (which is unchanged).
  Sign-in / registration page (`/login`, Georgian); every user's data is a separate folder `users/<id>/` with its own
  database — the same layout as `%APPDATA%\MathOS`, so exports move between the site and the desktop app. Content is
  loaded once and shared (`ContentBundle`); idle users are closed (LRU).
- **Security**: scrypt password hashes; session tokens stored only as SHA-256 in an HttpOnly SameSite=Lax cookie
  (Secure + HSTS behind HTTPS); login rate limits; JSON-only, same-origin POSTs; 8 MB request limit; strict
  Content-Security-Policy, X-Frame-Options, nosniff; static files cannot leave `ui/`; admin rights only from the server's
  command line (`python -m mathos.web admin <email>`).
- **Web differences**: export downloads in the browser; the AI key belongs to the site (`MATHOS_AI_KEY` or
  `python -m mathos.web ai-key`) and is never shown; account panel in settings (plan, password change, sign out); texts
  say "saved in your account" instead of "on your computer".
- `Dockerfile`, `docker-compose.yml` + `Caddyfile` (automatic HTTPS), `requirements-web.txt` (sympy, waitress),
  `docs/WEB.md` (Georgian deployment guide). Tests: `tests/test_web.py` (16, incl. a browser sign-up flow); all pages
  of all subjects were opened on the site with the CSP active — no errors.
- Test fix: the English grammar browser test could press a key before the next question had rendered (it waited for the
  previous question) and failed at random; it now waits for the new question's buttons.

## 1.24.1 — Fixes after a full check
- **Exam bar** (all subjects' exam simulations): the sticky bar with the timer was offset by the header height inside the
  scrolling content area, so text showed above it while scrolling; it now stays pinned right under the top bar. Switching
  exam parts (and finishing) now scrolls the content back to the top (it scrolled the window, which never moves).
- **Sidebar**: subjects with a long menu (history, geography, physics) made the whole window scroll on screens about
  860 px tall or lower; the sidebar now scrolls on its own.
- **Physics graphs**: in a few x(t), p(h) and heating graphs a key point fell between grid lines (e.g. 36 m with a 10 m
  grid), so the value could only be guessed; now only numbers that lie on the grid are generated. New tests check every
  graph vertex and that every answer appears in its explanation.
- Exam: the choice of the second matching task can no longer fail if the remaining tasks share a topic.
- Small: a points chip in a question header no longer wraps.

## 1.24.0 — Phase 36: physics stages 6–8 (figures, problems 38–41, exam simulation) — physics complete
- **Graphs and diagrams** (`/ph/graphs`, Alt+G): 119 generated questions with a figure from all ten topics — x(t) and v(t)
  graphs (speed, acceleration, distance as area), force vectors on a grid, F(x) of a spring and the work of a force, a lever,
  p(h) of a liquid, x(t) of an oscillation and a wave, a mirror, a lens on a scaled axis, heating/melting T(Q), p–V work,
  the type of a gas process from its graph (p–V, V–T, p–T), I(U), circuit diagrams (series–parallel, ammeter, voltmeter)
  and Φ(t). Every number is readable on grid lines; five options and a worked explanation.
- **Problems 38–41** (`/ph/problems`, Alt+O): 24 problems written for the app (9 three-point problems for position 38,
  15 five-point problems for 39–41, all ten topics; six with figures), each with a scoring scheme in which every step is
  1 point, as in NAEC's guide. Write the solution → the scheme appears → score the steps yourself or ask the AI examiner
  (the key from settings). The automatic first estimate only looks for the final answer (also `2·10⁻⁴`, `3T₀`).
  All numeric answers are re-computed in the builder (`tools/ph_problems_build.py`).
- **Exam simulation** (`/ph/exam`, Alt+X): the whole test — 35 closed questions (two per topic, nine with a figure, six
  calculations), matching 36–37, problems 38–41 — 63 points, 3 hours, autosave, resume, time-out finish; pass mark 16
  points. Matching and problems are saved to the practice history; problem scores become final after self-assessment.
- **Progress** (`/ph/progress`, Alt+P): per topic — formulas, closed questions, calculations, figures; matching, problems
  and exam results. Physics cards link to figure questions and problems; search finds problems.
- Schema v17: `ph_graph_attempts`, `ph_exams`. Physics is marked ready in the subject chooser.

## 1.23.0 — Phase 35: physics stages 3–5 (matching 36–37, closed questions, calculation problems)
- **Matching tasks 36–37** (`/ph/matching`, Alt+M): 20 tasks in the test's format — six numbered items, six lettered
  options, a grid of 36 cells; an item may match several letters or none. Scored by NAEC's rule: correct columns − 1
  (max 5); a column counts only if it is exactly right. Ten "how does it change" tasks written for the app (capacitor
  connected to the source / with a dielectric, spring and simple pendulum, isothermal and isobaric gas, wire length,
  series → parallel, a particle in a magnetic field, uniformly accelerated motion) — every answer derived with a
  formula in the explanation; ten quantity–unit tasks generated from the cards (never two spellings of one unit in a
  list). NAEC's 2025 tasks are not reused. XP for improvement.
- **Closed questions** (`/ph/tests`, Alt+T — tasks 1–35): 74 questions written for the app, 7–8 per topic, five options
  each, with explanations.
- **Calculation problems** (`/ph/calc`, Alt+C): 116 generated problems from all ten topics (29 types — motion, braking,
  free fall, friction, the lift, collisions, energy, power, lever, pressure, Archimedes, waves, spring period, lenses,
  heat, gas laws, the first law, Ohm's law, resistors, Joule–Lenz, capacitors, Ampère's force, induction), five options,
  a worked solution with formula, substitution and result. Exact numbers; wrong options are typical mistakes.
- The shared player takes five options (keys 1–5). Physics cards link to their tests and problems. Schema v16:
  `ph_test_attempts`, `ph_calc_attempts`, `ph_tasks`.

## 1.22.0 — Phase 34: physics stages 1–2 (program, exam format, cards and drill)
- **Physics can be opened** (subject chooser / „შეცვლა“) — all six subjects are now available. Stage 2 of 8.
- **Program** (`/ph/program`): NAEC's "2026 წლის ერთიანი ეროვნული გამოცდების პროგრამა ფიზიკაში" — the four skills with their
  points and ten topics (kinematics … magnetic phenomena) with 189 items, the document's sentences ("its unit"
  joined to the item before; built by `tools/ph_program_build.py`).
- **Exam format** (`/ph/exam-format`): 63 points, 3 hours; 1–35 multiple choice with five options (1 point each),
  36–37 matching (5 points each, correct columns − 1), 38–41 problems with the solution shown (3 + 5 + 5 + 5);
  pass mark 25 % = 16 points (NAEC's physics guide). The 2025 test's matching and problem tasks are described in our
  own words.
- **Topic cards** (`/ph/cards`, Alt+B): for all 10 topics — overview, 70 laws and key statements, 92 formulas drawn
  with KaTeX (with what each one gives), 58 quantities with SI units, 60 terms, 12 constants. Written for the app.
- **Drill** (`/ph/drill`, Alt+F): 403 questions generated from the cards — what a formula gives / which formula gives
  a quantity, the SI unit of a quantity (and back, for units that belong to one quantity), terms, constants. Wrong
  options never offer another formula for the same quantity or the same term from another card. The shared player
  now draws `$…$` math.
- Search also finds formulas and terms. Schema v15: `ph_drill_attempts`.

## 1.21.0 — Phase 33: geography stages 7–8 (open tasks, regions, exam simulation) — geography complete
- **Open tasks 28–37** (`/geo/open`, Alt+O): 32 tasks in the composition of the July 2025 test, each worth that
  position's points — 28 topographic map (absolute height, azimuth, river fall), 29 GDP per head from two graphs,
  30 reading an income-distribution graph, 31 hazard maps (Sahel desertification, avalanches in Georgia), 32 schematic
  drawings of a tsunami, a volcanic eruption and a mudflow, 33 past landscapes from coordinates (Tassili rock art,
  Svalbard fossil leaves), 34 population pyramids, 35 the political map (North–South, border principles), 36 energy
  with four diagrams (8 points), 37 a region of Georgia (6 points). Written for the app; charts use practice data.
- Checking as in history: model answers, an automatic first estimate (key elements; numbers within tolerance — the
  calculation must be shown; sets of numbers; a letter), self-assessment (the score that counts) and the optional
  AI examiner (geography prompt). XP for improvement, once per attempt.
- **Regions of Georgia** (`/geo/regions`, Alt+R): Tbilisi, the nine regions and Adjara — centre, official area,
  2014 census population, density, nature, economy, why the economy is where it is, challenges; each with its task 37
  (the region highlighted on a map built from Natural Earth's admin-1 layer). Abkhazia is occupied and was not counted
  by the 2014 census, so it has no data row.
- **Exam simulation** (`/geo/exam`, Alt+X): 27 closed questions (one from each of the 20 topics, 4 calculations,
  3 figure questions) + one open task of every position 28–37 (the least used), 160 minutes, 59 points; autosave; the
  deadline survives closing the app; results list every closed mistake and assess the open tasks there. NAEC's
  geography guide gives no pass mark, so none is shown.
- **Progress** (`/geo/progress`, Alt+P): topics, calculations and figures, maps, open tasks, exam chart.
- Schema v14: `geo_exams`. The geography subject card now says "ready".

## 1.20.0 — Phase 32: geography stages 2–6 (cards, maps, closed questions, calculations, figures)
- **Topic cards** (`/geo/cards`, Alt+B): all 20 program topics, grouped by the four program sections — a short
  overview, key facts (157), terms (113) and key numbers (62). Self-written from standard textbook facts; Georgian
  population figures from the 2014 census (Geostat); where sources differ (peak heights, river lengths) the card gives
  a rounded value or the range. The card links straight to its practice and maps.
- **Terms and numbers** (`/geo/terms`, Alt+D): 288 questions generated from the cards — what a term means, which term
  fits a definition, what a key number stands for; wrong options never repeat the same term from another card.
- **Map and nomenclature** (`/geo/map`, Alt+M): 9 contour maps with numbered objects and six questions each (54) —
  oceans and continents, mountain systems, great rivers and lakes, seas/straits/peninsulas, the ten largest countries,
  and Georgia: relief, inland waters, the 12 administrative units, protected areas. Coasts, lakes, big rivers,
  country and Georgian region borders from Natural Earth (public domain, including the admin-1 layer for the regions);
  smaller Georgian rivers schematic and labelled so. The build checks every marker (on land / in the sea / on its
  river / inside its country or region). Same page as the history map task; best score, XP for improvement.
- **Closed questions** (`/geo/tests`, Alt+T — exam tasks 1–27): 114 self-written A–D questions, 4–7 per topic,
  each with an explanation.
- **Calculations** (`/geo/calc`, Alt+C): 79 tasks in 8 groups — map scale (three directions), distance along a
  meridian (111 km per degree, also across the equator), local time (4 minutes per degree) and zone time, temperature
  with altitude (≈6 °C per km) and relative height, pressure and height (1 mm per 10.5 m), river fall and slope,
  annual amplitude and daily mean, density, natural increase (‰), GDP per head, resource years, shares. Every answer
  has a worked solution; wrong options are the typical mistakes (factor of 10, wrong direction, sum vs difference).
- **Figures** (`/geo/charts`, Alt+G): 48 questions on figures drawn for the app — climate diagrams of five climate
  types (equatorial, Mediterranean, monsoon, temperate continental, a southern-hemisphere station), population
  pyramids, bar, line and pie charts. The data are made up for practice and say so on every figure.
- Search also finds terms (with the card) and maps. Home shows all practice parts with progress.
- Schema v13: `geo_term_attempts`, `geo_test_attempts`, `geo_calc_attempts`, `geo_chart_attempts`, `geo_tasks`
  (all included in export/import).

## 1.19.0 — Phase 31: geography stage 1 (program and exam format)
- **Geography can be opened** (subject chooser / „შეცვლა“). Stage 1 of 8: the official framework.
- **Program** (`/geo/program`): NAEC's "2026 წლის ერთიანი ეროვნული გამოცდის პროგრამა გეოგრაფიაში" — the five skills
  checked and four sections (introduction; physical geography; human geography; geography of Georgia) with 20 topics
  and 62 items as written in the document (only line-break hyphens joined).
- **Exam format** (`/geo/exam-format`): 59 points, 2 hours 40 minutes (NAEC 2026 table); 1–27 closed questions
  (1 point each) and 28–37 open tasks (32 points). The open tasks of the July 2025 test are listed with their
  points (3, 1, 1, 2, 2, 2, 3, 4, 8, 6), described in our own words, with the scoring rules from NAEC's guide.
  NAEC's geography guide states no pass mark, so none is shown.
- Geography home with the 8-stage plan; search over topics, items and task types; Alt+H/L/E.
- The history card in the subject chooser now describes the finished subject.

## 1.18.0 — Phase 30: history stages 6–8 (event, source, exam simulation) — history complete
- **Event analysis** (`/hi/event`, Alt+A — exam task 37): 12 events (Amasya 1555, Kartli-Kakheti 1762, Georgievsk 1783,
  1801, serfdom 1864, independence 1918, February 1921, Constantinople 1453, Columbus 1492, Luther 1517, the Berlin
  Wall 1989, Bagrat III 1008) with the four official questions and NAEC's scoring rules. Self-written; NAEC's own
  example (the Congress of Vienna) is not used.
- **Written source** (`/hi/source`, Alt+S — task 38): five public-domain sources, quoted exactly — Leonti Mroveli
  (Pharnavaz's kingdom), Juansher (Vakhtang Gorgasali's last battle and will), Zhamtaaghmtsereli (Jalal ad-Din and
  Tbilisi, 1226; the massacre passage is left out), the 1918 Act of Independence and the 1991 Act of Restoration of
  Independence (official texts from the Legislative Herald, matsne.gov.ge). Medieval texts have a glossary. Ten
  questions worth 14 points each, written for the app.
- Checking open answers: model answers appear, an automatic first estimate looks for the key elements (only a hint),
  the student sets the points per question (this score counts), and can ask the AI examiner (with an API key in
  settings) and take its points. XP for improvement, once per attempt.
- **Exam simulation** (`/hi/exam`, Alt+X): 35 closed questions from all 11 topics + map + event + source, 160 minutes,
  60 points; autosave; the deadline survives closing the app; flag questions to come back to; results list every
  mistake with the right answer and explanation; tasks 37–38 are assessed on the result page and the total updates.
- **Progress** (`/hi/progress`, Alt+P). History home shows all parts. Database schema v12 (`hi_exams`).

## 1.17.0 — Phase 29: history stage 5 (historical map, exam task 36)
- **Historical map** (`/hi/map`, Alt+M): 9 maps, each with a legend and six closed questions (54 in all) with an
  explanation after checking — Colchis and Kartli with Pompey's campaign (65 BC), the Greco-Persian wars, Georgian
  kingdoms and principalities in the X century, Georgia under Tamar (1195–1208), Georgia in the second half of the
  XVIII century (Khresili, Aspindza, Krtsanisi), the Georgian lands joining the Russian Empire (1801–1878),
  Napoleon's 1812 campaign, the southern Soviet–German front in 1942, Europe in the Cold War (1985).
- Questions are read from the map (colours, arrows, symbols, places) and sometimes need context, as in the exam;
  written for the app, none copied from NAEC (the topics of NAEC's 2025 guide and test are avoided).
- The maps are drawn for the app: coasts, rivers, lakes and present-day borders from Natural Earth (public domain);
  historical borders and routes are schematic, and each map says so. A build check confirms 45 places fall inside
  (or outside) the regions the questions rely on.
- Map beside the questions (stays in view while scrolling) or full width; whole task checked at once; best score
  per map; XP for improvement. Database schema v11 (`hi_tasks`; included in export/import).
- Search finds maps by title. The history home shows the map task.

## 1.16.0 — Phase 28: history stages 2–4 (cards, chronology, closed questions)
- **Topic cards** (`/hi/cards`, Alt+B): one per exam topic — overview, key facts, a date table sorted in time
  (approximate dates marked), persons and terms; 141 facts, 144 dates, 91 persons, 65 terms. Links from the program.
- **Chronology and persons** (`/hi/chronology`, Alt+C): 688 questions generated from the cards — what happened at a
  date, when an event happened, which of four events came first, the right order of three events, who a person
  was, what a term means (and the reverse). A wrong option's date never overlaps the right one (ranges and
  approximate dates have a margin), so each question has one right answer. Choose a topic and a question type.
- **Closed questions** (`/hi/tests`, Alt+T): 85 hand-written A–D questions with explanations, 5–10 per topic, in the
  style of exam tasks 1–35 (written for the app; nothing copied from NAEC tests).
- Both use the English practice player: first answer counts, XP, streak, unseen first, "my mistakes". Database
  schema v10 (`hi_attempts`, `hi_test_attempts`; included in export/import).
- Search finds persons, terms and dates in the cards. The history home shows the three practice areas.
- All history content in the cards and questions is self-written from standard textbook facts. Where historians
  disagree (Iran abolishing the monarchy in Kartli: the 520s or 580) both views are given.

## 1.15.0 — Phase 27: history stage 1 (program and exam format)
- **History can be opened** (subject chooser / „შეცვლა“). Stage 1 of 8: the official framework.
- **Program** (`/hi/program`): NAEC's "2026 წლის ერთიანი ეროვნული საგამოცდო პროგრამა ისტორიაში" — the 11 exam
  topics from the Ancient East to the end of the XX century, with all 79 detailed items as written in the document
  (the document's own brackets and punctuation are kept).
- **Exam format** (`/hi/exam-format`): 60 points, 2 hours 40 minutes (NAEC 2026 table). The four task types and
  their points from NAEC's 2025 preparation guide and the July 2025 test: 1–35 closed tasks (35), 36 historical
  map with six questions (6), 37 analysis and evaluation of an event (5: a cause 1, for whom positive 1, for whom
  negative 1, an analogy with two arguments 2 — with the official rules), 38 written historical source (14). Pass
  mark: more than 25 % of the maximum.
- History home with the 8-stage plan; search over the topics and items (long items are shortened at a comma, so a
  name such as "გიორგი III" is never cut); Alt+H/L/E shortcuts.
- Search results now show their kind for every subject (English and the Georgian reading/editing results showed a
  raw key such as `search.kind.en_word`); a test checks that every kind has a label.

## 1.14.3 — another random test collision
- `test_wrong_answer_shows_solution_and_logs_mistake` typed "right answer + 7" and expected no special diagnosis.
  When the random equation's answer was 7, 14 is exactly twice the answer, so the app (correctly) diagnosed
  "the answer is double" and the test failed. The test now adds 1000; a check over 9000 generated linear
  equations found no diagnosis for answer + 1000 or + 500. The app itself was right; nothing else changed.

## 1.14.2 — test fix (the build stopped on Windows)
- `test_retry_exact_problem_resolves_without_duplicates` found the original problem by the wrong answer the test had
  typed. When the two random equations had the same solution (e.g. 8x − 6 = 4x − 18 and 3x − 5 = 5x + 1, both
  x = −3), it compared with the wrong one and failed, which stopped `build.bat`. The test now finds the problem by
  its generator and seed, as stored in the notebook. The app itself was right; nothing else changed.

## 1.14.1 — an old copy of the app meeting newer data
- Starting an older MathOS after a newer one has updated the database no longer ends in a Python traceback
  ("database version 9 is newer than this app"). The app shows a message box in Georgian: the data were saved
  by a newer version (it names which), nothing was changed or deleted, start the new version and remove old
  copies; it also shows the data folder and the program that was started. Exit code 2.
- A newer database is now refused before anything is written to it (the WAL setting was applied first before).
- `APP_VERSION_FOR_SCHEMA` maps every schema version to the first app version that writes it.

## 1.14.0 — Phase 26: English stages 7 and 8 (essay, exam simulation, progress) — listening (e6) skipped
- **Essay — task 7** (`/en/essay`, sidebar „თხზულება“, Alt+W): 12 opinion prompts in the exam's style, an editor
  with the exam's word count (contractions and hyphenated words are one word, articles and prepositions count),
  the limits (120–170) shown live, a timer with an optional limit, autosave, useful linking language with Georgian
  notes and tips.
  - After submitting: automatic hints — the length rules (under 110 words at most 4 per criterion, 60 or fewer at
    most 2, words after the 170th are not read), whether an opinion is stated, linking words, words repeated too
    often, capitalised words that may be a personal name (a name gives 0), and slips a pattern recognises reliably
    (alot, becouse, lower-case "i", "he don't", "she have", "informations", "should to" …) with links to the rules.
  - Self-assessment by the two criteria, Fluency and Accuracy (0–8, the NAEC bands); points above the length cap
    cannot be chosen. Optional AI review with the same Anthropic key as the Georgian essay (Settings now shows the
    AI panel for English too); the reply is clamped to 0–8 and to the length cap.
  - XP: 10 for the first essay of at least 120 words on a prompt, 3 for the first complete self-assessment.
- **Exam simulation** (`/en/exam`, Alt+X): tasks 2–7 in one session — paragraph matching 8, reading MC 8,
  vocabulary 12, grammar cloze 12, dialogue 6, essay 16 = 62 points (listening, 8 points, is not in the app). 150
  minutes, the least-used material, drafts saved on the server, finished automatically when time runs out (also
  if the app was closed). Every part is graded through the ordinary practice services, so it appears in the
  practice history; the essay's points come from its self-assessment (or the AI estimate) whenever that exists.
- **Progress** (`/en/progress`): grammar topics and vocabulary themes, best results of every task text, essays,
  and a chart of exam results.
- Stage e6 (listening) is marked as skipped: the app is offline and has no recordings. Old placeholder links open
  the real pages. English is now shown as "ready" in the subject chooser.
- Schema v9: `en_essays`, `en_exams` (both in backups).

## 1.13.0 — Phase 25: English stage 5 (tasks 5 and 6)
- **Grammar cloze — task 5** (`/en/use`, sidebar „გრამატიკული ტექსტი და დიალოგი“, Alt+U): six texts (a letter,
  an article, stories) with 12 gaps each; for every gap one of four options A–D — articles, prepositions,
  conjunctions, verb forms, modal verbs, particles of phrasal verbs. The right options are spread evenly over
  A–D. Every gap is tagged with the grammar topic it practises; a wrong answer links to that rule.
- **Dialogue completion — task 6**: six dialogues (hotel, doctor, shop, plans with a friend, directions, a job
  interview) with six gaps and eight sentences A–H, two of them extra. A sentence already used cannot be chosen
  for another gap.
- Checked at once: the score, the right answer for each gap with a Georgian explanation, the extra sentences.
  XP: 3 per point of improvement on the best score. Results in `en_tasks` (tasks `grammar-cloze`, `dialogue`).
- Written for the app (not taken from NAEC papers). Search finds the texts and dialogues; the English home
  shows their progress.

## 1.12.0 — Phase 24: English stage 4 (reading — tasks 2 and 3)
- **Reading** (`/en/reading`, sidebar „კითხვა“, Alt+R): eight texts in the exam's formats.
  - Task 2 (4 texts): six paragraphs A–F and eight questions — find the paragraph with the answer; a paragraph
    can answer more than one question, and every paragraph answers at least one.
  - Task 3 (4 texts): a text and eight questions with four options A–D. The right answers are spread over A–D
    and are almost never the longest option, so length does not give them away.
- The whole text is answered and checked at once: the score, the right answer for each question with a Georgian
  explanation, and the place in the text where the answer is (highlighted and numbered; „ტექსტში ნახვა“ scrolls
  to it). XP: 3 per point of improvement on the best score. Results are stored in `en_tasks`.
- Every question's evidence quote is validated to occur word for word in the text (for task 2, only in the answer
  paragraph). The texts are written for the app; the people in them are invented.
- Search finds the reading texts; the English home shows reading progress.

## 1.11.0 — Phase 23: English stage 3 (vocabulary and task 4)
- **Vocabulary** (`/en/vocabulary`, sidebar „ლექსიკა“, Alt+V): 12 themes (education, work, travel, health, the
  environment, technology and media, food, home, sport and free time, people, shopping and money, culture),
  20 B1 words each — the Georgian meaning, part of speech and an example sentence.
- **Practice**: English → Georgian (with the example sentence as context) and Georgian → English, by theme or
  mixed, unseen or own mistakes — 480 items generated from the word lists with a fixed seed; wrong options come
  from the same theme (same part of speech first) and never share a word stem with the right meaning.
- **Word formation**: 26 word families (e.g. create – creation – creative – creatively) and 40 exercises
  „put the word in the right form“; links to the grammar topic with the suffix and prefix rules.
- **Task 4 texts** (`/en/vocabulary/texts/<id>`): six texts in the exam's format — 12 gaps, 14 words A–N, each
  used once, two extra. A word in use is greyed out and cannot be chosen twice; the check shows the score, the
  right word for every gap and why, and the two extra words. XP: 3 per point of improvement on the best score.
  Stored in `en_tasks` (schema v8, included in backups).
- Words, translations, exercises and texts are written for the app (not taken from NAEC papers) and say so.
- Search (English) finds words (in English or Georgian) and themes. The English home shows vocabulary progress.
- Test fix: a browser test of the Georgian exam picked an option by substring and could click the wrong one.

## 1.10.0 — Phase 22: English stage 2 (grammar)
- **Grammar** (`/en/grammar`, sidebar „გრამატიკა“): a topic for every grammar heading of the 2026 program (18):
  the rule in Georgian with English examples, typical mistakes (wrong → right with a note) and 8–14 exercises
  per topic — 186 in all, each with a Georgian explanation. Tenses cover all twelve active forms of the program
  (incl. Future in the Past) and the passive forms it lists (Present/Past/Future Simple, Present/Past
  Continuous, Present/Past Perfect); sentences include Conditional I and II.
- The rules, examples and exercises are written for the app (not taken from exam papers) and say so.
- **Practice**: all topics, one topic, unseen exercises or own mistakes; 5–20 exercises; options shuffled once,
  only the first answer counts, keys 1–4; right answers give XP and every answer counts for the streak.
  Unseen and last-wrong exercises come first. Answers are stored in `en_attempts` (schema v7, in backups).
- Progress per topic on the grammar page and on the English home; links from the program list, search results
  now open the topic page; Alt+G opens grammar.

## 1.9.0 — Phase 21: English stage 1 (program and exam format)
- **English can be opened** (subject chooser / „შეცვლა“). Stage 1 of 8: the official framework.
- **Program** (`/en/program`): the NAEC "2026 წლის ერთიანი ეროვნული გამოცდის პროგრამა უცხოურ ენებში" — level
  B1, the four skills (reading, listening, writing a 120–170-word essay, language competence) and the full
  English grammar list (18 headings: nouns, articles, adjectives, numerals, pronouns, verbs, active and passive
  tenses, adverbs, prepositions, conjunctions, particles, sentences incl. Conditional I/II, parts of the
  sentence, direct/reported speech, word formation, constructions, spelling and punctuation).
- **Exam format** (`/en/exam-format`): 7 tasks, 55 items, 70 points, 2 h 30 min (NAEC 2026 table of maximum
  points and time; task structure from NAEC's English preparation guide): listening 8, paragraph matching 8,
  reading multiple choice 8, vocabulary cloze 12, grammar cloze 12, dialogue completion 6, essay 16. The essay's
  criteria — Fluency 8 and Accuracy 8 with their bands (paraphrased) — and rules (120–170 words; under 110 scored
  low, 60 or fewer → 2–1; a personal name → 0; memorised text not rewarded).
- English home with the 8-stage build plan; search over grammar headings and tasks; Alt+H/L/E shortcuts.
- Routes with a section anchor (`#/en/program#grammar`, also the Georgian search's `/ka/language#…`) no longer
  fall back to the home page — the page opens and scrolls to the section.

## 1.8.0 — Phase 20: Georgian stage 8 (exam simulation and progress) — the Georgian subject is complete
- **Exam simulation** (`/ka/exam`, sidebar „გამოცდის სიმულაცია“): the whole July test, 60 points in 3 hours.
  - I. Text editing (16): a text from the editing set, rewritten in full from an empty field; scored by the
    exam's scheme (NAEC 2025): morphology/orthography/syntax 8, style 2, punctuation 6, minus a point per
    error left in the text — a missed seeded error or a new one (an unneeded change).
  - II. Reading (10): the student chooses one of two texts (sets with the exam's ten questions) and answers.
  - III. Essay (34): on the statement about the chosen text; stored as a submitted essay. Its points come
    from the self-assessment by the ten criteria (or the AI estimate) and are added whenever they exist.
  - The deadline is fixed at the start and keeps running if the app is closed; drafts autosave; when time is
    up the exam finishes itself (also on the next start, if the app was closed). Least-used texts are chosen
    first. Results also count in the ordinary practice history.
- **Progress** (`/ka/progress`, sidebar „პროგრესი“): literature by topic, language by part, best result per
  editing text and reading set, essays (average self-assessment), totals of the exam simulations as a chart.
- Editing practice shows the exam-scheme points (x / 16) next to the error list.
- **Database schema v6** (`ka_exams`); upgrading from 1.7 is automatic.

## 1.7.0 — Phase 19: Georgian stage 7 (essay)
- **Essay** (`/ka/essay`, sidebar „თხზულება“) — exam task 12 (34 points). Seven self-written statements in the
  exam's format („… იმსჯელეთ, როგორაა წარმოჩენილი მოცემულ ტექსტში ეს საკითხი და რამდენად აქტუალურია იგი.“),
  each on one of the reading passages, which is shown beside the editor.
- Editor: autosave while typing, word / sentence / paragraph counters (red under 150 words), a timer with an
  optional 45/60/90-minute limit, tips on structure. Submitting makes the essay read-only; „ახალი ვერსია“
  starts a new one on the same statement, so earlier versions stay.
- After submission: **automatic hints** — the exam's formal rules (over 150 words for criteria VIII–X; an
  argument of 4–5 sentences is not graded), paragraphs, references to the work, discussion of relevance,
  long sentences, repeated words, language slips a pattern recognises reliably (barbarisms, calques, double
  comparatives, „რადგან რომ“, „-ც“ with a hyphen, „ჯამრთელობა“ …) with links to the rules, and places to
  check a comma before „რომ“ / „მაგრამ“. These are hints, not a grade.
- **Self-assessment by the ten official criteria** of the NAEC scheme (2025: task understanding 2, structure 2,
  analysis of the literary text 6, relevance 5, general knowledge 3, independent thinking 3, factual accuracy 1,
  vocabulary and style 3, morphology/orthography/syntax 5, punctuation 4); the formal rules are applied to the total.
- **Optional AI review**: with the student's own Anthropic API key (Settings → AI-შეფასება, stored only in a
  separate local file, never in backups) the essay, the statement and the passage are sent for a review by the
  same criteria; the reply is validated (unknown criteria ignored, points clamped, formal rules re-applied) and
  shown as an estimate next to the self-assessment. Nothing is sent without pressing the button.
- XP: 15 for the first essay on a statement that meets the formal rules, 5 for a complete self-assessment.
  **Database schema v5** (`ka_essays`); upgrading from 1.6 is automatic.

## 1.6.0 — Phase 18: Georgian stage 6 (reading comprehension)
- **Reading comprehension** (`/ka/reading`, sidebar „წაკითხულის გააზრება“) — the exam's ten questions on
  a text (10 points). Seven passages, each cut word for word from a public-domain text bundled with the app
  (the validator checks this): „ვეფხისტყაოსანი“ (the hunt of Rostevan and Avtandil, stanzas 72–83),
  „ოთარაანთ ქვრივი“ (ch. II), „კაცია-ადამიანი?!“ (Luarsab), „ალუდა ქეთელაური“ (ch. I), „მგზავრის წერილები“
  (the officer at Lars), „ჯაყოს ხიზნები“ (the opening), „მერანი“ (whole poem). 68 self-written four-option
  questions: content, characters' motives, meaning of a word or line in context, artistic devices, main idea.
- The text and the questions side by side; all answers are checked at once. Each answer comes with an
  explanation, and the words of the passage that prove it are highlighted in the text (click to jump).
  Options are reshuffled for every new try; the right answer is not recognisable by being the longest one
  (checked by a test).
- Best score per set; XP only for improving on it (3 per point). **Database schema v4** (`ka_reading`);
  upgrading from 1.5 is automatic, backups include the new table.
- Not yet: a non-program text (the exam's second text is from a non-program work, e.g. Levan Gotua's
  „გმირთა ვარამი“ in 2026, still under copyright) — the exam simulation (stage 8) will pair two texts.

## 1.5.0 — Phase 17: Georgian stage 5 (text editing)
- **Text editing** (`/ka/editing`, sidebar „ტექსტის რედაქტირება“) — the first exam task (16 points):
  12 self-written texts (three levels) with 108 seeded errors of the four kinds the exam names:
  morphological-orthographic, syntactic, punctuation and stylistic. Every error has an explanation and a
  link to its rule from stage 4.
- Two modes: correct the pre-filled text, or **exam mode** — the field starts empty and the whole text has
  to be rewritten, as on the exam (the original is shown above). Ctrl+Enter checks.
- **The check** compares the rewrite with the corrected text word by word (spacing, paragraphs, keyboard
  quotes `"` and `-`/`...` are accepted as „ “, — and …). Result: fixed / missed errors by kind, the corrected
  text with every error highlighted, each error with the student's version and the rule, and **unneeded
  changes** — places where the student changed a correct text (on the exam a new mistake costs points as
  well). A fragment instead of the whole text is flagged (the exam does not grade it) and earns no XP.
  Some errors accept more than one correction (e.g. „მიმაჩნია“ / „ვფიქრობ“).
- History and the best result per text; XP only for improving on the best result (3 per point).
- **Database schema v3** (`ka_edits`); upgrading from 1.4 is automatic, backups include the new table.

## 1.4.0 — Phase 16: Georgian stage 4 (language rules and exercises)
- **Rules for all 39 language items** of the official program (lexicology 8, stylistics 6, morphology 12,
  syntax 11, punctuation 2): a page per item (`/ka/language/<item>`) with the rule in short paragraphs,
  examples, typical mistakes and right forms, and previous/next links. Written from Georgian grammar
  references; no exercises or explanations were copied from other sites or textbooks.
- **Language exercises** (`/ka/language-practice`, sidebar „ენის სავარჯიშოები“): 156 self-written exercises
  with 2–4 options, at least three per item — practice everything, one section, one item, or the language
  "my mistakes". After each answer: the explanation and a link to the rule; the summary lists the rules to
  revisit. The same engine, history, XP and streak as the literature tests; "mixed" literature tests no
  longer include language exercises, and "my mistakes" / "new questions" are kept per part.
- The language list shows progress per item; search finds language items; the Georgian home shows progress
  for literature and language separately.
- The validator requires a topic for every program item and well-formed exercises (one answer, 1–3
  different wrong answers, Georgian question and explanation).

## 1.3.0 — Phase 15: Georgian stage 3 (literature tests)
- **Literature tests** (`/ka/practice`, sidebar „ლიტერატურის ტესტები“, Alt+P): 587 questions with four options.
  - 220 hand-written questions (2–6 per work) on plot, characters, theme and idea, artistic devices and
    context; where the work's text is in the app, a question can cite a passage that the validator checks
    word for word.
  - Generated from the validated program and cards: who wrote a work, what kind of work it is (as the
    official program lists it), which work a verified quotation comes from, which term a definition belongs
    to (near-synonyms such as irony/sarcasm are never offered against each other), in which work a character
    appears (only names that occur in one work), to which period an author belongs.
- Practice by work, author, topic, mixed, "new questions" or **"my mistakes"** (questions whose last answer
  was wrong); unknown and wrong questions come first, right answers return slowly. The first answer counts;
  right answers give XP; every answer counts for the streak. Explanation and a link to the work card after
  each answer; a summary lists the works to revisit. Keys 1–4 choose an answer.
- Progress per work and topic on the setup page; a practice panel on the Georgian home; "ტესტი ამ
  ნაწარმოებზე" button on every work card.
- **Database schema v2**: Georgian answers are stored in their own table (`ka_attempts`) so that mathematics
  mastery, statistics and exam results are unaffected. Upgrading from 1.2 is automatic; old backups import.

## 1.2.0 — Phase 14: Georgian stage 2 (cards, terms, reader)
- **Work cards** for all 66 program works: short summary, characters, theme and idea, artistic features,
  historical/literary context, "remember for the exam", sources. Written from the primary texts (and, for
  works under copyright, from encyclopaedia articles) — no third-party analyses were copied.
- **Author cards** for all 27 authors (years, period where undisputed, key facts) and **definitions of all
  67 literary terms** with examples from program works (literature → "ტერმინები" tab, `/ka/term/…`).
- **Reader** (`/ka/read/<work>`): 44 public-domain texts are bundled (authors who died more than 70 years
  ago; medieval authors marked `public_domain`), each with its source; search with highlighting, font size.
  For any work the student can add their own `.md` / `.txt` copy — it is stored only in `%APPDATA%\MathOS\texts\`
  and shown instead of the bundled text; it can be removed again.
- **Quotations are verified**: every one of the 108 quotations must occur word for word in the bundled text
  (the validator fails otherwise); works under copyright have no text and no quotations.
- Honest limits: „ვეფხისტყაოსანი“ — 34 chapters from Wikisource (a few middle and the last chapters are
  missing, the student can add a full copy); „სიბრძნე სიცრუისა“ — Wikisource's abridged edition; „დავითიანი“,
  „გამზრდელი“, „ხევისბერი გოჩა“ have no bundled text yet.

## 1.1.0 — Phase 13: several subjects; Georgian stage 1 (official program)
- **Subject chooser** when the app opens: მათემატიკა and ქართული ენა და ლიტერატურა can be opened; ისტორია,
  გეოგრაფია, ფიზიკა, ინგლისური are shown as "coming later". "Ask every time" can be switched off (then the
  last subject opens directly); the subject is switched from the sidebar or Settings. Profile, level, XP,
  streak, daily goal and settings are shared by all subjects.
- Sidebar, search (Ctrl+K), keyboard shortcuts, HUD links and the calculator follow the open subject.
- **Georgian — the official 2026 program** (`content/georgian/program.json`, from the NAEC document):
  language — lexicology, stylistics, morphology, syntax, punctuation (39 items); literary terms (67) and
  the 7 periods; 27 authors and 66 works in program order, with the program's notes and included parts
  (e.g. „ვეფხისტყაოსანი“ — N. Natadze's school edition: from the beginning to „ტარიელის თათბირი“ and „დასასრული“).
  Works removed in 2025 and restored in 2026 („ბედნიერი ერი“, „სულიკო“, „ბახტრიონი“ …) are included.
- **Georgian — exam format** of the July 2026 test: I. text editing (16 points), II. reading one of two texts
  (10 one-point questions) and the essay (34 points); 60 points, 3 hours; essay rules (at least 150 words for the
  language assessment, not graded when limited to 4–5 sentences).
- Pages: Georgian home (format, program numbers, plan of the 8 Georgian stages), language, literature
  (filter by kind / text, terms and periods tab), work and author pages, exam format; honest "coming" pages
  for tests, editing, essay and the exam simulation.
- Fix: a request cut off by a page reload is no longer reported as an error.

## 1.0.0 — Phase 12: release
- **Damaged database repair**: on start the database is checked (`PRAGMA quick_check`); if it is damaged it
  is moved aside as `mathos.db.damaged-<time>` (never deleted) and the newest healthy automatic snapshot is
  restored. A Georgian notice explains what happened (or that a fresh start was needed when no snapshot exists).
- **Window**: uses Microsoft Edge WebView2 on Windows; if the window cannot be opened, MathOS opens in the
  default browser instead (the local server stops by itself after 15 minutes without use).
- **Installer** 1.0.0: checks that WebView2 is present (explains how to get it otherwise), closes a running
  MathOS before upgrading, version info on the .exe.
- **API robustness**: every endpoint validates its arguments — malformed input from the UI gets a clear
  „მოთხოვნა არასწორად არის შედგენილი.“ instead of an internal error (fuzz-tested with garbage values).
- **Release tests**: a whole student journey through the API (practice, hints, mistakes and retry, formula
  review, daily mission, exam, every page), export → import into a fresh installation gives identical data,
  restart keeps profile and settings, damaged database / settings recovery, version consistency.
- **Georgian user guide**: `docs/USER_GUIDE_ka.md` — installation, updating, every feature, keyboard
  shortcuts, where the data lives, troubleshooting.

## 0.11.0 — Phase 11: polish
- **Calculator** (top-bar button or Alt+C): degrees/radians, + − · / ^, √, π, sin/cos/tg/ctg and inverses,
  lg, ln, log_2(8), |x| as abs(x), 5!; shows the exact result (½, 2√3, π/6 …) and the decimal one with a
  Georgian comma; copy, history, keypad. Uses the same safe parser as answer checking (no eval). Switched off
  during the exam simulation, as on the real exam.
- **Sounds** (Settings → ხმოვანი ეფექტები, off by default): short tones for right / wrong, level-up and a
  finished daily mission — generated with WebAudio, no files.
- **Celebrations** for a new level and a completed daily mission (skipped when animations are off).
- **Keyboard**: Alt+H home, Alt+L curriculum, Alt+F formulas, Alt+P practice, Alt+D daily mission, Alt+R review,
  Alt+E exam, Alt+G progress, Alt+M mistakes, Alt+C calculator, Ctrl+K search, "?" shows the list.
- **Accessibility**: skip link, focus moves to the page after navigation, all text colours ≥ 4.5:1 contrast
  on every surface (a test checks the design tokens).
- **Performance**: mastery per topic is cached until the attempts change; with 6000 stored answers the
  dashboard, progress page, curriculum and daily mission load in well under a second (tested).
- Fix: re-opening an already answered problem no longer replays sounds and toasts.

## 0.10.0 — Phase 10: national exam simulation
- **ეროვნული გამოცდის სიმულაცია** (#/exam), three formats from `content/exam_blueprints.json`:
  full (30 questions, 150 min, 60 points), short (15, 60 min, 30 points), one-section test (10, 30 min).
  Parts: I — multiple choice (1 point), II — short answer (2 points), III — hard problems, difficulty 5–6 (4 points).
  Topics are drawn in proportion to their exam weight, with few repeats of the same problem type.
- Multiple-choice options are built from the problem's **typical mistakes** (the misconception catalogue),
  completed with generic distractors; tests check that exactly one option is right for every generator.
- Strict exam mode: no hints or solutions; free navigation with a question grid (answered / flagged /
  current), answers can be changed or cleared, questions flagged; the timer runs on the server and the exam
  finishes automatically; time per question is measured.
- Report (#/exam/report/…): score and band, change since the previous attempt of the same format, results per
  part, per curriculum section and per topic, time analysis (average, slowest questions, unanswered), advice,
  and every question with the student's answer, the right one, "რატომ არის ეს არასწორი" (also for a chosen
  wrong option) and the full solution / exam write-up. Exam history with scores.
- Answered questions count as practice (mastery, XP); wrong ones go to the mistake notebook.
- New achievements: first exam, 80 % in a full or short simulation (20 in total).
- Scores are a practice scale; the format approximates the national exam and is labelled as such.

## 0.9.0 — Phase 9: daily mission, formula review, achievements
- **დღის დავალება** (#/daily): once per day a personal plan sized to the daily goal — ~20 % open mistakes
  (re-solved exactly), ~50 % weakest topics one level above their reliable difficulty, the next topic on the
  curriculum path (gently), strong topics whose memory is fading; new students get the basics. The plan is
  stable for the day, resumable, shows progress per topic with the reason, gives +50 XP when finished, and keeps a
  14-day history. Shown on the dashboard.
- **ფორმულების გამეორება** (#/review): flashcards ("S = ?") with spaced repetition — "არ მახსოვდა" brings the
  card back in 10 minutes, then 1 → 3 → ~7 → ~18 days …; each button shows when the card will return. A formula
  enters the deck when its card is opened (first recall the next day) or as 5 new cards for the topics you are
  working on. Space shows the answer, keys 1–4 grade. Due cards are shown on the dashboard and the mission page.
- **Achievements**: 18 in total — new: 3-day streak, first mission, 7 missions, 10 mistakes fixed, 10 problems at
  national-exam difficulty (without viewing the solution), 50 reviews, 10 formulas learned.
- Every UI module is now syntax-checked by the tests (`node --check`).

## 0.8.0 — Phase 8: mistake notebook
- New **ჩემი შეცდომები** page (#/mistakes). Every wrong answer and every "show solution" is stored with the
  problem, the student's answer, the correct answer and *why* it was wrong (recognised misconception).
- Filters: to fix / fixed / all, by section; "სად გეშლება ყველაზე ხშირად" — topics with the most open mistakes
  (click to practise just those).
- "ახსნა და ამოხსნა": the explanation, step-by-step solution and exam write-up are re-created from the
  deterministic problem (falls back to the saved snapshot if the generator has changed since).
- "ხელახლა ამოხსნა" re-creates the *exact* problem; a correct retry marks the mistake fixed (no duplicate
  entries, retries counted). "გაიმეორე შეცდომები" — a session of up to 10 open mistakes; "მსგავსი ამოცანები" —
  the same problem types with new numbers. Retries count as practice (mastery, XP, streak).
- Personal notes per mistake (auto-saved), mark fixed / reopen, delete (two clicks).
- Dashboard and practice summary link to the notebook.
- **update.bat**: double-click (newest `mathos-v*.zip` from Downloads) or drag a zip onto it — unpacks over the
  program files, rebuilds and keeps the Desktop icon; progress is untouched. `build_windows.bat` now waits for a
  key press at the end so its messages can be read.

## 0.7.0 — Phase 7: progress & statistics
- New **პროგრესი** page (#/progress) with a 7 days / 30 days / all-time switch:
  overall mastery, correct/total, study time, active days, topics started and mastered, best streak, level, hints
  and viewed solutions; problems per day (correct vs wrong, stacked) and study minutes per day — long histories
  switch to weekly bars; hover tooltips and a "ცხრილის სახით" table view; 26-week activity heatmap;
  mastery per section (click a section to filter the topic table); accuracy per difficulty level; strongest
  and weakest topics; sortable topic table (mastery, level, attempts, accuracy, reliable difficulty, average
  time, practice button) with an explanation of how mastery is computed.
- Chart colours validated for colour-blind separation on the dark surface (correct = teal, wrong = coral).
- Replay tests: topic mastery on the page equals the mastery model recomputed from the raw attempts;
  daily series, heatmap, difficulty profile and section totals all add up to the attempts table.

## 0.6.0 — Phase 6: step-by-step explanations
- **Misconception diagnosis.** A wrong answer is compared with the values typical mistakes produce; when it
  matches, the student sees "რატომ არის ეს არასწორი" with the reason. Topic-specific catalogues for 13 problem
  types (fractions added across, percent change from the new value, chained percentages added, reverse
  percentage, gcd/lcm swapped, average of speeds, approach speed subtracted, work times averaged/added,
  concentrations averaged, Pythagoras added for a leg or without squares, circle length/area and sphere
  surface/volume mixed up, cosine-term sign or missing, drawing with replacement, complement forgotten,
  unsorted median, unweighted mean, Vieta sum sign) and generic patterns for every numeric answer (sign,
  ×2 / ½, π forgotten, root not taken, reciprocal, ×100, complementary/supplementary angle, off-by-one on
  boundaries), sets (lost root, extraneous root, root signs) and pairs (x; y swapped). A diagnosis is shown
  only when the answer *exactly* equals the misconception's value; it is saved with the mistake.
- **Step by step.** After a mistake or "ამოხსნის ნახვა", the solution unfolds one step at a time
  ("შემდეგი ნაბიჯი (2/5)", "ყველა ნაბიჯის ჩვენება"); after a correct answer it is shown in full.
- **National-exam write-up** for every problem: მოცემულია / საპოვნელია / ფორმულა / ამოხსნა / პასუხი.
- Tests: write-up completeness for every generator × difficulty, every catalogued misconception is
  recognised and is never equal to the right answer, correct answers are never "diagnosed", UI test.

## 0.5.0 — Phase 5: exercise system
- **56 problem generators** across all 10 sections — numbers 10, algebra 10, sequences 2, functions 2,
  planimetry 11, solid geometry 5, trigonometry 7, coordinate geometry 3, probability & statistics 3,
  word problems 3 — each with difficulties 1–6.
- Every problem is built answer-first and **verified by an independent computation** (SymPy solve,
  coordinate geometry, Cavalieri integrals, brute-force enumeration, Python `statistics`, numeric root scans).
  The check rejected a real error during development before it could reach a student.
- Every problem: Georgian prompt, answer-format hint, 3 progressive hints (idea → formula → first step),
  step-by-step Georgian solution ("ნაბიჯი 1 …", ending with a check and "პასუხი"), links to formula cards.
- Practice mode: topic / section / mixed, difficulty 1–6 or adaptive ("ავტო"), 5–20 problems, optional
  time limit; problem player with live "ასე წავიკითხე" preview, math keys (√ π ^ / ; ( ) −), Enter to check,
  "მინიშნება (n/3)", "ამოხსნის ნახვა" (with confirmation), wrong answer → "არასწორია. მოდი, ერთად გავარჩიოთ."
  + full solution; summary with accuracy, XP, time, per-topic results, problems to review and advice.
- Answers are recorded (time, hints, solution viewed): mastery, recommendations, daily goal, streak,
  XP/levels and achievements now move with real practice; wrong answers are saved for the mistake notebook.
- Topic pages and the dashboard recommendation get an "ივარჯიშე" button; new achievement "პირველი ნაბიჯი".
- Tests: contract test per generator × difficulty × seeds, KaTeX test over all generated LaTeX (> 3000 strings),
  service tests (recording, XP, hints, reveal, adaptivity, time limit), UI practice-flow test.

## 0.4.0 — Phase 4: formula library & search
- Formula library grown from 8 to **81 cards** covering every section of the curriculum:
  numbers (10), algebra (11), sequences (5), functions (2), planimetry (22), solid geometry (6),
  trigonometry (11), coordinate geometry (5), probability & statistics (6), word problems (3).
- Every card has the ten sections of the specification and three worked examples (simple / medium / hard)
  written step by step in Georgian, with checks; every formula has an independent machine derivation.
- Library: section filter chips with counts, live text filter (name, formula, keywords).
- Search: "ყველა შედეგის ნახვა" and Enter open a full results page grouped into formulas and topics;
  "sin 30", "cos 120", "ჰერონი", "უსჯ", "a^2+b^2" etc. all land on the right card.
- Topic pages and recommendations list the topic's core formulas first.
- Parser: factorial, exp, arcsin/arccos/arctg; validator: numeric fallback for logarithm checks;
  start-up validation is structural only (4 ms), full maths verification in `--validate`/tests/build.

## 0.3.0 — Phases 2 & 3

**Database & profile (Phase 2)**
- SQLite store with WAL journal, foreign keys, versioned append-only migrations (`PRAGMA user_version`);
  databases from a newer app version are refused instead of damaged.
- First-launch onboarding: name and daily goal (5 / 10 / 15 / 20 / 30).
- XP and levels (level derived from XP: 0, 100, 283, 520, 800 … XP).
- Streak: 04:00 day boundary, a study day = ≥ 1 solved problem or ≥ 5 min active study,
  streak freeze earned every 7 days (max 2).
- Study-time tracking via heartbeat (only while the window is visible and you are active).
- Activity feed (studied topics/formulas → "continue learning").
- Automatic daily snapshot (newest 14 kept), JSON export (native "Save as" dialog), validated import
  with automatic safety snapshot and full rollback on any error, reset with typed confirmation.

**Dashboard & HUD (Phase 3)**
- Dashboard: greeting, today's goal ring, streak / level / accuracy, "დღეს გირჩევთ" recommendation with
  reason and formulas, weakest topics, continue learning, quick actions, 7-day activity, mastery by section,
  achievements summary.
- Mastery model (recency- and difficulty-weighted performance × evidence confidence × difficulty ceiling ×
  forgetting curve) and recommendation engine (weak topic → weak prerequisite first → curriculum path).
- 10 achievements from the specification, achievements page, top-bar HUD (streak + level/XP bar).

**Content correctness audit**
- Every formula card now carries `formula_checks`: an independent derivation verified at random points.
- New headless test typesets every LaTeX string of every card with KaTeX.
- Fixes: circle area example `9π ≈ 28,27` (was 28,26); quadratic formula D = 0 wording ("ორი ტოლი ფესვი");
  explicit brackets in `b / (2a)`; medium example rationale (one root is an integer); percent card formula
  rewritten in natural Georgian (`A-ს p%`), corrected etymology of "პროცენტი".

## 0.1.0 — Phase 1
- Architecture and 12-phase plan, content system, curriculum (76 topics), 8 formula cards,
  answer-equivalence engine, desktop shell, search, build scripts, tests.
