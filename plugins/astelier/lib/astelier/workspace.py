"""The friend's workspace: a folder with a hidden change history, checkpoints and a safe trash."""

from __future__ import annotations

import html
import json
import os
import secrets
import shutil
import stat
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from . import paths

TEMPLATES = Path(__file__).resolve().parent / "templates"
FIRST_CHECKPOINT = "Set up your workspace"
USER_EMAIL = "workspace@localhost"
SYSTEM_TRASH = "/usr/bin/trash"

# When setup adopts a folder that already holds files, these stay out of the history:
# copies of them would bloat it for good, and they're rarely what a tool is made of.
LARGE_BYTES = 50 * 1024 * 1024
BULK_SUFFIXES = frozenset({
    # video and audio
    ".mov", ".mp4", ".m4v", ".avi", ".mkv", ".webm", ".wav", ".aif", ".aiff",
    # archives and disk images
    ".zip", ".dmg", ".iso", ".pkg", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar",
    # design and 3D source files
    ".psd", ".psb", ".ai", ".indd", ".sketch", ".fig", ".blend", ".c4d", ".fbx", ".3dm",
    ".step", ".stp", ".stl", ".obj", ".sldprt", ".sldasm", ".f3d", ".skp",
    # camera raw photos
    ".raw", ".cr2", ".cr3", ".nef", ".arw", ".dng",
})
LEFT_OUT_HEADING = "# Left out of saved versions at setup: large files and media."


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


class LinkedPath(Exception):
    """A path setup would write through is a symlink. Carries a plain sentence."""


LINKED_MESSAGE = "Something in that folder is a shortcut to another place, so nothing was done."

# What setup writes, as (destination, template). Their folders, the research folder and
# the history folder are checked for links too.
LAYOUT = [
    (".gitignore", "gitignore"),
    ("CLAUDE.md", "workspace-CLAUDE.md"),
    ("Home.html", "Home.html"),
    ("design-system/tokens.css", "design-system/tokens.css"),
    ("design-system/guidelines.md", "design-system/guidelines.md"),
    (".team/notes.md", "team/notes.md"),
    (".team/usage-log.md", "team/usage-log.md"),
]
WORKSPACE_ID = ".team/workspace-id"
OBSIDIAN_APP = ".obsidian/app.json"
_WRITTEN = (".git", "design-system", ".team", ".team/research", ".team/research/.gitkeep",
            WORKSPACE_ID, ".obsidian", OBSIDIAN_APP, *(dest for dest, _ in LAYOUT))

# The workspace is also an Obsidian vault. Its settings are saved with everything else,
# except the files Obsidian rewrites on every click; these lines are in the gitignore
# template and added to an adopted folder's own .gitignore.
OBSIDIAN_VOLATILE = (".obsidian/workspace*.json", ".obsidian/cache")
# Kept out of Obsidian's file list (Settings > Files and links > Excluded files): package
# folders, tools' data folders and the history. A filter between slashes is a pattern.
OBSIDIAN_SETTINGS = {"userIgnoreFilters": ["node_modules/", ".git/", "/^[^/]+/data(/|$)/"]}


UNSAFE_CONFIG_MESSAGE = ("Saving a version was stopped because something in your workspace's "
                         "history settings looks wrong. Ask for help before continuing.")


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


def _refuse_links(root: Path) -> None:
    """Raises LinkedPath when anything setup writes, or a folder it writes into, is a
    symlink: an adopted folder could otherwise send a write outside the workspace."""
    if any((root / rel).is_symlink() for rel in _WRITTEN):
        raise LinkedPath(LINKED_MESSAGE)


def _write_new(dest: Path, text: str) -> None:
    """Write through a temp file in the same folder, then rename it into place: the
    rename replaces a link put there since the check instead of writing through it."""
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=".astelier-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, dest)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _write_if_missing(dest: Path, template: str, friend_name: str) -> bool:
    if dest.exists() or dest.is_symlink():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    _write_new(dest, _render(template, friend_name))
    return True


def _has_commits(root: Path) -> bool:
    return _run_git(root, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode == 0


def _set_identity(root: Path, friend_name: str) -> None:
    """Name and email for saving versions, set locally when missing: global config is
    never read, so an adopted repository without its own would fail to save."""
    for key, value in (("user.name", friend_name or "Me"), ("user.email", USER_EMAIL)):
        if _run_git(root, "config", "--local", "--get", key, check=False).returncode != 0:
            _git(root, "config", "--local", key, value)


def _ignore_pattern(rel: str) -> str:
    """A .gitignore line matching exactly the file at `rel`, anchored at the root."""
    escaped = "".join("\\" + c if c in "*?[\\" else c for c in rel)
    # A line break can't be written in a pattern; "?" matches it (and only one character).
    escaped = escaped.replace("\n", "?").replace("\r", "?")
    stripped = escaped.rstrip(" ")
    return "/" + stripped + "\\ " * (len(escaped) - len(stripped))


def _ensure_ignored(root: Path, lines: tuple[str, ...]) -> None:
    """Append any of `lines` an adopted folder's own .gitignore lacks."""
    ignore = root / ".gitignore"
    text = ignore.read_text(encoding="utf-8")
    missing = [line for line in lines if line not in text.splitlines()]
    if missing:
        if text and not text.endswith("\n"):
            text += "\n"
        _write_new(ignore, text + "\n".join(missing) + "\n")


def _template_ignore_lines() -> tuple[str, ...]:
    text = (TEMPLATES / "gitignore").read_text(encoding="utf-8")
    return tuple(line for line in text.splitlines() if line.strip())


def _set_up_before(root: Path) -> bool:
    """True once the pack's own first save is in the history. An adopted folder may
    already have saves of its own; those don't count."""
    if not _has_commits(root):
        return False
    return FIRST_CHECKPOINT in _git(root, "log", "--format=%s").splitlines()


def read_id(root: Path) -> str | None:
    """The workspace's id, kept in its team notes so it survives a rename, or None."""
    try:
        text = (Path(root) / WORKSPACE_ID).read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None
    return text if len(text) == 32 and all(c in "0123456789abcdef" for c in text) else None


def _leave_out_bulk(root: Path) -> list[str]:
    """Add the folder's large files and bulk media to .gitignore before the first save.
    Returns their paths relative to the root."""
    listing = _git(root, "ls-files", "--others", "--exclude-standard", "-z")
    found = []
    for rel in listing.split("\0"):
        if not rel or rel.endswith("/"):
            continue
        try:
            info = os.lstat(root / rel)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and (
                Path(rel).suffix.lower() in BULK_SUFFIXES or info.st_size > LARGE_BYTES):
            found.append(rel)
    if found:
        ignore = root / ".gitignore"
        text = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        lines = [LEFT_OUT_HEADING, *(_ignore_pattern(rel) for rel in sorted(found))]
        _write_new(ignore, text + "\n".join(lines) + "\n")
    return found


def init(root: Path, friend_name: str) -> list[str]:
    """Create the workspace layout and its first checkpoint; safe to run again.

    The folder may already hold the friend's own files, and its own history: they're
    kept. Until the pack's first save exists, every line of the template .gitignore
    (secrets, data folders, Obsidian's volatile files) is merged into the folder's own
    .gitignore and its large files and bulk media are added, before anything is
    saved. Returns those paths (empty on a rerun). Starter files that already exist are never
    replaced, and a checkpoint is made only when something was added or no
    checkpoint exists yet (an interrupted run).

    Raises UnsafeGitConfig, changing nothing, when an existing repository's config
    holds a setting outside the known-safe set, and LinkedPath, changing nothing,
    when anything it would write through is a symlink.
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    _refuse_links(root)
    if (root / ".git").exists():
        _check_config(root)
    else:
        _git(root, "init", "-q")
    _set_identity(root, friend_name)
    added = [_write_if_missing(root / dest, tmpl, friend_name) for dest, tmpl in LAYOUT]
    research = root / ".team" / "research"
    if not research.exists():
        research.mkdir(parents=True)
        _write_new(research / ".gitkeep", "")
        added.append(True)
    if not (root / WORKSPACE_ID).exists():
        _write_new(root / WORKSPACE_ID, secrets.token_hex(16) + "\n")
        added.append(True)
    obsidian = root / OBSIDIAN_APP
    if not (root / ".obsidian").exists():
        obsidian.parent.mkdir()
        _write_new(obsidian, json.dumps(OBSIDIAN_SETTINGS, indent=2) + "\n")
        added.append(True)
    left_out: list[str] = []
    if not _set_up_before(root):
        _ensure_ignored(root, _template_ignore_lines())
        left_out = _leave_out_bulk(root)
        checkpoint(root, FIRST_CHECKPOINT)
    elif any(added):
        checkpoint(root, FIRST_CHECKPOINT)
    return left_out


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
