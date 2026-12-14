"""Updates to a friend's existing setup, applied once each, in order, at session start."""

from __future__ import annotations

from typing import Callable

from . import state


def baseline() -> None:
    """Version 1 is the setup as first shipped; it changes nothing."""


MIGRATIONS: list[tuple[int, Callable[[], None]]] = [(1, baseline)]
CURRENT = MIGRATIONS[-1][0]


def apply_pending(migrations: list[tuple[int, Callable[[], None]]] | None = None) -> list[int]:
    """Apply each migration newer than the saved setup version, recording progress
    after each so a failure part-way resumes at the one that failed."""
    todo = MIGRATIONS if migrations is None else migrations
    applied: list[int] = []
    for version, run in sorted(todo, key=lambda m: m[0]):
        current = state.read()
        if version <= current["setup_version"]:
            continue
        run()
        current["setup_version"] = version
        state.write(current)
        applied.append(version)
    return applied
