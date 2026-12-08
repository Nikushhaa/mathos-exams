# MathOS — Architecture & Implementation Plan

Personal mathematics learning environment for the Georgian Unified National Exams.
This document is the design contract for the whole project. Every phase is built against it.

---

## 1. Specification analysis

The spec describes four products that must share one data model:

| Product | Core requirement | Hardest part |
|---|---|---|
| **Textbook** — curriculum, formula library, search | Content that grows to hundreds of formulas without code changes | Content schema + validation |
| **Trainer** — generator, answers, hints, explanations | Thousands of *correct* problems with step-by-step Georgian solutions | Generator correctness + independent verification |
| **Coach** — mastery, weak topics, spaced review, daily mission | Knows what the student knows *today* | Mastery/forgetting model, recommendations |
| **Examiner** — exam simulation, writing mode | Serious timed conditions, analysis afterwards | Exam blueprints, result analysis |

Non-negotiables extracted from the spec:

1. **Correctness over volume.** A wrong answer key destroys trust. Every generated problem is verified by a second, independent code path before it reaches the UI (§7).
2. **Explanation is the product, the answer is a by-product.** Solutions are structured data (steps), not strings, so the same solution renders as a step-by-step lesson, as progressive hints, and as an exam write-up (§8).
3. **Content is data.** Formulas, curriculum, phrasing and exam blueprints live in `content/` as validated JSON. UI never contains mathematics (§6).
4. **Progress is sacred.** SQLite with WAL, transactional writes per answer, automatic rolling backups, JSON export/import (§4).
5. **Georgian first.** All UI strings in `ui/i18n/ka.json`; all solution wording comes from a Georgian phrasebook so phrasing is reviewed once and reused everywhere.
6. **Offline.** No CDN, no network. KaTeX and fonts (Noto Sans Georgian) are vendored.

---

## 2. Technology stack

| Layer | Choice | Why |
|---|---|---|
| Language / backend | **Python 3.12+** | Exact arithmetic (`fractions`), SymPy for verification, fast to extend |
| Desktop shell | **pywebview** → Microsoft **Edge WebView2** on Windows | A real native window (no browser, no URL bar, no server port). WebView2 ships with Windows 10/11 |
| UI | **Vanilla HTML / CSS / JS** (ES modules, no framework) | Full control over a premium game-like HUD; best Georgian text shaping; no build step |
| Math rendering | **KaTeX** (vendored, offline) | Real typeset notation: fractions, roots, powers, trig |
| Fonts | **Noto Sans Georgian** (variable) + **JetBrains Mono** for numbers/input | Complete Georgian coverage, readable for long sessions |
| Storage | **SQLite** (stdlib `sqlite3`), WAL mode, versioned migrations | Transactional, single file, zero install |
| Math verification | `fractions.Fraction` (primary) + **SymPy** (independent verifier, expression answers) | Two independent paths → correctness |
| Packaging | **PyInstaller** (one-folder) + **Inno Setup** installer | Start-menu + Desktop shortcut, per-user install, no admin |
| Tests | **pytest** (+ Playwright UI smoke tests in dev) | |

**Why not PySide6/Qt widgets?** Qt cannot render real math notation natively (it would need QtWebEngine anyway — 150 MB and Chromium bundled). Styling a game-like HUD in QSS is much harder than CSS, and Georgian typography is better in a browser engine. pywebview gives a native window with the OS-provided WebView2 engine, so the installer stays small (~40 MB).

**Why not Electron/Tauri?** The mathematics engine belongs in Python (exact rationals + SymPy). Electron would need a second runtime; Tauri needs Rust. pywebview keeps one language for logic.

**Bridge:** JS calls `window.pywebview.api.<method>(args)` → returns JSON. In development, `python -m mathos --dev` exposes the *same* `Api` object over a local HTTP bridge so the UI can be debugged in any browser and smoke-tested with Playwright. The UI code uses one `bridge.js` that works in both modes.

---

## 3. Architecture

```
mathos/
├── mathos/                      Python package (all logic)
│   ├── __main__.py              entry: native window (default) or --dev browser bridge
│   ├── app.py                   composition root: builds services, wires dependencies
│   ├── api.py                   Api facade — the ONLY surface the UI can call
│   ├── core/                    paths, config, logging, errors, clock (injectable time)
│   ├── content/                 content models, loader, validator, registry, search index
│   ├── mathcore/                exact arithmetic, answer parsing & equivalence, LaTeX helpers
│   ├── explain/                 Step model, StepBuilder, Georgian phrasebook, exam write-up   (P6)
│   ├── generators/              Generator base, registry, per-skill generators, verifiers     (P5)
│   ├── data/                    db connection, migrations, repositories                       (P2)
│   ├── services/                profile, sessions, mastery, review(SR), recommend,
│   │                            achievements, daily mission, exam, backup                     (P2–P10)
│   └── devserver.py             HTTP bridge for --dev
├── ui/                          vanilla front-end
│   ├── index.html
│   ├── css/                     tokens.css (design system), base.css, components.css, views/*.css
│   ├── js/                      bridge.js, router.js, i18n.js, math.js (KaTeX), components/, views/
│   ├── i18n/ka.json             every UI string
│   └── vendor/                  katex/, fonts/
├── content/                     ALL educational content (data, not code)
│   ├── curriculum.json          categories → topics, prerequisites, exam weight
│   ├── formulas/<category>/*.json   one file per formula card
│   ├── phrases/ka.json          solution phrasebook (P6)
│   ├── exams/*.json             exam blueprints (P10)
│   └── achievements.json        (P2/P9)
├── tests/
├── build/                       PyInstaller spec, Inno Setup script, build_windows.bat
└── docs/
```

**Dependency rule** (enforced by review and tests): `ui → api → services → (data, generators, explain, content, mathcore) → core`. Lower layers never import upper ones. Services receive repositories and a `Clock` by injection, so streaks, due dates and "today" are testable.

**Runtime data location** (never inside the install folder):
- Windows: `%APPDATA%\MathOS\` → `mathos.db`, `settings.json`, `logs/`, `backups/`
- Other OS (dev): `~/.local/share/MathOS/`
- Override: `MATHOS_HOME` env var (used by tests).

---

## 4. Database schema (SQLite, Phase 2)

All timestamps are ISO-8601 UTC; "study day" uses the local timezone with a 04:00 day boundary (studying at 01:00 still counts for the previous day — protects streaks).

```sql
CREATE TABLE schema_version (version INTEGER NOT NULL);

CREATE TABLE profile (
  id              INTEGER PRIMARY KEY CHECK (id = 1),   -- single local profile (v1)
  name            TEXT NOT NULL,
  created_at      TEXT NOT NULL,
  xp              INTEGER NOT NULL DEFAULT 0,
  daily_goal      INTEGER NOT NULL DEFAULT 10,
  streak_current  INTEGER NOT NULL DEFAULT 0,
  streak_best     INTEGER NOT NULL DEFAULT 0,
  last_study_day  TEXT,                                  -- YYYY-MM-DD
  streak_freezes  INTEGER NOT NULL DEFAULT 0
);
-- level is derived from xp (never stored → cannot desync)

-- UI preferences (difficulty, animations, sound, theme) live in settings.json (atomic writes);
-- the daily goal belongs to the profile row. Both are included in export/import.

CREATE TABLE study_sessions (
  id INTEGER PRIMARY KEY, mode TEXT NOT NULL,   -- practice|daily|exam|mistakes|formula_review|lesson
  started_at TEXT NOT NULL, ended_at TEXT, active_seconds INTEGER DEFAULT 0,
  config_json TEXT                               -- topic, difficulty, count, time limit
);

CREATE TABLE attempts (                          -- one row per answered problem; the source of truth
  id INTEGER PRIMARY KEY,
  session_id INTEGER REFERENCES study_sessions(id),
  answered_at TEXT NOT NULL, study_day TEXT NOT NULL,
  generator_id TEXT NOT NULL, seed INTEGER NOT NULL,     -- problem is re-creatable from these two
  topic_id TEXT NOT NULL, skills TEXT NOT NULL,          -- JSON array of skill ids
  difficulty INTEGER NOT NULL,
  user_answer TEXT, is_correct INTEGER NOT NULL,
  hints_used INTEGER NOT NULL DEFAULT 0, solution_viewed INTEGER NOT NULL DEFAULT 0,
  time_ms INTEGER NOT NULL, misconception_id TEXT,       -- detected error pattern, if any
  xp_awarded INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_attempts_topic ON attempts(topic_id, answered_at);
CREATE INDEX ix_attempts_day   ON attempts(study_day);

CREATE TABLE skill_state (                       -- derived, recomputable from attempts
  skill_id TEXT PRIMARY KEY, topic_id TEXT NOT NULL,
  attempts INTEGER, correct INTEGER, avg_time_ms INTEGER,
  ewma REAL, mastery REAL, stability_days REAL, last_practiced TEXT
);

CREATE TABLE review_items (                      -- spaced repetition: formulas, topics, mistakes
  item_type TEXT NOT NULL, item_id TEXT NOT NULL, -- 'formula'|'topic'|'mistake'
  ease REAL NOT NULL DEFAULT 2.5, interval_days REAL NOT NULL DEFAULT 0,
  reps INTEGER NOT NULL DEFAULT 0, lapses INTEGER NOT NULL DEFAULT 0,
  due_at TEXT NOT NULL, last_grade INTEGER, last_reviewed TEXT,
  PRIMARY KEY (item_type, item_id)
);
CREATE INDEX ix_review_due ON review_items(due_at);

CREATE TABLE mistakes (
  id INTEGER PRIMARY KEY, attempt_id INTEGER REFERENCES attempts(id),
  generator_id TEXT NOT NULL, seed INTEGER NOT NULL, topic_id TEXT NOT NULL,
  problem_snapshot TEXT NOT NULL,                -- full problem JSON (survives generator changes)
  user_answer TEXT, correct_answer TEXT NOT NULL,
  why_wrong TEXT, created_at TEXT NOT NULL,
  resolved INTEGER NOT NULL DEFAULT 0, times_retried INTEGER DEFAULT 0, note TEXT
);

CREATE TABLE achievements (achievement_id TEXT PRIMARY KEY, unlocked_at TEXT NOT NULL);

CREATE TABLE daily_missions (
  study_day TEXT PRIMARY KEY, plan_json TEXT NOT NULL,   -- [{topic_id, generator_id, difficulty, count}]
  completed_count INTEGER DEFAULT 0, completed_at TEXT, summary_json TEXT
);

CREATE TABLE exam_results (
  id INTEGER PRIMARY KEY, session_id INTEGER REFERENCES study_sessions(id),
  blueprint_id TEXT NOT NULL, started_at TEXT, finished_at TEXT,
  score REAL, max_score REAL, detail_json TEXT NOT NULL   -- per-question answer, time, topic
);

CREATE TABLE lesson_progress (topic_id TEXT PRIMARY KEY, status TEXT, updated_at TEXT);

CREATE TABLE activity (                          -- feed: views, level-ups, milestones, export/import
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, study_day TEXT NOT NULL,
  kind TEXT NOT NULL, ref_id TEXT, detail_json TEXT
);
```

The schema version is stored in `PRAGMA user_version`; migrations (`mathos/data/migrations.py`) are
append-only and each runs in one transaction with its version bump. A database created by a newer
app version is refused with a clear message instead of being damaged.

**Streak rules.** A study day counts when ≥ 1 problem is solved **or** ≥ 5 minutes of active study
(window visible, input within the last 2 minutes; measured by a 30-s heartbeat). Consecutive days
extend the streak; every 7-day streak earns a *freeze* (max 2) that covers exactly one missed day.

Safety: `PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON;` Each answer is written in one transaction. On every launch, if the newest automatic snapshot is > 24 h old, the DB is copied with the SQLite online-backup API to `backups/auto-YYYYMMDD-HHMMSS.db` (newest 14 kept). Export = one JSON file (`math_profile_backup_<date>.json`) with all user tables, settings and schema version. Import validates format, version, table and column names *before* touching anything, takes a `pre-import` snapshot, then replaces all tables inside one transaction — any constraint violation rolls everything back. Reset requires typing «წაშლა» and takes a `pre-reset` snapshot first.

---

## 5. UI structure

Shell: **left sidebar** (icons + labels) · **top bar** (global search `Ctrl+K`, streak flame, XP/level chip, calculator toggle) · **content area** · **slide-over calculator panel**. Hash router (`#/dashboard`, `#/formulas/triangle-area`, …).

| Route | View | Phase |
|---|---|---|
| `#/onboarding` | create profile (name, daily goal) | 2 |
| `#/dashboard` | greeting, level/XP, streak, today's goal ring, **"დღეს გირჩევთ"** card, weakest topics, due reviews, quick actions | 3 |
| `#/learn`, `#/learn/:topic` | curriculum tree → topic page: explanation, formulas, worked examples, "ივარჯიშე" | 4 |
| `#/formulas`, `#/formulas/:id` | formula library grid → formula card (10 sections from spec §5) | 4 |
| `#/practice` → `#/practice/:session` | setup (topic / section / mixed, difficulty auto or 1–6, count, time limit) → problem player → summary | 5 ✅ |
| `#/daily` | დღის დავალება + summary screen | 9 |
| `#/exam`, `#/exam/run`, `#/exam/report` | blueprint choice → strict exam UI → analysis + solutions | 10 |
| `#/progress` | mastery by category, radar/bars, week/month/all-time charts, heatmap | 7 |
| `#/mistakes` | ჩემი შეცდომები: filters, detail, "practice only mistakes" | 8 |
| `#/review` | formula flashcards with SR grading | 9 |
| `#/search?q=` | grouped results: formulas / topics / exercises | 4 |
| `#/settings` | goal, difficulty, sound, animations, theme, export/import/reset | 2–11 |

**Problem player** (the most-used screen): problem card (KaTeX) → answer input with live-rendered preview → `შემოწმება` · `მინიშნება (1/3)` · `ამოხსნის ნახვა`. Wrong answer → "არასწორია. მოდი ერთად გავარჩიოთ." → misconception explanation → step-by-step solution unfolding one step at a time → toggle "ეროვნული გამოცდის ჩანაწერი" (exam write-up).

Design language: dark slate base (`#0d1117`-ish with blue tint), one accent (electric indigo) + semantic colors (success green, error coral, XP gold). 8-px spacing grid, 14–16 px radius cards, hairline borders, restrained 150–250 ms transitions, `prefers-reduced-motion` and an "animations off" setting.

---

## 6. Mathematics content structure

```
content/curriculum.json
  categories[] → { id, name_ka, icon, order, topics[] }
  topic       → { id, name_ka, summary_ka, grade_band, exam_weight(0–3),
                  prerequisites[topic_id], skills[skill_id], formulas[formula_id], aliases[] }

content/formulas/<category>/<formula_id>.json      (one card per file, spec §5)
  { id, name_ka, category, topics[], latex, symbols[{symbol_latex, meaning_ka, unit?}],
    when_to_use_ka, why_it_works_ka, derivation_steps?[step],
    examples: { simple, medium, hard } → { given[], find, steps[step], answer_latex, why_this_formula_ka },
    common_mistakes[{ wrong_latex?, explanation_ka }], related[formula_id],
    aliases[] (search: "პითაგორა", "pythagoras", "a^2+b^2"), review: { prompt_ka, prompt_latex, answer_latex } }

step = { title_ka?, text_ka, latex? }
```

IDs are kebab-case English (stable keys); every visible string is Georgian. The **validator** (runs in tests and at startup in dev) checks: required fields, ID uniqueness, every reference resolves (`related`, `topics`, `prerequisites`, `formulas`), prerequisite graph is acyclic, all LaTeX strings parse with KaTeX's grammar subset (balanced braces/known commands), and every worked example declares `check` data that the validator recomputes numerically (so a typo in an example answer fails CI), and every card declares `formula_checks` — an *independent* derivation of the formula (e.g. the quadratic formula substituted back into ax² + bx + c, Euclid's parametrisation for Pythagoras, the general fraction rule) that is evaluated at random points, so a wrong formula cannot ship.

---

## 7. Exercise-generation architecture (Phase 5 ✅)

```python
class Generator(ABC):                       # mathos/generators/base.py
    id: str; topic_id: str; title_ka: str; skills: tuple[str, ...]; formula_refs: tuple[str, ...]
    def build(self, rng: Random, difficulty: int) -> Problem    # answer first; Georgian steps; 3 hints
    def verify(self, problem: Problem) -> None                  # INDEPENDENT recomputation, raises
    def generate(self, seed, difficulty) -> Problem             # build → tidy → self-check → verify (≤ 60 tries)
```

`Problem` = prompt (Georgian text + optional LaTeX), `AnswerSpec`, answer LaTeX, answer-format hint,
3 hints, solution steps (`ნაბიჯი 1…`, last one "პასუხი"), formula references, and `data` — the raw
parameters `verify` recomputes from. `public()` is what the UI gets before answering (no answer/steps).

Rules:
1. **Construct backwards.** The answer is chosen first and the problem is built around it (`x = 6` → `2x + 6 = 18`); impossible configurations are excluded in `build` (Pythagorean / Heron triples, triangle inequality, valid angle sums, |q| < 1 for infinite series…). A `ValueError` in `build` means "redraw".
2. **Two independent paths.** The solution steps use the school method; `verify` uses a different one: SymPy `solve` on the original equation, coordinates (`sympy.geometry` triangles, polygons, circles), Cavalieri integrals for volumes, d/dR of the volume for surfaces, unrolled sectors for cones, brute-force enumeration (`itertools`) for combinatorics/probability, `statistics` for data, a numeric root scan for trig equations. Any disagreement discards the problem; 60 failures in a row raise `GeneratorBroken` (a bug, caught by tests). This caught one real error during development (pyramid inside a cube: a³/6 vs the correct a³/3).
3. **Deterministic.** `random.Random(f"{id}:{seed}:{difficulty}")` → `(generator_id, seed, difficulty)` re-creates the exact problem (mistake notebook, exam reports).
4. **Difficulty is a parameter profile** (1 ძალიან მარტივი … 6 ეროვნული გამოცდის გამოწვევა): ranges, negatives, fractions, irrational answers, number of steps; level 6 combines skills (e.g. biquadratic equations, t = aˣ substitution, D = 0 tangency, averaging speeds).
5. **Answer spec** `{kind: number|expression|set|tuple|choice, value}` checked by `mathcore.answers` (exact rational equality, `1/2 ≡ 0,5 ≡ 2/4`, `√2`/`sqrt(2)`, `9π`/`9pi`, sets in any order, tuples in order). The canonical answer must pass its own checker (self-check).
6. **Presentation rules enforced by tests:** Georgian in every prompt, hint and step text; no LaTeX leaking into plain text; no Georgian outside `\text{}` inside LaTeX; balanced braces; every LaTeX string typesets in KaTeX (headless test over all generators × difficulties × seeds).
7. **Registry** (`registry.py`) by id and by topic. 56 generators: numbers 10 · algebra 10 · sequences 2 · functions 2 · planimetry 11 · solids 5 · trigonometry 7 · coordinates 3 · probability & statistics 3 · word problems 3.

**ExerciseService** (`services/exercises.py`): a session = planned `(generator, difficulty, seed)` slots (round-robin over a shuffled pool so types don't repeat), problems generated lazily, kept in memory; `study_sessions` row with config + final summary. Actions: `hint` (≤ 3, each lowers the score 1.0 → 0.8 → 0.6 → 0.4), `reveal` (recorded as not solved), `submit` (only the first *understood* answer counts — unreadable input is not a wrong answer), `next`, `finish`. Every answered problem → `attempts` row (time, hints, solution viewed, XP), wrong ones also → `mistakes` with a full problem snapshot; XP = `xp_for_attempt(difficulty, score, streak)`; solving registers the study day; achievements are evaluated after each answer. Adaptive mode ("ავტო") starts one level above the student's reliable ceiling for the topic, goes up after two clean solutions, down after a miss. Optional time limit is enforced server-side.

Misconception catalogues and the exam write-up: see §8 (Phase 6 ✅, `generators/explain.py`).

---

## 8. Step-by-step explanation architecture (Phase 6 ✅)

**As built:** `explain.diagnose(problem, answer)` tries the generator's catalogue (values produced by typical mistakes, computed from `problem.data`) and then generic numeric / set / tuple patterns; it reports a misconception only on exact equality with the misconception value, never on a guess. `explain.writeup(problem)` derives მოცემულია / საპოვნელია from the prompt's sentences, the formula from the second hint, ამოხსნა from the steps and პასუხი from the answer. The UI (`components/solution.js`) unfolds steps one at a time after a mistake and offers the write-up as a second tab.

**Original design:**

```python
@dataclass
class Step:
    kind: Literal["known","find","formula","why","substitute","compute","transform","answer","check","exam"]
    text_ka: str            # from phrasebook, filled with values
    latex: str | None
    detail_ka: str | None   # optional "რატომ?" expansion for the student who doesn't understand

@dataclass
class Solution:
    steps: list[Step]
    hints: tuple[str, str, str]       # derived: clue → formula/concept → first step
    exam_writeup: ExamWriteup         # მოცემულია / საპოვნელია / ფორმულა / ამოხსნა / პასუხი
```

- Generators never write sentences directly: `StepBuilder(phrases).known(...).find(...).formula("triangle-area").why(...).substitute(...).compute(...).check(...)`. The phrasebook (`content/phrases/ka.json`) holds templates such as `"subtract_both_sides": "ორივე მხარეს გამოვაკლოთ {value}"`. One reviewed phrase → used by thousands of problems; fixing Georgian is a content edit.
- `formula` steps link to the formula card, so "რომელი ფორმულა გვჭირდება?" is always clickable.
- **Hints are derived from the same steps** (hint 1 = concept clue, hint 2 = formula step, hint 3 = first transform), so hints and solutions can never contradict each other.
- The **exam write-up** is a projection of the steps (known → მოცემულია, find → საპოვნელია, …).
- Each `transform` step carries the before/after expressions; a debug-mode verifier checks every intermediate line is equivalent to the previous one (SymPy) — wrong transformations are caught in tests, not by the student.

---

## 9. Progress / mastery algorithm (Phase 7 ✅)

**As built:** `services/progress.py` builds the whole page in one call from `attempts` + `study_sessions` (no cached state that could drift): overview, daily/weekly series, 26-week heatmap (intensity relative to the student's busiest day; 1 problem ≈ 2 minutes), per-section and per-topic mastery from `StatsService` (the model below), difficulty profile. Chart colours: correct `#1FA7A0`, wrong `#D9605A`, time `#7AA2FF` — validated for CVD separation (ΔE ≥ 10) on the panel surface.


Per **skill** (fine-grained), aggregated to topic and category.

**Attempt score** `s`: correct, no help = 1.0 · after 1 hint = 0.8 · 2 hints = 0.6 · 3 hints = 0.4 · solution viewed or wrong = 0. Slow-but-correct (time > 3× median for that generator/difficulty) = ×0.9.

**Performance (recency- and difficulty-weighted average)**: `p = Σ wᵢ·sᵢ / Σ wᵢ`, `wᵢ = (0.6 + 0.1·difficultyᵢ) · 0.9^(n−1−i)` — newer and harder attempts count more (half-life ≈ 6.6 attempts), and one answer can never swing `p` wildly.

**Evidence confidence**: `c = 1 − e^(−n/6)` (n = attempts). Few attempts ⇒ the estimate is pulled to an uninformed 0.

**Difficulty ceiling**: `d̂` = highest difficulty with ≥3 correct of the last 5 at that level; `ceiling = d̂/6`.

**Forgetting**: retention `r = e^(−Δt / S)` where Δt = days since last practice and stability `S` grows ×1.8 after each successful review day (starts at 2 days), shrinks ×0.5 after a failure.

**Mastery** = `c · p · (0.7 + 0.3·ceiling) · (0.5 + 0.5·r)` → 0–100 %.
Topic mastery = mean of its skills weighted by `exam_weight`; category = mean of topics.
Labels: < 40 სუსტი · 40–70 ვითარდება · 70–90 კარგი · ≥ 90 ოსტატი. Mastery is recomputable from `attempts` (tests replay histories).

**Recommendation score** per topic: `0.45·(1−mastery) + 0.25·overdue_reviews + 0.15·recent_error_rate + 0.15·exam_weight`, gated by **prerequisites** — if a topic's prerequisite has mastery < 50 %, recommend the prerequisite (+ its formula cards and difficulty 1–2) first. This implements "if I repeatedly fail, review formulas and simpler exercises first".

**Spaced repetition** (formulas, topics, mistakes): SM-2 variant with grades 0–5 derived from performance; intervals ≈ 1 → 2 → 4 → 7 → 14 → 30 days scaled by ease; a lapse resets to 1 day and lowers ease (min 1.3).

**Daily mission**: goal N problems = ~50 % weakest recommended topics, ~30 % due reviews, ~20 % maintenance of strong topics (prevents forgetting), difficulty = each topic's ceiling (or ceiling+1 when mastery > 80 %).

**XP / level**: XP = 10 × difficulty × s (+ streak bonus up to 20 %); level L needs `100·L^1.5` cumulative XP.

---

### Mistake notebook (Phase 8 ✅)
`services/mistakes.py` lists, explains and edits `mistakes` rows; explanations are recomputed by regenerating the problem from `(generator_id, seed, difficulty)` and are used only if the regenerated prompt equals the stored snapshot (otherwise the snapshot's own steps are shown). Retries are ordinary practice sessions with `scope: "mistakes"` (`variant: exact | similar`); a slot linked to a mistake updates that row (`times_retried`, `resolved` on a clean correct answer) instead of adding a new one.

### Daily mission & formula review (Phase 9 ✅)
`services/daily.py` builds the plan once per study day (`daily_missions.plan_json`, deterministic RNG seeded with the day) and runs it as an ordinary session (`mode = "daily"`); `ExerciseService.on_answer` callbacks mark items done and award the +50 XP bonus on completion. `services/review.py` implements SM-2 (`schedule()` is a pure function, unit-tested) over `review_items`; each review is logged in `activity` (kind `review`) for statistics and achievements.

### Exam simulation (Phase 10 ✅)
`services/exam.py`: blueprints (sections with format, count, points, difficulty range, minutes) are validated at load. Building samples topics weighted by `exam_weight`, avoids repeating generators, and converts part-I problems to 4-option multiple choice with `make_choice` (misconception values first). The live exam is in memory; the server owns the deadline and per-question time (`visit`). Grading writes `attempts` (answered only), `mistakes` (wrong), and one `exam_results` row whose `detail_json` is the complete report (so reports never depend on regenerating problems).

### Release hardening (Phase 12 ✅)
* `data/recovery.py`: before the database is opened, `check_and_recover` runs `PRAGMA quick_check` read-only. A damaged file (plus `-wal`/`-shm`) is renamed `mathos.db.damaged-<stamp>` and the newest snapshot that itself passes the check is copied in; the Georgian notice goes to `Application.notices_ka` → `app_info` → a dialog on start.
* `api._endpoint` binds arguments against the method signature first (wrong arity → `bad_request`), and endpoints coerce ids / numbers / objects (`_key`, `_int`, `_dict`); `tests/test_release.py` calls every endpoint with garbage and requires a non-`internal` envelope.
* `__main__._run_window` uses `edgechromium` on Windows; if the window cannot start, the same API is served by the local bridge in the default browser, and `devserver.stop_when_idle` stops it after 15 idle minutes.
* Installer: WebView2 registry check with a Georgian message, `CloseApplications=yes`, user data in `%APPDATA%\MathOS` is never touched by install, upgrade or uninstall.
* User guide in Georgian: `docs/USER_GUIDE_ka.md`.

### Several subjects (Phase 13 ✅)
* `content/subjects.json` lists the subjects (`ready` / `building` / `planned`, home route, mark). `mathos/subjects/registry.py` validates it; `Settings.subject` (last opened) and `Settings.ask_subject_on_start` (default on) live in `settings.json`, `SUBJECT_IDS` must equal the openable subjects (tested).
* Mathematics keeps its original content layout; every other subject has `content/<subject>/` and a module in `mathos/subjects/`. Shared across subjects: profile, XP/level, streak, study time, achievements, settings, backups.
* UI: `views/subjects.js` (chooser), `app.js` builds the sidebar from `MATH_NAV` / `GEORGIAN_NAV`; switching reloads the page with `?choose=1` so no listeners leak. Router has a per-subject `home`; a route of the other subject opens the current subject's home. `search` returns the open subject's results (Georgian items carry `route`).
* Planned DB change (Georgian stage 3, schema v2): a `subject` column on `attempts`, `sessions`, `mistakes`, `review_items`, `exam_results` so statistics, mistakes and the daily mission are per subject. Until then Georgian writes nothing to these tables.

### Georgian language & literature (all 8 stages done)
* `content/georgian/program.json` — copied from the NAEC "2026 წლის ერთიანი ეროვნული საგამოცდო პროგრამა ქართულ ენასა და ლიტერატურაში": language sections with items, literary terms (grouped by the program's semicolons), periods, authors (program order) → works (`kind`, `program_note_ka`, `parts_ka`). `exam_format.json` — structure and rules of the July 2026 test (I variant) and the general assessment criteria. Both files cite their sources; `load_georgian` validates ids, kinds, Georgian text, point sum = 60 and task numbering; tests pin the official lists.
* Stages: g1 framework + official program ✅ · g2 work cards (summary, characters, themes, devices, short quotations checked against the texts) and term definitions ✅ · g3 literature questions + practice (schema v2) ✅ · g4 language rules + exercises ✅ · g5 text editing (texts with seeded errors, diff against the corrected version, per-error explanation) ✅ · g6 reading comprehension ✅ · g7 essay (editor, timer, word count, structure checks, self-assessment by criteria, optional AI grading online with the student's own API key) ✅ · g8 exam simulation (16 + 10 + 34, 3 h) and progress ✅.
* Stage g2 ✅ (Phase 14): `content/georgian/authors.json`, `works/<id>.json` (66 cards), `terms.json` (67 definitions), `texts/<id>.md` (public-domain texts with `source:` front matter). Loaded by `mathos/subjects/georgian_cards.py`; the validator requires a card for every program author / work / term, checks every quotation word for word against the bundled text (`normalize_quote`: quote marks, dashes, whitespace and "/" line breaks ignored) and enforces the copyright rule (author died > 70 years ago, or `public_domain: true` for medieval authors with unknown year of death). Works under copyright have no text and no quotations.
* Reader: `ka_text` returns the student's own copy (`<user data>/texts/georgian/<id>.md`, saved atomically by `ka_save_text`, ≤ 2 M chars, id checked against `^[a-z0-9-]{1,80}$`) before the bundled text. Content is written from the primary texts and encyclopaedia articles — never copied from third-party analyses.
* Stage g3 ✅ (Phase 15): `content/georgian/questions/<work>.json` (hand-written: topic, q, answer, three wrong answers, explanation, optional `evidence_ka` checked word for word against the bundled text) + questions generated in `mathos/subjects/georgian_quiz.py` from the validated program and cards (`author:`, `kind:`, `quote:`, `term:`, `char:`, `period:`; fixed seed → stable distractors; near-synonym terms and ambiguous character names are excluded). `mathos/services/ka_practice.py`: in-memory sessions (options shuffled once), first answer counts, weights 4 = last wrong, 3 = unseen, 0.3 + days/15 = known; answers go to `ka_attempts` (schema v2) — separate from the mathematics `attempts`, so math mastery/stats/exams are unchanged; XP and streak go through `ProfileService`.
* Stage g4 ✅ (Phase 16): `content/georgian/language/<section>.json` — one topic per program item (`id` = `<section>-<item>`, rules, examples, typical mistakes, exercises with 1–3 wrong answers). `mathos/subjects/georgian_language.py` validates them (every item covered, ≥ 3 exercises, distinct options, Georgian text) and turns exercises into `Question`s of family `lang` (`lang:<topic>.<n>`, `lang_topic`, `section`), added to the same bank; `KaPracticeService` gains the scopes `language`, `lang_section`, `lang_topic` ("all" = literature only; `mistakes` / `new` take an optional part id `literature` / `language`). API `ka_language_topic`; UI `#/ka/language/<id>`, `#/ka/language-practice[/<session>]`. Exercises are self-written; facts were checked against grammar references, nothing was copied.
* Stage g5 ✅ (Phase 17): `content/georgian/editing/<id>.json` — self-written texts; errors are marked inline `{wrong|right|alt…}` (empty side = missing/superfluous token) with a parallel list of kind, rule topic and explanation. `mathos/subjects/georgian_editing.py` validates them (markup on token boundaries, kinds, topics, wrong ≠ right) and checks a rewrite: tokens (words with inner hyphens, punctuation; quotes/dashes/ellipsis normalised) are aligned with `difflib.SequenceMatcher`; an error is fixed when the student's tokens at its span (one-to-one mapping, or between the nearest matched neighbours) equal an accepted correction; every other difference is an "unneeded change"; coverage < 60 % = not a full rewrite. Known limit: a change right next to an error is attributed to that error. `KaEditingService` stores checks in `ka_edits` (schema v3) and gives 3 XP per point of improvement over the best result. API `ka_editing_list/text/check/history`; UI `#/ka/editing[/<id>]`.
* Stage g6 ✅ (Phase 18): `content/georgian/reading/<id>.json` — `work_id`, `passage_ka` (must occur word for word in `texts/<work_id>.md`, compared with `normalize_quote`), self-written questions (answer, three wrong, explanation, `evidence_ka` that must occur in the passage). `mathos/subjects/georgian_reading.py` validates; `KaReadingService` serves a set with options shuffled by seed `<set>:<attempt count>` (stable until the next submission), scores a full submission (chosen option texts), stores it in `ka_reading` (schema v4), 3 XP per point of improvement. API `ka_reading_list/set/submit`; UI `#/ka/reading[/<id>]` (passage beside questions; evidence segments split on " / " are highlighted).
* Stage g7 ✅ (Phase 19): `content/georgian/essay/criteria.json` (the ten criteria of the NAEC 2025 scheme; levels paraphrased, source cited) and `prompts.json` (statements tied to reading sets). `mathos/subjects/georgian_essay.py`: `analyze` (counts, formal rules, references to the work via stems of title/author/character names, relevance markers, a short list of slips that are wrong wherever they occur, comma places to check) and `score_self`. `KaEssayService` keeps drafts/submissions in `ka_essays` (schema v5). `mathos/services/ai_review.py`: `AiKeyStore` (`<user data>/ai.json`, never exported) and `AiReviewer` (Anthropic Messages API via `urllib`, injectable transport for tests; reply parsed from the first JSON object, criteria clamped, rules re-applied, errors mapped to Georgian messages).
* Stage g8 ✅ (Phase 20): `KaExamService` (`ka_exams`, schema v6): `start` picks the least-used editing text and two least-used reading sets with ten questions and a prompt, fixes `deadline_at = start + 180 min`; one open exam at a time (an expired one is finished on the next start); `save` stores sanitised drafts in `state_json`; `finish` grades editing with `georgian_editing.exam_points` (groups 8/2/6 by error kind; unneeded changes count as grammar or punctuation errors by their tokens), reading through `KaReadingService.submit`, and stores the essay via `KaEssayService.submit_new`; the essay's points are read live from its self-assessment (complete) or AI review. API `ka_exam_*`, `ka_progress`; UI `#/ka/exam[/<id>]`, `#/ka/progress`.

### Geography (stages 1–8 — complete)
* `content/geography/program.json` (NAEC 2026: `skills_ka`; `sections` with `id`, `n`, `name_ka`, `topics` → `id`, `name_ka`, `items_ka`) and `exam_format.json` (59 points, 160 min, 37 items; tasks `closed` 1–27 and `open` 28–37 with the 2025 test's `parts`, `rules_ka`; no pass mark — NAEC's geography guide gives none). `mathos/subjects/geography.py` validates (numbering, unique topic ids, sums of points/items/parts, sources) and serves overview/search (`geo_topic`, `geo_item`, `geo_task`); API `geo_overview`, `geo_program`, `geo_exam_format`; UI `views/geography.js`: `#/geo`, `#/geo/program`, `#/geo/exam-format`, placeholders `#/geo/soon/<part>`. Route prefix `/geo`.
* Stages g2 and g4 ✅ (Phase 32): `content/geography/cards.json` (one card per program topic in program order: `overview_ka`, `facts_ka`, `terms` `term_ka/def_ka`, `numbers` `value_ka/what_ka`) and `questions.json` (per topic: `q_ka`, `answer`, 3 `wrong`, `explain_ka`), built by `tools/geo_cards_build.py`, self-written. `geography_gen.build_terms` generates the term bank deterministically (`<topic>:<t2d|d2t|num>:<n>`, seeded per item; distractors from the same section first, never the same term defined on another card). The library adds `cards` (with `n`, `section…`), `terms`, `tests`, `card_list`, `card`, `card_topics`; search kinds `geo_term`, `geo_map`.
* Stage g3 ✅: `content/geography/maps.json` (`id`, `topic`, `title_ka`, `svg`, six questions) + `maps/*.svg`, built by `tools/geo_maps_build.py <Natural Earth folder>` with the history renderer (new: `admin1` regions from `ne_10m_admin_1_states_provinces`, `lake`/`dot` markers, smooth schematic lines, `simplify` + small-island removal for world maps, larger numbered markers). Markers are numbers only; questions "what is N" (distractors of the same category first) and "which number marks X" (numbers in order); every marker is checked (land / water / near its Natural Earth river / inside its country or Georgian region). Loader validation as in history (digits allowed as answers). `GeoMapService(HiMapService)` with `TABLE = "geo_tasks"` (HiMapService now takes the table from a class attribute).
* Stages g5–g6 ✅: `mathos/subjects/geography_gen.py` — `build_calc` (16 generators in 8 topics, `CALC`, seeded `geo-calc:<gen>:<attempt>`, duplicates skipped; number style `num()` — space-grouped thousands, decimal comma, real minus) and `build_charts` (SVG figures: climate diagram, population pyramid, bar, line, pie; every figure carries "სასწავლო მონაცემები"). `Exercise` gained an optional `figure` (sent by `public()` only when set); the player draws it with `svgNode` (`ui/js/svg.js`, shared with the maps). `GeoPracticeService(EnGrammarService)` — kinds `geo_terms`, `geo_tests`, `geo_calc`, `geo_charts`, each with its own table (schema v13); calc/chart topics are the generator groups. API `geo_cards`, `geo_card`, `geo_practice_overview/start(bank, …)`, `geo_map_list/geo_map/geo_map_submit`; `geo_overview.practice`; sessions through `en_practice_*`. UI `#/geo/cards[/<id>]`, `#/geo/{terms,tests,calc,charts}[/session/<id>]`, `#/geo/map[/<id>]` (the history map page, parametrised: `mapListView`/`mapTaskView`).
* Stage g7 ✅ (Phase 33): `content/geography/open.json` + `open/*.svg`, built by `tools/geo_open_build.py <Natural Earth folder>` (charts from `geography_gen`, maps from the history renderer: hazard zones, a point from coordinates, the political map, every region highlighted on the admin-1 layer; topographic fragments and disaster drawings are drawn in the builder). A task = one test position (`type` 28–37) with `intro_ka`, `figures`, optional `table`, and questions of four check kinds — `text` (`keys` = element groups of word stems, `per` elements = 1 point), `num` (`value`, `tol`; numbers parsed with space-grouped thousands and decimal commas), `set` (exact set of integers), `pick` (one letter A–E and no other); the points per position are fixed (`geography_open.POINTS`, 32 in all). Region tasks carry a `region` block (centre, official area, 2014 census population — the eleven sum to the census total — density, nature, economy, reasons, challenges). `geography_open.check` validates (points per type, a check for every question, plain SVGs, every type present); `estimate` gives the first estimate. `GeoOpenService` mirrors `HiOpenService` on `geo_tasks` (`task = 'open'`): submit → estimate + model, assess (3 XP per point of improvement, once per attempt), `ai_review` via `AiReviewer.review_geo` (`SYSTEM_GEO`), `regions()`. API `geo_open_list/get/submit/attempt/assess/ai/history`, `geo_regions`; UI `views/geoopen.js`: `#/geo/open[/<id>]`, `#/geo/regions`; `assessmentPanel` (hiopen.js) takes the endpoints as options.
* Stage g8 ✅: `GeoExamService` (`geo_exams`, schema v14): `start` picks one closed question per topic, four calculations of different groups and three figure questions of different types (options shuffled), plus the least used open task of every position; deadline = start + 160 min; one open exam at a time (an expired one is finished on the next start); `save` keeps sanitised state; `finish` grades 1–27 and submits every answered open task through `GeoOpenService` — the total reads the open tasks' current scores (self/AI assessment once given). `progress` combines topics, calculation/figure groups, maps, open tasks and exams. API `geo_exam_*`, `geo_progress`; UI `#/geo/exam[/<id>]`, `#/geo/progress`.

### Physics (stages 1–8, complete)
* `content/physics/program.json` (NAEC 2026 physics program: `skills` with their points, `topics` with `id`, `n`, `name_ka`, `items_ka` — the document's sentences, built by `tools/ph_program_build.py <program.txt>`) and `exam_format.json` (63 points, 180 min, 41 items: `closed` 1–35 with five options, `matching` 36–37 with `parts`, `problems` 38–41 with `parts` and `rules_ka`; `pass_ka` 16 points). `mathos/subjects/physics.py` validates and serves overview/search (`ph_topic`, `ph_item`, `ph_task`, `ph_term`, `ph_formula`); API `ph_overview`, `ph_program`, `ph_exam_format`; UI `views/physics.js` and `views/phopen.js`, route prefix `/ph`.
* Stage f2 ✅: `content/physics/cards.json` (`tools/ph_cards_build.py`): per topic `overview_ka`, `facts_ka` (inline math `$…$`), `formulas` (`tex`, `what_ka`), `quantities` (`sym`, `name_ka`, `unit_ka`), `terms`, `constants` (`value` LaTeX, `what_ka`). `physics_gen.build_drill` generates kinds `terms` (t2d/d2t), `formulas` (f2w/w2f — distractors never share the formula or its left-side quantity), `units` (q2u; u2q only for units owned by one quantity), `constants` (values without their symbol). `PhPracticeService(EnGrammarService)`, kind `ph_drill`, table `ph_drill_attempts` (schema v15). API `ph_cards`, `ph_card`, `ph_drill_overview/start`; UI `#/ph/cards[/<id>]`, `#/ph/drill[/session/<id>]`; `math.richText` draws `$…$` in the shared player (`KINDS.ph_drill.math`).
* Stages f3–f5 ✅ (Phase 35): `content/physics/matching.json` (`tools/ph_matching_build.py`: `letters` ა–ვ; tasks with `kind` change|units, `left` 6, `right` 6, `answer` = list of letter lists per item, `explain_ka`), `questions.json` (`tools/ph_questions_build.py`: five options), and `physics_calc.build_calc` (29 generators, seeded `ph-calc:<gen>:<attempt>`, `tex_numbers` turns decimal commas inside `$…$` into `{,}`). `PhPracticeService` now has kinds `ph_drill`, `ph_tests`, `ph_calc` (tables `ph_drill_attempts`, `ph_test_attempts`, `ph_calc_attempts`); `PhMatchingService` grades with `score_columns` (a column is right only if exactly its letters are marked; score = right columns − 1) and stores in `ph_tasks` (`task = 'matching'`, schema v16). API `ph_practice_overview/start(bank, …)`, `ph_matching_list/get/submit`; UI `#/ph/{tests,calc}[/session/<id>]`, `#/ph/matching[/<id>]` (36-cell grid). The player has five letters and keys 1–5.
* Stages f6–f8 ✅ (Phase 36): `physics_fig` draws plain SVG (a `Plot` grid with axes and ticks, circuit symbols and layouts, a lens on a scaled axis, a lever, a mirror, force vectors); `physics_graphs.build_graphs` (20 generators, seeded `ph-graph:<gen>:<attempt>`, `_fit` picks a grid step on which every key value lies) → `Exercise(kind="graph", figure=svg)`, practice kind `ph_graphs` (table `ph_graph_attempts`). `content/physics/problems.json` (`tools/ph_problems_build.py` — figures generated into the JSON; `check()` re-computes the answers): problems with `points` 3|5, `topic`, `text_ka`, `figure`, `questions` (`model_ka` — one string per 1-point step, `check.values`/`check.keys` for the first estimate), `notes_ka`. `physics_problems` validates, estimates (`numbers` reads `2·10⁻⁴`, `1,2*10^-4`, thin-space thousands) and shapes the public view; `PhProblemService` (like `GeoOpenService`, `ph_tasks` with `task = 'problem'`, `review_ph` with `SYSTEM_PH`). `PhExamService` (table `ph_exams`, schema v17): 35 closed (2 tests per topic + 9 graphs + 6 calc, program order), 36–37 two `change` matching tasks on different topics, 38 one 3-point problem, 39–41 three 5-point problems on other topics — least practised first; `finish` grades 1–35, submits matching through `PhMatchingService` and problems through `PhProblemService`; `progress` per topic for drill/tests/calc/graphs. API `ph_problem_*`, `ph_exam_*`, `ph_progress`; UI `#/ph/graphs[/session/<id>]`, `#/ph/problems[/<id>]`, `#/ph/exam[/<id>]`, `#/ph/progress`. `assessmentPanel` renders `$…$` when the attempt has `math: true`.

### History (stages 1–8 — complete)
* `content/history/program.json` (NAEC 2026 history program: 11 sections with `id`, `n`, `name_ka`, `items_ka`) and `exam_format.json` (60 points, 160 min, 4 task types with `numbers`, points, description/checks/scoring texts from NAEC's guide; task 37's parts and rules; sources). `mathos/subjects/history.py` validates (numbering, unique ids, sums, parts, sources) and serves overview/search; API `hi_overview`, `hi_program`, `hi_exam_format`; UI `#/hi`, `#/hi/program`, `#/hi/exam-format`, placeholders `#/hi/soon/<part>`. Route prefix `/hi` in `PREFIX_BY_SUBJECT`.
* Stages h2–h4 ✅ (Phase 28): `content/history/cards.json` (one card per program section, in program order: `overview_ka`, `facts_ka`, `dates` with `when_ka`, numeric `year` — negative = BC, fractions only to order events within a year — `event_ka`, `approx`; `persons` `name_ka/about_ka`; `terms` `term_ka/def_ka`) and `questions.json` (per section: `q_ka`, `answer`, 3 `wrong`, `explain_ka`); both built by `tools/hi_cards_build.py`, self-written. `history.build_chronology` generates the chronology bank deterministically (ids `<section>:<d2e|e2d|early|order|p2a|a2p|t2d|d2t>:<n>`, `random.Random("hi-chrono:<section>")`): `date_span` turns `when_ka` into a year interval (ranges parsed, approximate dates ±100), `dates_clash` = same text or overlapping intervals; distractors never clash with the right date; "earliest"/order sets need non-clashing dates ≥ 300 years apart when approximate; distractors come from the same section first, then neighbours. `HiPracticeService` (`services/hi_practice.py`) subclasses `EnGrammarService` (class attributes `TABLE`, `PREFIX`, `DIRS`): `kind="chrono"` → `hi_attempts`, `kind="tests"` → `hi_test_attempts` (schema v10), `config.dir` = `dates|persons|terms`. API `hi_cards`, `hi_card`, `hi_chrono_overview/start`, `hi_tests_overview/start`; sessions use `en_practice_state/answer/next/stop` (routed by `_en_practice`). UI `#/hi/cards[/<id>]`, `#/hi/chronology[/session/<id>]`, `#/hi/tests[/session/<id>]`; the English player (`engrammar.js`, `KINDS`) serves both.
* Stage h5 ✅ (Phase 29): `content/history/maps.json` (per map: `id`, `section`, `title_ka`, `svg` path, `width/height`, six questions `q_ka/answer/wrong/explain_ka`) and `content/history/maps/<id>.svg`, built by `tools/hi_maps_build.py <Natural Earth folder>` with the renderer `tools/hi_maps_engine.py` (build-time only: `shapely`, `pyshp`). The renderer projects lon/lat (equirectangular, cos of the mid-latitude), draws Natural Earth land/lakes/rivers, historical regions as hand-drawn polygons clipped to land or to present-day countries (`minus_countries`, `minus_regions`), routes as Catmull-Rom arrows, cities/battles/peaks, a legend and a title box; the build asserts 45 point-in-region checks (e.g. Akhaltsikhe inside the Ottoman region, Grozny outside the occupied zone in 1942). `load_history` validates (six questions, 1 + 3 different options, a plain `<svg>` without scripts) and fixes the option order with `random.Random("hi-map:<id>:<n>")`. `HiMapService` (`services/hi_maps.py`) mirrors English reading: whole-task submit, results in `hi_tasks` (schema v11, `task = 'map'`), 3 XP per point of improvement. API `hi_map_list`, `hi_map`, `hi_map_submit`; UI `#/hi/map[/<id>]` — the SVG is parsed with `DOMParser` and placed inline so it inherits the app's Georgian font.
* Stages h6–h8 ✅ (Phase 30): `content/history/events.json` (task 37: `event_ka`, four questions 1+1+1+2, `causes`/`positive`/`negative`/`analogies` with model texts and `keys` = word stems) and `sources.json` (task 38: author, work, edition, URL, intro, verbatim `paragraphs` with `[…]` for cuts, `glossary`, ten questions worth 14 with `model_ka`, `keys` = one stem list per scoring element, `own` for opinion questions), built by `tools/hi_open_build.py <folder of fetched texts>` (Wikisource `action=raw` pages; Matsne pages for the acts). `subjects/history_open.py`: validation, `norm` (old letters ჴ ჳ ჲ… folded), `estimate_event` (cause found; side found + argument heuristics — ≥ 10 words or a causal marker; analogy found + length for one/two arguments), `estimate_source` (points = elements found, capped). `HiOpenService(kind="event"|"source")` (`services/hi_open.py`): `submit` → `hi_tasks` row with the estimate as score and `answers_json = {answers, auto, self, ai}`; `assess` stores the self-assessment (the score), XP 3/point of improvement once per attempt; `ai_review` → `AiReviewer.review_hi` (`SYSTEM_HI`, `build_request_hi`, `parse_reply_hi`: clamp per question). `HiExamService` (`services/hi_exam.py`, `hi_exams`, schema v12): 35 closed questions (≥ 2 per topic, program order, option order fixed in `items_json`), least-used map/event/source, 160 min deadline; `finish` grades the closed part itself and the rest through `HiMapService.submit` / `HiOpenService.submit`, so the total updates when tasks 37–38 are assessed; 1 XP per closed point. API `hi_open_*`, `hi_exam_*`, `hi_progress`; UI `views/hiopen.js` (`#/hi/event[/<id>]`, `#/hi/source[/<id>]`, `#/hi/exam[/<id>]`, `#/hi/progress`). Note: `hi_overview` uses `exam_sim` (not `exam`, which is the format).
* Stages: h1 program + format ✅ · h2 topic cards · h3 chronology and persons · h4 closed tasks (1–35) · h5 map analysis (36) · h6 event analysis (37) · h7 source analysis (38) · h8 exam simulation and progress.

### English (complete except listening)
* `content/english/program.json` (NAEC 2026 foreign-languages program: level, skills, the English grammar list) and `exam_format.json` (7 tasks, 55 items, 70 points, 150 min; essay criteria Fluency/Accuracy 8 + 8 with bands; sources cited). `mathos/subjects/english.py` validates (sums, B1, unique grammar ids, sources) and serves overview/search; API `en_overview`, `en_program`, `en_exam_format`; UI `#/en`, `#/en/program`, `#/en/exam-format`, placeholders `#/en/soon/<part>`. The shell picks navigation and the subject's route prefix from `NAV_BY_SUBJECT` / `PREFIX_BY_SUBJECT`.
* Stage e2 ✅ (Phase 22): `content/english/grammar.json` — topics in the program's order (validated against `program.json`): `rules_ka`, `examples` (`en`, `note_ka`), `mistakes` (`wrong_en`, `right_en`, `note_ka`), `exercises` (`q_en` with one `___` gap or a question, `answer`, 2–3 `wrong`, `explain_ka`); exercise ids are `<topic>-NN` by position. `EnGrammarService` (`mathos/services/en_grammar.py`) works like the Georgian practice: in-memory sessions, first answer counts, weights 4 = last wrong, 3 = unseen, 0.3 + days/15 = known; rows in `en_attempts` (schema v7). API `en_grammar_overview/topic`, `en_practice_start/state/answer/next/stop`; UI `#/en/grammar`, `#/en/grammar/<id>`, `#/en/grammar/session/<id>`.
* Stage e3 ✅ (Phase 23): `content/english/vocabulary.json` (themes → words `en/pos/ka/ex_en`; `families`; `word_formation` items with explicit wrong forms) and `vocab_texts.json` (task-4 texts: `text_en` with `{1}`…`{12}`, sorted `words` (14), `gaps` with answer and explanation, `extra` (2)). `mathos/subjects/english_vocab.py` validates (the example must contain the word; each text: gaps in order, every answer once, exactly two extra words) and generates translation items with seed `<theme>:<word>:<direction>`; distractors share no 4-letter Georgian stem with the answer. The generic `Exercise` dataclass now serves grammar too. `EnGrammarService(kind="vocab")` is a second instance of the practice service (topics `v-<theme>`, `v-families`; attempts in `en_attempts`, statistics filtered by topic); `api._en_practice` routes `en_practice_state/answer/next/stop` to the service holding the session. `EnTaskService` (`mathos/services/en_tasks.py`) grades task-4 submissions into `en_tasks` (schema v8; column `task` so tasks 2, 3, 5, 6 can share it). API `en_vocab_overview/theme/start`, `en_task4_list/text/submit`; UI `#/en/vocabulary[/<theme>|/families|/texts/<id>|/session/<id>]`.
* Stage e4 ✅ (Phase 24): `content/english/reading.json` — texts with `task: matching` (paragraphs A–F with `who`, `q_intro`, questions with a letter answer) or `task: mc` (`text_en`, paragraphs split on blank lines; questions with `options` and an index `answer`); each question has `evidence` (validated: in the answer paragraph only / in the text) and `explain_ka`. `mathos/subjects/english_reading.py` validates and grades (`check_reading`); `EnReadingService` (`mathos/services/en_reading.py`) stores submissions in `en_tasks` with task `reading-matching` / `reading-mc`. API `en_reading_list/text/submit`; UI `#/en/reading[/<id>]` (text beside the questions; evidence marked after checking).
* Stage e5 ✅ (Phase 25): `content/english/use_of_english.json` — `cloze` (texts with `{1}`…`{12}`, each gap: four `options`, index `answer`, `topic` = a `grammar.json` id, `explain_ka`) and `dialogues` (`lines` with `who` + `text` or `gap`, `sentences` A–H shuffled by a fixed seed, `gaps` with the right letter, `extra`). `mathos/subjects/english_use.py` validates and grades (`check_use`); `EnUseService` (`mathos/services/en_use.py`) stores submissions in `en_tasks` (`grammar-cloze`, `dialogue`). API `en_use_list/item/submit`; UI `#/en/use[/<id>]`.
* Stages e7–e8 ✅ (Phase 26): `content/english/essay.json` (prompts, useful language, tips). `mathos/subjects/english_essay.py`: `count_words` (regex `[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*`), `caps_for` (0 / 2 / 4 / 8 per criterion), `analyze` (notes, linkers, opinion, repetition ≥ 5, capitalised mid-sentence words outside a small allow-list, slips — the "he/she/it don't/have" patterns are skipped after an auxiliary), `score_self`. `EnEssayService` (`en_essays`, schema v9) mirrors the Georgian essay service; `AiReviewer.review_en` uses its own system prompt and `parse_reply_en` (clamp + cap); one key store for both subjects. `EnExamService` (`en_exams`): `items_json` holds one id per part (least used by `en_tasks`/`en_essays` counts); `finish` grades through `EnReadingService`/`EnTaskService`/`EnUseService` and `EnEssayService.submit_new`; `auto_points` + essay points (self or AI) = total of 62. API `en_essay_*`, `en_exam_*`, `en_progress`; UI `#/en/essay[/<id>]`, `#/en/exam[/<id>]`, `#/en/progress`.
* Stages: e1 program + format ✅ · e2 grammar rules + exercises ✅ · e3 vocabulary and word formation (task 4) ✅ · e4 reading (tasks 2–3) ✅ · e5 grammar cloze + dialogue (tasks 5–6) ✅ · e6 listening (task 1) — skipped (offline app, no recordings) · e7 essay (task 7) ✅ · e8 exam simulation and progress ✅.

## 10. Phased implementation plan

Each phase ends with: app runs · `pytest` green · previous features re-verified · short changelog.

| # | Phase | Deliverables | Acceptance |
|---|---|---|---|
| **1** ✅ | Architecture + setup | This doc; package skeleton; paths/config/logging; content models + loader + validator + search index; answer equivalence engine; full curriculum tree; seed formula cards; pywebview shell + dev bridge; design system; vendored KaTeX/fonts; build scripts; tests | Window opens, shell navigates, curriculum + formula data load and validate, answer tests pass |
| **2** ✅ | DB + local profile | migrations, repositories, profile/onboarding, settings, streak logic (04:00 boundary), rolling backups, export/import JSON | Restart keeps everything; corrupted-import rejected |
| **3** ✅ | Dashboard + HUD | dashboard widgets, level/XP, goal ring, recommendation card (simple rules until P7), animations | Real data on every widget |
| **4** ✅ | Formula library + Learn + Search | formula grid/card pages (all 10 sections), topic pages, global search, 81 formula cards | Search "პითაგორას თეორემა", "sin 30", "სამკუთხედის ფართობი" work |
| **5** ✅ | Exercise system | generator framework with independent verification, 56 generators across all 10 sections, ExerciseService (hints, reveal, adaptive difficulty, timer, XP, mistakes), practice setup + player + summary | contract tests for every generator × difficulty × 12 seeds (+ 40-seed sweep), KaTeX test over all generated LaTeX, UI flow test |
| **6** ✅ | Step-by-step solutions | Step/StepBuilder, phrasebook, hints 1–3, misconceptions, exam write-up mode | Every generator yields valid hints + write-up |
| **7** ✅ | Progress + statistics | mastery engine, skill_state, charts (week/month/all), heatmap | Replay tests of mastery |
| **8** ✅ | Mistake notebook | auto-save wrong answers, why-wrong, filters, practice-mistakes mode, SR on mistakes | |
| **9** ✅ | Daily mission + recommendations + formula review + achievements | mission planner, summary screen, formula flashcards, achievements | |
| **10** ✅ | National exam simulation | blueprints (sections, timing, points), strict UI, report with time/mistake analysis | |
| **11** ✅ | Polish | transitions, sounds (optional), calculator panel, accessibility, empty states, performance | |
| **12** ✅ | Testing + packaging | full regression, installer, Desktop shortcut, upgrade path keeps data | Fresh-Windows install test |
| **13** ✅ | Subjects + Georgian stage 1 | subject registry + chooser, per-subject shell/search/shortcuts, official 2026 Georgian program and exam format | lists match the NAEC documents (tests) |
| **14+** | Georgian stages 2–8 | see "Georgian language & literature" above | per stage |

Content growth runs in parallel after Phase 5: every new generator/formula only needs a content file + generator class + its tests.


## Website (`mathos/web`, stage W1)

* `ContentBundle` (app.py) — everything from `content/`, loaded once; `Application.build(paths, bundle=…, ai_store=…)`
  builds a user's application over it. The desktop app calls `build()` without them (unchanged behaviour).
* `web/accounts.py` — `AccountStore` (`accounts.db`: `users` with `plan`/`plan_until` for W2, `sessions` with SHA-256
  token hashes), scrypt passwords, `RateLimiter`.
* `web/users.py` — `UserApps`: one `Application` per user (`users/<id>/`, same layout as the desktop data folder),
  a per-user lock serializes that user's requests, LRU closing; `ServerAiKeyStore` (`MATHOS_AI_KEY` or `ai.json`).
* `web/webapi.py` — `WebApi(Api)`: export as text, `app_info.web`, AI key endpoints refused, no server paths.
* `web/server.py` — `WebServer` (WSGI): `/login`, `/auth/*`, `/api/<endpoint>`, static `ui/`; security headers and checks
  listed in its docstring. `web/__main__.py` — `serve` (waitress, or the stdlib server with `--dev`), `users`, `admin`, `ai-key`.
* UI: `ui/web/login.{html,js,css}`; `bridge.js` redirects to `/login` on 401; `env.web` (app-state.js) switches the
  few texts that talk about "your computer"; `settings.js` shows the account panel.
