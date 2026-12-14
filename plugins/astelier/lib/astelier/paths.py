"""Locations the pack reads and writes. Tests point ASTELIER_HOME at a temp home."""

from __future__ import annotations

import os
from pathlib import Path

from . import NAME


def home() -> Path:
    override = os.environ.get("ASTELIER_HOME")
    return Path(override) if override else Path(os.environ["HOME"])


def astelier_dir() -> Path:
    return home() / ".claude" / NAME


def user_settings() -> Path:
    return home() / ".claude" / "settings.json"


def workspace_problem(path: Path) -> str | None:
    """Why `path` can't be the friend's workspace, as a plain sentence, or None if it can.

    The pack's helpers save, show and trash inside the workspace without a prompt, so it
    must be an existing folder of its own: never the whole disk, the home folder or a
    folder holding it, or anything under ~/Library.
    """
    try:
        resolved = Path(path).expanduser().resolve()
    except (OSError, RuntimeError):
        return "That workspace folder couldn't be found, so nothing was done."
    if not resolved.exists():
        return "That workspace folder doesn't exist, so nothing was done."
    if not resolved.is_dir():
        return "That workspace isn't a folder, so nothing was done."
    home_dir = home().resolve()
    if resolved == Path(resolved.anchor) or home_dir == resolved or resolved in home_dir.parents:
        return "That folder is too broad to be a workspace, so nothing was done."
    library = home_dir / "Library"
    if resolved == library or library in resolved.parents:
        return "That folder holds your Mac's app files, so it can't be a workspace; nothing was done."
    return None
