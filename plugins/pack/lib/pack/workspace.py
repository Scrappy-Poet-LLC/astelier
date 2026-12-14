"""The friend's workspace: a folder with a hidden change history, checkpoints and a safe trash."""

from __future__ import annotations

import fnmatch
import html
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from . import paths

TEMPLATES = Path(__file__).resolve().parent / "templates"
FIRST_CHECKPOINT = "Set up your workspace"
USER_EMAIL = "workspace@localhost"
SYSTEM_TRASH = "/usr/bin/trash"


# Checkpoints run without a permission prompt, so nothing inside the workspace's
# own git setup (hooks, fsmonitor, attributes, signing, system config) may run code
# when git is called.
_SAFE_GIT = ("-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
             "-c", "commit.gpgsign=false", "-c", "core.attributesFile=/dev/null")

# The only settings a workspace needs: what `git init` writes on macOS plus the
# name and email `init` sets. Any other setting, in any scope git reads, could
# make `add` or `commit` run a program, so a checkpoint refuses. Compared lowercase.
_ALLOWED_KEYS = frozenset({
    "core.repositoryformatversion", "core.filemode", "core.bare", "core.logallrefupdates",
    "core.ignorecase", "core.precomposeunicode", "user.name", "user.email",
})


class UnsafeGitConfig(Exception):
    """The workspace's git config holds a setting outside the known-safe set."""


def _run_git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    # The workspace needs no global or system config; init sets name and email locally.
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(["git", *_SAFE_GIT, "-C", str(root), *args], check=check,
                          capture_output=True, text=True, env=env)


def _check_config(root: Path) -> None:
    listing = _run_git(root, "config", "--list", "--show-scope", "--name-only").stdout
    for line in listing.splitlines():
        scope, _, key = line.partition("\t")
        if scope != "command" and key.lower() not in _ALLOWED_KEYS:
            raise UnsafeGitConfig


def _git(root: Path, *args: str) -> str:
    return _run_git(root, *args).stdout


def _render(name: str, friend_name: str) -> str:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    return (text.replace("{{title}}", html.escape(f"{friend_name}'s tools"))
                .replace("{{updated}}", datetime.now().strftime("%Y-%m-%d %H:%M")))


def _write_if_missing(dest: Path, template: str, friend_name: str) -> bool:
    if dest.exists():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(_render(template, friend_name), encoding="utf-8")
    return True


def _has_commits(root: Path) -> bool:
    return _run_git(root, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode == 0


def init(root: Path, friend_name: str) -> None:
    """Create the workspace layout and its first checkpoint; safe to run again.

    Existing files are never touched, and a checkpoint is made only when
    something was added or no checkpoint exists yet (an interrupted run).
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    if not (root / ".git").exists():
        _git(root, "init", "-q")
        _git(root, "config", "user.name", friend_name or "Me")
        _git(root, "config", "user.email", USER_EMAIL)
    layout = [
        (".gitignore", "gitignore"),
        ("CLAUDE.md", "workspace-CLAUDE.md"),
        ("Home.html", "Home.html"),
        ("design-system/tokens.css", "design-system/tokens.css"),
        ("design-system/guidelines.md", "design-system/guidelines.md"),
        (".team/notes.md", "team/notes.md"),
        (".team/usage-log.md", "team/usage-log.md"),
    ]
    added = [_write_if_missing(root / dest, tmpl, friend_name) for dest, tmpl in layout]
    research = root / ".team" / "research"
    if not research.exists():
        research.mkdir(parents=True)
        (research / ".gitkeep").touch()
        added.append(True)
    if any(added) or not _has_commits(root):
        checkpoint(root, FIRST_CHECKPOINT)


def checkpoint(root: Path, message: str) -> bool:
    """Save everything that changed under `message`. False when nothing changed.

    Raises UnsafeGitConfig, saving nothing, when the workspace's git config
    holds any setting outside the known-safe set.
    """
    root = Path(root)
    _check_config(root)
    _git(root, "add", "-A")
    if not _git(root, "status", "--porcelain").strip():
        return False
    _git(root, "commit", "-q", "--no-verify", "-m", message)
    return True


def trash(paths_to_trash: list[Path], system_trash: str | None = SYSTEM_TRASH) -> None:
    """Move paths to the Trash; nothing is ever deleted.

    Uses the system `trash` command when `system_trash` exists, otherwise moves
    into ~/.Trash, adding a numeric suffix when the name is already taken.
    """
    targets = [Path(p).absolute() for p in paths_to_trash]
    for t in targets:
        if not (t.exists() or t.is_symlink()):
            raise FileNotFoundError(str(t))
    if system_trash and Path(system_trash).exists():
        subprocess.run([system_trash, *map(str, targets)], check=True)
        return
    bin_dir = paths.home() / ".Trash"
    bin_dir.mkdir(parents=True, exist_ok=True)
    for t in targets:
        dest, n = bin_dir / t.name, 1
        while dest.exists() or dest.is_symlink():
            n += 1
            dest = bin_dir / f"{t.stem} {n}{t.suffix}"
        shutil.move(str(t), str(dest))
