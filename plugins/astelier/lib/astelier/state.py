"""Setup progress: ~/.claude/<astelier>/state.json."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from . import paths, workspace

STEPS = ("settings", "profile", "workspace")
# The main conversation's model: Opus at install, Sonnet if the friend chooses it at a
# staff meeting. Kept here so a later settings merge keeps their choice.
MAIN_MODELS = ("opus", "sonnet")


def state_path() -> Path:
    return paths.astelier_dir() / "state.json"


def read() -> dict:
    """The saved state, with defaults filled in; an unreadable file counts as empty."""
    state = {"setup_version": 0, "steps_done": [], "workspace": "", "workspace_id": "",
             "vault": "", "vault_id": "", "model": MAIN_MODELS[0]}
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
    for key in ("workspace_id", "vault", "vault_id"):
        if isinstance(data.get(key), str):
            state[key] = data[key]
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


def record_step(step: str, current_version: int, workspace: str | None = None,
                workspace_id: str | None = None, vault: str | None = None,
                vault_id: str | None = None) -> None:
    """Note a finished setup step. The first one stamps `current_version`:
    a fresh setup already has everything the migrations would add."""
    if step not in STEPS:
        raise ValueError(step)
    state = read()
    if step not in state["steps_done"]:
        state["steps_done"] = [s for s in STEPS if s in state["steps_done"] or s == step]
    if workspace is not None:
        state["workspace"] = workspace
    if workspace_id is not None:
        state["workspace_id"] = workspace_id
    if vault is not None:
        state["vault"] = vault
    if vault_id is not None:
        state["vault_id"] = vault_id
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


def follow_rename(folder: Path) -> bool:
    """Re-point the recorded workspace at `folder` when the workspace was renamed or
    moved there: the recorded folder is gone, and `folder` (the session's own folder)
    holds the recorded workspace id. The only change of workspace made without the
    person who set up the Mac. True when the record was updated."""
    current = read()
    if not current["workspace"] or not current["workspace_id"]:
        return False
    if Path(current["workspace"]).exists() or Path(folder).is_symlink():
        return False
    try:
        resolved = Path(folder).resolve()
    except (OSError, RuntimeError):
        return False
    if paths.workspace_problem(resolved) or workspace.read_id(resolved) != current["workspace_id"]:
        return False
    current["workspace"] = str(resolved)
    write(current)
    _follow_in_profile(resolved)
    return True


def follow_vault(root: Path) -> bool:
    """Re-point the recorded vault folder name when the vault was renamed in Obsidian:
    the recorded folder no longer holds the recorded vault id, and exactly one other
    subfolder does. When several do (a copy), the record is kept. True when the record
    was updated."""
    current = read()
    if not current["vault_id"]:
        return False
    found = workspace.find_vault(Path(root), current["vault_id"], current["vault"] or None)
    if found is None or found.name == current["vault"]:
        return False
    current["vault"] = found.name
    write(current)
    return True


def _follow_in_profile(folder: Path) -> None:
    """Point the profile's workspace at the renamed folder too; the record above is what
    helpers trust, so a profile that can't be updated is left as it was."""
    from datetime import datetime
    from . import profile  # profile is only needed here
    try:
        p = profile.read()
        if p is not None and p.workspace != str(folder):
            p.workspace = str(folder)
            profile.write(p, datetime.now().strftime("%Y%m%d-%H%M%S"))
    except (OSError, ValueError, profile.UnreadableFile):
        pass
