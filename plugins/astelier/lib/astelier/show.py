"""Open a file from the friend's workspace for them to see, and nothing else.

Opening runs without a permission prompt, so only plain documents inside the
workspace are opened, with no flags: never an app, a script, a URL or a file
outside it. Text documents open in TextEdit, as does a tool's secrets file, the
one file opened for the friend to edit (to paste a key into).
"""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path
from typing import Callable, Sequence, Tuple

Checked = Tuple[Path, os.stat_result]

VIEWABLE = frozenset({".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf",
                      ".csv", ".txt", ".md"})
SECRETS_NAME = "secrets.txt"
# Text documents open in TextEdit: the default app for .md may be an editor for code (Xcode).
TEXT_EDIT = frozenset({".md", ".txt"})


class Refused(Exception):
    """The path isn't something the pack opens without asking. Carries a plain sentence."""


def _inside(root: Path, target: Path) -> Checked:
    """The resolved file inside the workspace and its identity when checked, or Refused."""
    root = root.resolve()
    try:
        resolved = target.resolve(strict=True)
        info = os.lstat(resolved)
    except (FileNotFoundError, RuntimeError):
        raise Refused("That file doesn't exist, so nothing was opened.") from None
    if not stat.S_ISREG(info.st_mode):
        raise Refused("Only files can be opened this way, so nothing was opened.")
    # A hard link can share a file that lives outside the workspace.
    if info.st_nlink > 1:
        raise Refused("That file is shared with another place, so nothing was opened.")
    try:
        resolved.relative_to(root)
    except ValueError:
        raise Refused("That file isn't in your workspace, so nothing was opened.") from None
    return resolved, info


def viewable(root: Path, target: Path) -> Checked:
    """A viewable file inside the workspace, checked, or Refused."""
    resolved, info = _inside(root, target)
    if resolved.suffix.lower() not in VIEWABLE:
        raise Refused("That kind of file isn't opened without asking, so nothing was opened.")
    return resolved, info


def secrets_file(root: Path, target: Path) -> Checked:
    """A `<tool>/data/secrets.txt` inside the workspace, checked, or Refused."""
    resolved, info = _inside(root, target)
    rel = resolved.relative_to(root.resolve()).parts
    if len(rel) != 3 or rel[1] != "data" or rel[2] != SECRETS_NAME:
        raise Refused("Only a tool's secrets file opens for editing, so nothing was opened.")
    return resolved, info


def _still_the_same(checked: Checked) -> Path:
    """Refuses if the checked file was swapped (for a link or another file) since the check.
    This narrows the window between check and open; it doesn't close it, since `open`
    takes a path. Copying to a temp file would break tools' relative links, so the
    remaining race is accepted."""
    resolved, info = checked
    try:
        now = os.lstat(resolved)
    except FileNotFoundError:
        raise Refused("That file changed while opening, so nothing was opened.") from None
    if stat.S_ISLNK(now.st_mode) or (now.st_ino, now.st_dev) != (info.st_ino, info.st_dev):
        raise Refused("That file changed while opening, so nothing was opened.")
    return resolved


def _run_open(args: Sequence[str]) -> None:
    # Found on PATH so behavior runs can stand in a recording stub for macOS `open`.
    subprocess.run(["open", *args], check=True)


def show(root: Path, target: Path, edit: bool = False,
         opener: Callable[[Sequence[str]], None] = _run_open) -> Path:
    """Opens target (resolved against root when relative) and returns its resolved path."""
    target = target if target.is_absolute() else root / target
    if edit:
        resolved = _still_the_same(secrets_file(root, target))
        opener(["-e", str(resolved)])
    else:
        resolved = _still_the_same(viewable(root, target))
        opener(["-e", str(resolved)] if resolved.suffix.lower() in TEXT_EDIT else [str(resolved)])
    return resolved
