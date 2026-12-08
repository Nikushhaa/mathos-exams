"""Composition root: builds every service once and wires dependencies.

Nothing else in the code base constructs services — this keeps dependencies
explicit and lets tests build an ``Application`` against a temporary folder
and a fake clock.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from mathos import __phase__, __version__
from mathos.content import ContentLibrary, ContentLoader, SearchIndex, ValidationReport, validate_library
from mathos.core.clock import Clock
from mathos.core.config import Settings, SettingsStore
from mathos.core.paths import AppPaths
from mathos.data.db import Database
from mathos.data.recovery import check_and_recover
from mathos.data.repositories import (AchievementRepo, ActivityRepo, AttemptRepo, MistakeRepo, ProfileRepo,
                                      ReviewRepo, SessionRepo)
from mathos.services.achievements import AchievementService, ProgressSnapshot, load_achievements
from mathos.services.backup import BackupService
from mathos.services.dashboard import DashboardService
from mathos.services.exercises import ExerciseService
from mathos.services.ai_review import AiKeyStore, AiReviewer
from mathos.services.en_grammar import EnGrammarService
from mathos.services.geo_exam import GeoExamService
from mathos.services.geo_open import GeoOpenService
from mathos.services.geo_practice import GeoMapService, GeoPracticeService
from mathos.services.hi_exam import HiExamService
from mathos.services.ph_exam import PhExamService
from mathos.services.ph_practice import PhMatchingService, PhPracticeService
from mathos.services.ph_problems import PhProblemService
from mathos.services.hi_maps import HiMapService
from mathos.services.hi_open import HiOpenService
from mathos.services.hi_practice import HiPracticeService
from mathos.services.en_essay import EnEssayService
from mathos.services.en_exam import EnExamService
from mathos.services.en_reading import EnReadingService
from mathos.services.en_tasks import EnTaskService
from mathos.services.en_use import EnUseService
from mathos.services.ka_editing import KaEditingService
from mathos.services.ka_essay import KaEssayService
from mathos.services.ka_exam import KaExamService
from mathos.services.ka_practice import KaPracticeService
from mathos.services.ka_reading import KaReadingService
from mathos.services.progress import ProgressService
from mathos.services.mistakes import MistakeService
from mathos.services.review import ReviewService
from mathos.services.daily import DailyMissionService
from mathos.services.exam import ExamService
from mathos.services.profile import ProfileService
from mathos.services.recommend import RecommendationService
from mathos.services.stats import StatsService
from mathos.subjects import (EnglishLibrary, GeographyLibrary, GeorgianLibrary, HistoryLibrary, PhysicsLibrary, SubjectRegistry, load_english,
                             load_geography, load_georgian, load_history, load_physics, load_subjects)

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ContentBundle:
    """Everything read from ``content/`` — read-only after loading, so one bundle can serve many users."""
    content: ContentLibrary
    validation: ValidationReport
    search: SearchIndex
    subjects: SubjectRegistry
    georgian: GeorgianLibrary
    english: EnglishLibrary
    history: HistoryLibrary
    geography: GeographyLibrary
    physics: PhysicsLibrary

    @classmethod
    def load(cls, paths: AppPaths, *, deep_validation: bool = False) -> "ContentBundle":
        loader = ContentLoader(paths.content_dir)
        content = loader.load()
        report = validate_library(content, loader.problems, deep=deep_validation)
        if not report.ok:
            log.error("Content validation failed:\n%s", report.summary())
        subjects = load_subjects(paths.content_dir / "subjects.json")
        georgian = load_georgian(paths.content_dir)
        english = load_english(paths.content_dir)
        history = load_history(paths.content_dir)
        geography = load_geography(paths.content_dir)
        physics = load_physics(paths.content_dir)
        subject_problems = (subjects.problems + georgian.problems + english.problems + history.problems + geography.problems
                            + physics.problems)
        report.errors.extend(subject_problems)
        if subject_problems:
            log.error("Subject content problems:\n%s", "\n".join(subject_problems))
        for warning in report.warnings:
            log.warning("content: %s", warning)
        return cls(content, report, SearchIndex(content), subjects, georgian, english, history, geography, physics)


@dataclass
class Repositories:
    profiles: ProfileRepo
    sessions: SessionRepo
    attempts: AttemptRepo
    activity: ActivityRepo
    achievements: AchievementRepo
    reviews: ReviewRepo
    mistakes: MistakeRepo

    @classmethod
    def on(cls, db: Database) -> "Repositories":
        return cls(ProfileRepo(db), SessionRepo(db), AttemptRepo(db), ActivityRepo(db),
                   AchievementRepo(db), ReviewRepo(db), MistakeRepo(db))


@dataclass
class Application:
    paths: AppPaths
    clock: Clock
    settings_store: SettingsStore
    settings: Settings
    content: ContentLibrary
    validation: ValidationReport
    search: SearchIndex
    db: Database
    repos: Repositories
    profile: ProfileService
    stats: StatsService
    recommender: RecommendationService
    achievements: AchievementService
    backups: BackupService
    dashboard: DashboardService
    exercises: ExerciseService
    progress: ProgressService
    mistakes: MistakeService
    reviews: ReviewService
    daily: DailyMissionService
    exam: ExamService
    subjects: SubjectRegistry
    georgian: GeorgianLibrary
    english: EnglishLibrary
    history: HistoryLibrary
    geography: GeographyLibrary
    physics: PhysicsLibrary
    ka_practice: KaPracticeService
    en_grammar: EnGrammarService
    en_vocab: EnGrammarService
    hi_chrono: HiPracticeService
    hi_tests: HiPracticeService
    hi_maps: HiMapService
    geo_terms: GeoPracticeService
    geo_tests: GeoPracticeService
    geo_calc: GeoPracticeService
    geo_charts: GeoPracticeService
    geo_maps: GeoMapService
    ph_drill: PhPracticeService
    ph_tests: PhPracticeService
    ph_calc: PhPracticeService
    ph_matching: PhMatchingService
    ph_graphs: PhPracticeService
    en_tasks: EnTaskService
    en_reading: EnReadingService
    en_use: EnUseService
    ka_editing: KaEditingService
    ka_reading: KaReadingService
    ka_essay: KaEssayService
    ka_exam: KaExamService | None = None
    en_essay: EnEssayService | None = None
    en_exam: EnExamService | None = None
    hi_events: HiOpenService | None = None
    hi_sources: HiOpenService | None = None
    hi_exam: HiExamService | None = None
    geo_open: GeoOpenService | None = None
    geo_exam: GeoExamService | None = None
    ph_problems: PhProblemService | None = None
    ph_exam: PhExamService | None = None
    version: str = __version__
    phase: int = __phase__
    startup_notes: list[str] = field(default_factory=list)
    notices_ka: list[str] = field(default_factory=list)      # shown to the student once at start-up

    @classmethod
    def build(cls, paths: AppPaths | None = None, clock: Clock | None = None, *,
              deep_validation: bool = False, bundle: "ContentBundle | None" = None,
              ai_store: AiKeyStore | None = None) -> "Application":
        """``bundle``: content loaded once and shared (the web server builds one ``Application`` per user over the
        same read-only content); ``ai_store``: where the AI key lives (desktop: the user's own ``ai.json``)."""
        paths = paths or AppPaths.detect()
        clock = clock or Clock()
        paths.ensure_user_dirs()
        store = SettingsStore(paths.settings_file)
        settings = store.load()

        b = bundle or ContentBundle.load(paths, deep_validation=deep_validation)
        content, report, search = b.content, b.validation, b.search
        subjects, georgian, english, history, geography, physics = b.subjects, b.georgian, b.english, b.history, b.geography, b.physics

        recovery_note = check_and_recover(paths.database_file, paths.backups_dir, clock.now())
        db = Database(paths.database_file)
        repos = Repositories.on(db)
        profile = ProfileService(repos.profiles, repos.sessions, repos.attempts, repos.activity, clock)
        stats = StatsService(content, repos.attempts, clock)
        recommender = RecommendationService(content)

        def snapshot() -> ProgressSnapshot:
            totals = repos.attempts.totals()
            streak = profile.effective_streak() if profile.exists() else 0
            learned = int(db.scalar("SELECT COUNT(*) FROM review_items WHERE item_type='formula' AND reps >= 3"))
            return ProgressSnapshot(
                totals["correct"], totals["attempted"], streak, stats.category_mastery(), learned,
                missions_completed=int(db.scalar("SELECT COUNT(*) FROM daily_missions WHERE completed_at IS NOT NULL")),
                mistakes_fixed=int(db.scalar("SELECT COUNT(*) FROM mistakes WHERE resolved = 1")),
                hard_solved=int(db.scalar("SELECT COUNT(*) FROM attempts WHERE difficulty = 6 AND is_correct = 1 "
                                          "AND solution_viewed = 0")),
                reviews_done=int(db.scalar("SELECT COUNT(*) FROM activity WHERE kind = 'review'")),
                exams_completed=int(db.scalar("SELECT COUNT(*) FROM exam_results")),
                exam_best_percent=float(db.scalar("SELECT COALESCE(MAX(score * 1.0 / max_score), 0) FROM exam_results "
                                                  "WHERE max_score > 0 AND blueprint_id IN ('full', 'short')")))

        achievements = AchievementService(load_achievements(paths.content_dir / "achievements.json"),
                                          repos.achievements, clock, snapshot)
        backups = BackupService(db, store, paths.backups_dir, clock)
        dashboard = DashboardService(content, profile, stats, recommender, achievements, repos.activity,
                                     repos.reviews, repos.mistakes, clock)

        exercises = ExerciseService(content, db, repos.sessions, repos.attempts, repos.mistakes, profile, stats,
                                    achievements, clock)

        app = cls(paths=paths, clock=clock, settings_store=store, settings=settings, content=content,
                  validation=report, search=search, db=db, repos=repos, profile=profile,
                  stats=stats, recommender=recommender, achievements=achievements, backups=backups,
                  dashboard=dashboard, exercises=exercises,
                  progress=ProgressService(content, db, profile, stats, clock),
                  mistakes=MistakeService(content, repos.mistakes),
                  reviews=(reviews := ReviewService(content, db, clock)),
                  daily=DailyMissionService(content, db, profile, stats, recommender, repos.mistakes, exercises,
                                            reviews, clock),
                  exam=ExamService(content, db, repos.sessions, repos.attempts, repos.mistakes, profile, achievements,
                                   clock, paths.content_dir / "exam_blueprints.json"),
                  subjects=subjects, georgian=georgian, english=english, history=history, geography=geography, physics=physics,
                  ka_practice=KaPracticeService(georgian, db, repos.sessions, profile, clock),
                  en_grammar=EnGrammarService(english, db, repos.sessions, profile, clock),
                  en_vocab=EnGrammarService(english, db, repos.sessions, profile, clock, kind="vocab"),
                  hi_chrono=HiPracticeService(history, db, repos.sessions, profile, clock, kind="chrono"),
                  hi_tests=HiPracticeService(history, db, repos.sessions, profile, clock, kind="tests"),
                  hi_maps=HiMapService(history, db, profile, clock),
                  geo_terms=GeoPracticeService(geography, db, repos.sessions, profile, clock, kind="geo_terms"),
                  geo_tests=GeoPracticeService(geography, db, repos.sessions, profile, clock, kind="geo_tests"),
                  geo_calc=GeoPracticeService(geography, db, repos.sessions, profile, clock, kind="geo_calc"),
                  geo_charts=GeoPracticeService(geography, db, repos.sessions, profile, clock, kind="geo_charts"),
                  geo_maps=GeoMapService(geography, db, profile, clock),  # type: ignore[arg-type]
                  ph_drill=PhPracticeService(physics, db, repos.sessions, profile, clock),
                  ph_tests=PhPracticeService(physics, db, repos.sessions, profile, clock, kind="ph_tests"),
                  ph_calc=PhPracticeService(physics, db, repos.sessions, profile, clock, kind="ph_calc"),
                  ph_matching=PhMatchingService(physics, db, profile, clock),
                  ph_graphs=PhPracticeService(physics, db, repos.sessions, profile, clock, kind="ph_graphs"),
                  en_tasks=EnTaskService(english, db, profile, clock),
                  en_reading=EnReadingService(english, db, profile, clock),
                  en_use=EnUseService(english, db, profile, clock),
                  ka_editing=KaEditingService(georgian, db, profile, clock),
                  ka_reading=KaReadingService(georgian, db, profile, clock),
                  ka_essay=KaEssayService(georgian, db, profile, clock,
                                          AiReviewer(ai_store or AiKeyStore(paths.user_data / "ai.json"))))
        app.ka_exam = KaExamService(georgian, db, profile, clock, app.ka_editing, app.ka_reading, app.ka_essay)
        app.en_essay = EnEssayService(english, db, profile, clock, app.ka_essay.reviewer)      # one key for both subjects
        app.en_exam = EnExamService(english, db, profile, clock, app.en_tasks, app.en_reading, app.en_use, app.en_essay)
        app.hi_events = HiOpenService(history, db, profile, clock, app.ka_essay.reviewer, kind="event")
        app.hi_sources = HiOpenService(history, db, profile, clock, app.ka_essay.reviewer, kind="source")
        app.hi_exam = HiExamService(history, db, profile, clock, app.hi_maps, app.hi_events, app.hi_sources)
        app.geo_open = GeoOpenService(geography, db, profile, clock, app.ka_essay.reviewer)
        app.geo_exam = GeoExamService(geography, db, profile, clock, app.geo_open)
        app.ph_problems = PhProblemService(physics, db, profile, clock, app.ka_essay.reviewer)
        app.ph_exam = PhExamService(physics, db, profile, clock, app.ph_matching, app.ph_problems)
        dashboard.mission_provider = app.daily.overview
        if recovery_note:
            app.notices_ka.append(recovery_note)
        try:
            snap = backups.auto_snapshot_if_due()
            if snap:
                app.startup_notes.append(f"auto snapshot {snap.name}")
        except Exception:  # a failed backup must never stop the app from opening
            log.exception("Automatic snapshot failed")
        log.info("MathOS %s started; data dir: %s; db schema v%d", __version__, paths.user_data, db.version)
        return app

    def close(self) -> None:
        self.db.close()
