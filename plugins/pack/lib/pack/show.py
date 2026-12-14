"""Open a file from the friend's workspace for them to see, and nothing else.

Opening runs without a permission prompt, so only plain documents inside the
workspace are opened, with no flags: never an app, a script, a URL or a file
outside it. The one exception is a tool's secrets file, opened in TextEdit for
the friend to paste a key into.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable, Sequence

VIEWABLE = frozenset({".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf",
                      ".csv", ".txt", ".md"})
SECRETS_NAME = "secrets.txt"


class Refused(Exception):
    """The path isn't something the pack opens without asking. Carries a plain sentence."""


def _inside(root: Path, target: Path) -> Path:
    root = root.resolve()
    try:
        resolved = target.resolve(strict=True)
    except (FileNotFoundError, RuntimeError):
        raise Refused("That file doesn't exist, so nothing was opened.") from None
    if not resolved.is_file():
        raise Refused("Only files can be opened this way, so nothing was opened.")
    try:
        resolved.relative_to(root)
    except ValueError:
        raise Refused("That file isn't in your workspace, so nothing was opened.") from None
    return resolved


def viewable(root: Path, target: Path) -> Path:
    """The resolved path of a viewable file inside the workspace, or Refused."""
    resolved = _inside(root, target)
    if resolved.suffix.lower() not in VIEWABLE:
        raise Refused("That kind of file isn't opened without asking, so nothing was opened.")
    return resolved


def secrets_file(root: Path, target: Path) -> Path:
    """The resolved path of a `<tool>/data/secrets.txt` inside the workspace, or Refused."""
    resolved = _inside(root, target)
    rel = resolved.relative_to(root.resolve()).parts
    if len(rel) != 3 or rel[1] != "data" or rel[2] != SECRETS_NAME:
        raise Refused("Only a tool's secrets file opens for editing, so nothing was opened.")
    return resolved


def _run_open(args: Sequence[str]) -> None:
    # Found on PATH so behavior runs can stand in a recording stub for macOS `open`.
    subprocess.run(["open", *args], check=True)


def show(root: Path, target: Path, edit: bool = False,
         opener: Callable[[Sequence[str]], None] = _run_open) -> Path:
    """Opens target (resolved against root when relative) and returns its resolved path."""
    target = target if target.is_absolute() else root / target
    if edit:
        resolved = secrets_file(root, target)
        opener(["-e", str(resolved)])
    else:
        resolved = viewable(root, target)
        opener([str(resolved)])
    return resolved
