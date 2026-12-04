"""Generator registry: one place that knows every generator."""

from __future__ import annotations

from mathos.generators.base import Generator

_REGISTRY: dict[str, Generator] = {}


def register(cls: type[Generator]) -> type[Generator]:
    instance = cls()
    if instance.id in _REGISTRY:
        raise ValueError(f"duplicate generator id {instance.id}")
    _REGISTRY[instance.id] = instance
    return cls


def all_generators() -> dict[str, Generator]:
    _load()
    return dict(_REGISTRY)


def get(generator_id: str) -> Generator:
    _load()
    return _REGISTRY[generator_id]


def by_topic() -> dict[str, list[Generator]]:
    _load()
    out: dict[str, list[Generator]] = {}
    for g in _REGISTRY.values():
        out.setdefault(g.topic_id, []).append(g)
    return out


_loaded = False


def _load() -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    # Importing the modules registers their generators via @register.
    from mathos.generators import (algebra, coordinates, functions, geometry, numbers,  # noqa: F401
                                   probability, sequences, solids, trigonometry, word_problems)
