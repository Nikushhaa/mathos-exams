"""Multi-subject support (Phase 13): the subject registry and per-subject content.

Mathematics keeps its original content layout (``content/curriculum.json`` …);
every other subject lives in ``content/<subject>/``.
"""

from mathos.subjects.registry import SUBJECT_STATUSES, Subject, SubjectRegistry, load_subjects
from mathos.subjects.english import EnglishLibrary, load_english
from mathos.subjects.geography import GeographyLibrary, load_geography
from mathos.subjects.georgian import GeorgianLibrary, load_georgian
from mathos.subjects.history import HistoryLibrary, load_history
from mathos.subjects.physics import PhysicsLibrary, load_physics

__all__ = ["SUBJECT_STATUSES", "Subject", "SubjectRegistry", "load_subjects", "GeorgianLibrary", "load_georgian", "EnglishLibrary", "load_english",
           "HistoryLibrary", "load_history", "GeographyLibrary", "load_geography", "PhysicsLibrary", "load_physics"]
