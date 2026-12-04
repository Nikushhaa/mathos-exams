"""Versioned schema migrations.

Rules: migrations are append-only. Never edit a released migration — add a new
one. Each runs in a transaction together with the version bump, so a crash
mid-upgrade leaves the previous version intact.
"""

from __future__ import annotations

MIGRATIONS: list[tuple[int, str]] = [
    (1, """
CREATE TABLE profile (
  id              INTEGER PRIMARY KEY CHECK (id = 1),
  name            TEXT NOT NULL,
  created_at      TEXT NOT NULL,
  xp              INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
  daily_goal      INTEGER NOT NULL DEFAULT 10,
  streak_current  INTEGER NOT NULL DEFAULT 0,
  streak_best     INTEGER NOT NULL DEFAULT 0,
  last_study_day  TEXT,
  streak_freezes  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE study_sessions (
  id              INTEGER PRIMARY KEY,
  mode            TEXT NOT NULL,
  study_day       TEXT NOT NULL,
  started_at      TEXT NOT NULL,
  ended_at        TEXT,
  active_seconds  INTEGER NOT NULL DEFAULT 0,
  config_json     TEXT
);
CREATE INDEX ix_sessions_day ON study_sessions(study_day);

CREATE TABLE attempts (
  id               INTEGER PRIMARY KEY,
  session_id       INTEGER REFERENCES study_sessions(id) ON DELETE SET NULL,
  answered_at      TEXT NOT NULL,
  study_day        TEXT NOT NULL,
  generator_id     TEXT NOT NULL,
  seed             INTEGER NOT NULL,
  topic_id         TEXT NOT NULL,
  skills           TEXT NOT NULL DEFAULT '[]',
  difficulty       INTEGER NOT NULL CHECK (difficulty BETWEEN 1 AND 6),
  user_answer      TEXT,
  is_correct       INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  hints_used       INTEGER NOT NULL DEFAULT 0,
  solution_viewed  INTEGER NOT NULL DEFAULT 0,
  time_ms          INTEGER NOT NULL DEFAULT 0,
  misconception_id TEXT,
  xp_awarded       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_attempts_topic ON attempts(topic_id, answered_at);
CREATE INDEX ix_attempts_day   ON attempts(study_day);

CREATE TABLE skill_state (
  skill_id        TEXT PRIMARY KEY,
  topic_id        TEXT NOT NULL,
  attempts        INTEGER NOT NULL DEFAULT 0,
  correct         INTEGER NOT NULL DEFAULT 0,
  avg_time_ms     INTEGER NOT NULL DEFAULT 0,
  ewma            REAL NOT NULL DEFAULT 0,
  mastery         REAL NOT NULL DEFAULT 0,
  stability_days  REAL NOT NULL DEFAULT 2,
  last_practiced  TEXT
);

CREATE TABLE review_items (
  item_type      TEXT NOT NULL,
  item_id        TEXT NOT NULL,
  ease           REAL NOT NULL DEFAULT 2.5,
  interval_days  REAL NOT NULL DEFAULT 0,
  reps           INTEGER NOT NULL DEFAULT 0,
  lapses         INTEGER NOT NULL DEFAULT 0,
  due_at         TEXT NOT NULL,
  last_grade     INTEGER,
  last_reviewed  TEXT,
  PRIMARY KEY (item_type, item_id)
);
CREATE INDEX ix_review_due ON review_items(due_at);

CREATE TABLE mistakes (
  id               INTEGER PRIMARY KEY,
  attempt_id       INTEGER REFERENCES attempts(id) ON DELETE SET NULL,
  generator_id     TEXT NOT NULL,
  seed             INTEGER NOT NULL,
  topic_id         TEXT NOT NULL,
  problem_snapshot TEXT NOT NULL,
  user_answer      TEXT,
  correct_answer   TEXT NOT NULL,
  why_wrong        TEXT,
  created_at       TEXT NOT NULL,
  resolved         INTEGER NOT NULL DEFAULT 0,
  times_retried    INTEGER NOT NULL DEFAULT 0,
  note             TEXT
);

CREATE TABLE achievements (
  achievement_id TEXT PRIMARY KEY,
  unlocked_at    TEXT NOT NULL
);

CREATE TABLE daily_missions (
  study_day       TEXT PRIMARY KEY,
  plan_json       TEXT NOT NULL,
  completed_count INTEGER NOT NULL DEFAULT 0,
  completed_at    TEXT,
  summary_json    TEXT
);

CREATE TABLE exam_results (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER REFERENCES study_sessions(id) ON DELETE SET NULL,
  blueprint_id TEXT NOT NULL,
  started_at   TEXT,
  finished_at  TEXT,
  score        REAL,
  max_score    REAL,
  detail_json  TEXT NOT NULL
);

CREATE TABLE lesson_progress (
  topic_id   TEXT PRIMARY KEY,
  status     TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE activity (
  id          INTEGER PRIMARY KEY,
  at          TEXT NOT NULL,
  study_day   TEXT NOT NULL,
  kind        TEXT NOT NULL,
  ref_id      TEXT,
  detail_json TEXT
);
CREATE INDEX ix_activity_at ON activity(at);
"""),
    # v2 (Phase 14 → 1.3.0): Georgian literature practice. Kept apart from ``attempts`` so that the
    # mathematics statistics, mastery and exam numbers are never mixed with Georgian answers.
    (2, """
CREATE TABLE ka_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER REFERENCES study_sessions(id) ON DELETE SET NULL,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  question_id  TEXT NOT NULL,
  family       TEXT NOT NULL,
  work_id      TEXT,
  author_id    TEXT,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ka_attempts_q    ON ka_attempts(question_id, answered_at);
CREATE INDEX ix_ka_attempts_work ON ka_attempts(work_id);
CREATE INDEX ix_ka_attempts_day  ON ka_attempts(study_day);
"""),
    # v3 (Phase 17 → 1.5.0): Georgian text editing — one row per checked rewrite.
    (3, """
CREATE TABLE ka_edits (
  id           INTEGER PRIMARY KEY,
  text_id      TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  mode         TEXT NOT NULL DEFAULT 'edit',
  fixed        INTEGER NOT NULL,
  total        INTEGER NOT NULL,
  extra        INTEGER NOT NULL DEFAULT 0,
  answer_text  TEXT NOT NULL,
  missed_json  TEXT NOT NULL DEFAULT '[]',
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ka_edits_text ON ka_edits(text_id, submitted_at);
CREATE INDEX ix_ka_edits_day  ON ka_edits(study_day);
"""),
    # v4 (Phase 18 → 1.6.0): Georgian reading comprehension — one row per submitted set.
    (4, """
CREATE TABLE ka_reading (
  id           INTEGER PRIMARY KEY,
  set_id       TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  score        INTEGER NOT NULL,
  total        INTEGER NOT NULL,
  answers_json TEXT NOT NULL DEFAULT '[]',
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ka_reading_set ON ka_reading(set_id, submitted_at);
CREATE INDEX ix_ka_reading_day ON ka_reading(study_day);
"""),
    # v5 (Phase 19 → 1.7.0): Georgian essays — drafts, submitted texts, self-assessment, optional AI review.
    (5, """
CREATE TABLE ka_essays (
  id           INTEGER PRIMARY KEY,
  prompt_id    TEXT NOT NULL,
  statement_ka TEXT NOT NULL,
  created_at   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  text         TEXT NOT NULL DEFAULT '',
  words        INTEGER NOT NULL DEFAULT 0,
  time_ms      INTEGER NOT NULL DEFAULT 0,
  submitted_at TEXT,
  self_json    TEXT,
  ai_json      TEXT,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ka_essays_prompt ON ka_essays(prompt_id);
CREATE INDEX ix_ka_essays_day    ON ka_essays(study_day);
"""),
    # v6 (Phase 20 → 1.8.0): Georgian exam simulation — the three parts in one 3-hour session.
    (6, """
CREATE TABLE ka_exams (
  id              INTEGER PRIMARY KEY,
  started_at      TEXT NOT NULL,
  deadline_at     TEXT NOT NULL,
  finished_at     TEXT,
  study_day       TEXT NOT NULL,
  editing_text_id TEXT NOT NULL,
  reading_options TEXT NOT NULL,
  reading_set_id  TEXT,
  state_json      TEXT NOT NULL DEFAULT '{}',
  editing_points  INTEGER,
  reading_points  INTEGER,
  essay_id        INTEGER,
  result_json     TEXT
);
CREATE INDEX ix_ka_exams_day ON ka_exams(study_day);
"""),
    # v7 (Phase 22 → 1.10.0): English grammar practice — first answer to each exercise of a session.
    (7, """
CREATE TABLE en_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_en_attempts_ex    ON en_attempts(exercise_id, answered_at);
CREATE INDEX ix_en_attempts_topic ON en_attempts(topic);
CREATE INDEX ix_en_attempts_day   ON en_attempts(study_day);
"""),
    # v8 (Phase 23 → 1.11.0): English test-format tasks on a whole text (task 4 now; later tasks 2, 3, 5, 6).
    (8, """
CREATE TABLE en_tasks (
  id           INTEGER PRIMARY KEY,
  task         TEXT NOT NULL,
  set_id       TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  score        INTEGER NOT NULL,
  total        INTEGER NOT NULL,
  answers_json TEXT NOT NULL DEFAULT '{}',
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_en_tasks_set ON en_tasks(task, set_id, submitted_at);
CREATE INDEX ix_en_tasks_day ON en_tasks(study_day);
"""),
    # v9 (Phase 26 → 1.14.0): English essays and the English exam simulation.
    (9, """
CREATE TABLE en_essays (
  id           INTEGER PRIMARY KEY,
  prompt_id    TEXT NOT NULL,
  prompt_en    TEXT NOT NULL,
  created_at   TEXT NOT NULL,
  updated_at   TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  text         TEXT NOT NULL DEFAULT '',
  words        INTEGER NOT NULL DEFAULT 0,
  time_ms      INTEGER NOT NULL DEFAULT 0,
  submitted_at TEXT,
  self_json    TEXT,
  ai_json      TEXT,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_en_essays_prompt ON en_essays(prompt_id);
CREATE TABLE en_exams (
  id           INTEGER PRIMARY KEY,
  started_at   TEXT NOT NULL,
  deadline_at  TEXT NOT NULL,
  finished_at  TEXT,
  study_day    TEXT NOT NULL,
  items_json   TEXT NOT NULL,
  state_json   TEXT NOT NULL DEFAULT '{}',
  auto_points  INTEGER,
  essay_id     INTEGER,
  result_json  TEXT
);
CREATE INDEX ix_en_exams_day ON en_exams(study_day);
"""),
    # v10 (history h2–h4 → 1.16.0): answers to the chronology/persons practice and to the closed history questions.
    (10, """
CREATE TABLE hi_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_hi_attempts_ex  ON hi_attempts(exercise_id, answered_at);
CREATE INDEX ix_hi_attempts_day ON hi_attempts(study_day);
CREATE TABLE hi_test_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_hi_test_attempts_ex  ON hi_test_attempts(exercise_id, answered_at);
CREATE INDEX ix_hi_test_attempts_day ON hi_test_attempts(study_day);
"""),
    # v11 (history h5 → 1.17.0): whole-task results in history (the map task now; event and source analysis later).
    (11, """
CREATE TABLE hi_tasks (
  id           INTEGER PRIMARY KEY,
  task         TEXT NOT NULL,
  set_id       TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  score        INTEGER NOT NULL,
  total        INTEGER NOT NULL,
  answers_json TEXT NOT NULL DEFAULT '{}',
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_hi_tasks_set ON hi_tasks(task, set_id, submitted_at);
CREATE INDEX ix_hi_tasks_day ON hi_tasks(study_day);
"""),
    # v12 (history h6–h8 → 1.18.0): the history exam simulation (tasks 37 and 38 themselves live in hi_tasks).
    (12, """
CREATE TABLE hi_exams (
  id           INTEGER PRIMARY KEY,
  started_at   TEXT NOT NULL,
  deadline_at  TEXT NOT NULL,
  finished_at  TEXT,
  study_day    TEXT NOT NULL,
  items_json   TEXT NOT NULL,
  state_json   TEXT NOT NULL DEFAULT '{}',
  result_json  TEXT,
  total        INTEGER
);
CREATE INDEX ix_hi_exams_day ON hi_exams(study_day);
"""),
    # v13 (geography g2–g6 → 1.20.0): answers to the four geography practice banks and the map task results.
    (13, """
CREATE TABLE geo_term_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_geo_term_attempts_ex  ON geo_term_attempts(exercise_id, answered_at);
CREATE INDEX ix_geo_term_attempts_day ON geo_term_attempts(study_day);
CREATE TABLE geo_test_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_geo_test_attempts_ex  ON geo_test_attempts(exercise_id, answered_at);
CREATE INDEX ix_geo_test_attempts_day ON geo_test_attempts(study_day);
CREATE TABLE geo_calc_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_geo_calc_attempts_ex  ON geo_calc_attempts(exercise_id, answered_at);
CREATE INDEX ix_geo_calc_attempts_day ON geo_calc_attempts(study_day);
CREATE TABLE geo_chart_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_geo_chart_attempts_ex  ON geo_chart_attempts(exercise_id, answered_at);
CREATE INDEX ix_geo_chart_attempts_day ON geo_chart_attempts(study_day);
CREATE TABLE geo_tasks (
  id           INTEGER PRIMARY KEY,
  task         TEXT NOT NULL,
  set_id       TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  score        INTEGER NOT NULL,
  total        INTEGER NOT NULL,
  answers_json TEXT NOT NULL DEFAULT '{}',
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_geo_tasks_set ON geo_tasks(task, set_id, submitted_at);
CREATE INDEX ix_geo_tasks_day ON geo_tasks(study_day);
"""),
    # v14 (geography g7–g8 → 1.21.0): the geography exam simulation (open tasks 28–37 themselves live in geo_tasks).
    (14, """
CREATE TABLE geo_exams (
  id           INTEGER PRIMARY KEY,
  started_at   TEXT NOT NULL,
  deadline_at  TEXT NOT NULL,
  finished_at  TEXT,
  study_day    TEXT NOT NULL,
  items_json   TEXT NOT NULL,
  state_json   TEXT NOT NULL DEFAULT '{}',
  result_json  TEXT,
  total        INTEGER
);
CREATE INDEX ix_geo_exams_day ON geo_exams(study_day);
"""),
    # v15 (physics f1–f2 → 1.22.0): answers to the physics drill (terms, formulas, units, constants).
    (15, """
CREATE TABLE ph_drill_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ph_drill_attempts_ex  ON ph_drill_attempts(exercise_id, answered_at);
CREATE INDEX ix_ph_drill_attempts_day ON ph_drill_attempts(study_day);
"""),
    # v16 (physics f3–f5 → 1.23.0): closed questions, calculation problems and whole-task results (matching 36–37).
    (16, """
CREATE TABLE ph_test_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ph_test_attempts_ex  ON ph_test_attempts(exercise_id, answered_at);
CREATE INDEX ix_ph_test_attempts_day ON ph_test_attempts(study_day);
CREATE TABLE ph_calc_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ph_calc_attempts_ex  ON ph_calc_attempts(exercise_id, answered_at);
CREATE INDEX ix_ph_calc_attempts_day ON ph_calc_attempts(study_day);
CREATE TABLE ph_tasks (
  id           INTEGER PRIMARY KEY,
  task         TEXT NOT NULL,
  set_id       TEXT NOT NULL,
  submitted_at TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  score        INTEGER NOT NULL,
  total        INTEGER NOT NULL,
  answers_json TEXT NOT NULL DEFAULT '{}',
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ph_tasks_set ON ph_tasks(task, set_id, submitted_at);
CREATE INDEX ix_ph_tasks_day ON ph_tasks(study_day);
"""),
    # v17 (physics f6–f8 → 1.24.0): questions with a figure, and the physics exam simulation (problems 38–41 go to ph_tasks).
    (17, """
CREATE TABLE ph_graph_attempts (
  id           INTEGER PRIMARY KEY,
  session_id   INTEGER,
  answered_at  TEXT NOT NULL,
  study_day    TEXT NOT NULL,
  exercise_id  TEXT NOT NULL,
  topic        TEXT NOT NULL,
  user_answer  TEXT,
  is_correct   INTEGER NOT NULL CHECK (is_correct IN (0, 1)),
  time_ms      INTEGER NOT NULL DEFAULT 0,
  xp_awarded   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX ix_ph_graph_attempts_ex  ON ph_graph_attempts(exercise_id, answered_at);
CREATE INDEX ix_ph_graph_attempts_day ON ph_graph_attempts(study_day);
CREATE TABLE ph_exams (
  id           INTEGER PRIMARY KEY,
  started_at   TEXT NOT NULL,
  deadline_at  TEXT NOT NULL,
  finished_at  TEXT,
  study_day    TEXT NOT NULL,
  items_json   TEXT NOT NULL,
  state_json   TEXT NOT NULL DEFAULT '{}',
  result_json  TEXT,
  total        INTEGER
);
CREATE INDEX ix_ph_exams_day ON ph_exams(study_day);
"""),
]

LATEST_VERSION = MIGRATIONS[-1][0]

# The first app version that writes each schema version (shown when an older app meets a newer database).
APP_VERSION_FOR_SCHEMA = {1: "1.0.0", 2: "1.3.0", 3: "1.5.0", 4: "1.6.0", 5: "1.7.0", 6: "1.8.0", 7: "1.10.0",
                          8: "1.11.0", 9: "1.14.0", 10: "1.16.0", 11: "1.17.0", 12: "1.18.0",
                          13: "1.20.0", 14: "1.21.0", 15: "1.22.0", 16: "1.23.0", 17: "1.24.0"}

# Tables included in export/import, in an order that satisfies foreign keys.
USER_TABLES = (
    "profile", "study_sessions", "attempts", "skill_state", "review_items", "mistakes",
    "achievements", "daily_missions", "exam_results", "lesson_progress", "activity", "ka_attempts", "ka_edits", "ka_reading", "ka_essays", "ka_exams",
    "en_attempts", "en_tasks", "en_essays", "en_exams", "hi_attempts", "hi_test_attempts", "hi_tasks", "hi_exams",
    "geo_term_attempts", "geo_test_attempts", "geo_calc_attempts", "geo_chart_attempts", "geo_tasks", "geo_exams",
    "ph_drill_attempts", "ph_test_attempts", "ph_calc_attempts", "ph_tasks", "ph_graph_attempts", "ph_exams",
)
