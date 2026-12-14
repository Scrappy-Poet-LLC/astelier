"""Setup progress: ~/.claude/<astelier>/state.json."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from . import paths

STEPS = ("settings", "profile", "workspace")
# The main conversation's model: Opus at install, Sonnet if the friend chooses it at a
# staff meeting. Kept here so a later settings merge keeps their choice.
MAIN_MODELS = ("opus", "sonnet")


def state_path() -> Path:
    return paths.astelier_dir() / "state.json"


def read() -> dict:
    """The saved state, with defaults filled in; an unreadable file counts as empty."""
    state = {"setup_version": 0, "steps_done": [], "workspace": "", "model": MAIN_MODELS[0]}
    try:
        data = json.loads(state_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return state
    if not isinstance(data, dict):
        return state
    if isinstance(data.get("setup_version"), int):
        state["setup_version"] = data["setup_version"]
    if isinstance(data.get("steps_done"), list):
        state["steps_done"] = [s for s in STEPS if s in data["steps_done"]]
    if isinstance(data.get("workspace"), str):
        state["workspace"] = data["workspace"]
    if data.get("model") in MAIN_MODELS:
        state["model"] = data["model"]
    return state


def write(state: dict) -> None:
    path = state_path().resolve()  # write through a symlink so the link survives
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".astelier-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def record_step(step: str, current_version: int, workspace: str | None = None) -> None:
    """Note a finished setup step. The first one stamps `current_version`:
    a fresh setup already has everything the migrations would add."""
    if step not in STEPS:
        raise ValueError(step)
    state = read()
    if step not in state["steps_done"]:
        state["steps_done"] = [s for s in STEPS if s in state["steps_done"] or s == step]
    if workspace is not None:
        state["workspace"] = workspace
    if not state["setup_version"]:
        state["setup_version"] = current_version
    write(state)


def recorded_workspace() -> tuple[Path | None, str | None]:
    """The workspace setup recorded, or None with a plain sentence saying why it can't be
    used. Helpers act here without a prompt, so they never take it from the profile, which
    holds the friend's free text."""
    recorded = read()["workspace"]
    if not recorded:
        return None, "Your workspace isn't set up yet."
    problem = paths.workspace_problem(Path(recorded))
    if problem:
        return None, problem
    return Path(recorded), None
