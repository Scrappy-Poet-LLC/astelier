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

# Lines that keep tools' information and secrets out of the history at any depth (tools
# live in Tools/<tool>/, adopted ones at the top level). Every checkpoint makes sure the
# workspace's .gitignore has them before anything is added.
PROTECTED = ("**/data/", "**/secrets.txt", "**/.env", "**/*.key", "**/*.pem")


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

# What setup writes at the workspace root, as (destination, template). Their folders and
# the history folder are checked for links too.
LAYOUT = [
    (".gitignore", "gitignore"),
    ("CLAUDE.md", "workspace-CLAUDE.md"),
    ("Home.html", "Home.html"),
    ("design-system/tokens.css", "design-system/tokens.css"),
    (".team/notes.md", "team/notes.md"),
    (".team/usage-log.md", "team/usage-log.md"),
]
WORKSPACE_ID = ".team/workspace-id"
# Every new tool's source lives in its own folder in here. Folders an adopted workspace
# already held stay where they were.
TOOLS = "Tools"
_WRITTEN = (".git", "design-system", ".team", TOOLS, WORKSPACE_ID,
            *(dest for dest, _ in LAYOUT))

# The Obsidian vault: a subfolder of the workspace holding what the friend reads (research,
# the design guidelines). Tool source is never inside it, so Obsidian shows nothing to hide.
# Renaming the vault in Obsidian renames only this folder; the id file inside it lets the
# pack find it again under its new name.
VAULT_NAME = "My Astelier"
VAULT_ID = ".obsidian/astelier-vault.json"
# What setup writes inside the vault, as (destination, template).
VAULT_LAYOUT = [
    ("Research/README.md", "vault/Research/README.md"),
    ("Design guidelines.md", "vault/Design guidelines.md"),
]
_VAULT_WRITTEN = (".obsidian", "Research", VAULT_ID, *(dest for dest, _ in VAULT_LAYOUT))

# Obsidian's own settings are saved with everything else, except the files it rewrites on
# every click; these lines, matching any vault at any depth, are in the gitignore
# template and merged into the workspace's .gitignore on every setup run.
OBSIDIAN_VOLATILE = ("**/.obsidian/workspace*.json", "**/.obsidian/cache")


def _read_id_text(text: str) -> str | None:
    text = text.strip()
    return text if len(text) == 32 and all(c in "0123456789abcdef" for c in text) else None


def read_vault_id(folder: Path) -> str | None:
    """The vault id in `folder`, or None when it isn't the pack's vault. Links are never
    followed: the folder, its .obsidian and the id file must all be real."""
    folder = Path(folder)
    if any(p.is_symlink() for p in (folder, folder / ".obsidian", folder / VAULT_ID)):
        return None
    try:
        data = json.loads((folder / VAULT_ID).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ident = data.get("id") if isinstance(data, dict) else None
    return _read_id_text(ident) if isinstance(ident, str) else None


def vaults(root: Path, vault_id: str | None = None) -> list[Path]:
    """The workspace's immediate subfolders holding a vault id (`vault_id` when given),
    by name."""
    try:
        entries = sorted(Path(root).iterdir(), key=lambda p: p.name)
    except OSError:
        return []
    found = []
    for entry in entries:
        if entry.is_symlink() or not entry.is_dir():
            continue
        ident = read_vault_id(entry)
        if ident and (vault_id is None or ident == vault_id):
            found.append(entry)
    return found


def find_vault(root: Path, vault_id: str | None = None,
               recorded: str | None = None) -> Path | None:
    """The vault folder, or None. The `recorded` name wins while that folder still holds
    `vault_id` (any vault id when None). Otherwise it's the one immediate subfolder that
    holds it; when several do (a copy of the vault), none is picked, so a copy is never
    taken for the vault."""
    if recorded and "/" not in recorded and recorded not in (".", ".."):
        candidate = Path(root) / recorded
        ident = read_vault_id(candidate) if candidate.is_dir() else None
        if ident and (vault_id is None or ident == vault_id):
            return candidate
    found = vaults(root, vault_id)
    return found[0] if len(found) == 1 else None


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


def _refuse_links(root: Path, vault: str) -> None:
    """Raises LinkedPath when anything setup writes, or a folder it writes into, is a
    symlink: an adopted folder could otherwise send a write outside the workspace."""
    written = (*_WRITTEN, vault, *(f"{vault}/{rel}" for rel in _VAULT_WRITTEN))
    if any((root / rel).is_symlink() for rel in written):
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


def _ensure_ignored(root: Path, lines: tuple[str, ...]) -> bool:
    """Append any of `lines` the workspace's .gitignore lacks, creating it when missing.
    True when it changed. Raises UnsafeGitConfig when .gitignore is a link: it's never
    read or written through."""
    ignore = root / ".gitignore"
    if ignore.is_symlink():
        raise UnsafeGitConfig
    text = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    missing = [line for line in lines if line not in text.splitlines()]
    if not missing:
        return False
    if text and not text.endswith("\n"):
        text += "\n"
    _write_new(ignore, text + "\n".join(missing) + "\n")
    return True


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
        text = (Path(root) / WORKSPACE_ID).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return None
    return _read_id_text(text)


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


def init(root: Path, friend_name: str, vault_name: str | None = None) -> list[str]:
    """Create the workspace layout and its first checkpoint; safe to run again.

    The folder may already hold the friend's own files, and its own history: they're
    kept where they are. The vault is `vault_name` (the recorded one) while it holds a
    vault id, else the one subfolder holding a vault id, whatever it's called now, else a
    new `My Astelier`. On every run, every line of the template .gitignore (secrets, data
    folders, Obsidian's volatile files) is merged into the folder's .gitignore. Until the
    pack's first save exists, the folder's large files and bulk media are also added to
    it, before anything is saved. Returns those paths (empty on a rerun). Starter files
    that already exist are never replaced, and a checkpoint is made only when something
    was added or no checkpoint exists yet (an interrupted run).

    Raises UnsafeGitConfig, changing nothing, when an existing repository's config
    holds a setting outside the known-safe set, and LinkedPath, changing nothing,
    when anything it would write through is a symlink.
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    existing = vaults(root)
    # With several vaults and none of them the recorded one, starter files go into the
    # first: setup never makes another vault next to existing ones.
    vault = find_vault(root, None, vault_name) or (existing[0] if existing else root / VAULT_NAME)
    _refuse_links(root, vault.name)
    if (root / ".git").exists():
        _check_config(root)
    else:
        _git(root, "init", "-q")
    _set_identity(root, friend_name)
    added = [_write_if_missing(root / dest, tmpl, friend_name) for dest, tmpl in LAYOUT]
    added += [_write_if_missing(vault / dest, tmpl, friend_name) for dest, tmpl in VAULT_LAYOUT]
    (root / TOOLS).mkdir(exist_ok=True)
    if not (root / WORKSPACE_ID).exists():
        _write_new(root / WORKSPACE_ID, secrets.token_hex(16) + "\n")
        added.append(True)
    if read_vault_id(vault) is None:
        (vault / ".obsidian").mkdir(parents=True, exist_ok=True)
        _write_new(vault / VAULT_ID, json.dumps({"id": secrets.token_hex(16)}) + "\n")
        added.append(True)
    # Every run, not only the first: a workspace set up before a line was added gets it.
    added.append(_ensure_ignored(root, _template_ignore_lines()))
    left_out: list[str] = []
    if not _set_up_before(root):
        left_out = _leave_out_bulk(root)
        checkpoint(root, FIRST_CHECKPOINT)
    elif any(added):
        checkpoint(root, FIRST_CHECKPOINT)
    return left_out


def checkpoint(root: Path, message: str) -> bool:
    """Save everything that changed under `message`. False when nothing changed.

    Raises UnsafeGitConfig, saving nothing, when the workspace's git config
    holds any setting outside the known-safe set, or its .gitignore is a link.
    """
    root = Path(root)
    _check_config(root)
    _ensure_ignored(root, PROTECTED)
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
