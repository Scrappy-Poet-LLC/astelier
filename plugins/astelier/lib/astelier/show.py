"""Open a file from the friend's workspace for them to see, and nothing else.

Opening runs without a permission prompt, so only plain documents inside the
workspace are opened: never an app, a script, a URL given to it or a file outside it.
Notes and text (.md, .txt) open in the app the friend named for notes when it's
installed, otherwise in their Mac's default app. When that app is Obsidian, a note
inside the vault opens through Obsidian's own link to that note (built here from the
checked path), since handing Obsidian the file brings it forward without opening the
note. Any file named secrets.txt opens only in TextEdit, viewed or edited: a notes app
such as Obsidian may sync its files, and keys must stay on the Mac.
"""

from __future__ import annotations

import os
import plistlib
import stat
import subprocess
import unicodedata
from pathlib import Path
from urllib.parse import quote
from typing import Callable, Sequence, Tuple

from . import paths

Checked = Tuple[Path, os.stat_result]

VIEWABLE = frozenset({".html", ".htm", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".pdf",
                      ".csv", ".txt", ".md"})
SECRETS_NAME = "secrets.txt"
# Opened in the app the friend named for notes. The user accepted that any app they
# name opens these without a prompt; secrets.txt is the exception, always TextEdit.
TEXT_DOCS = frozenset({".md", ".txt"})
# Obsidian, known by its app name or its bundle identifier (believed to be md.obsidian;
# not checked on a Mac with Obsidian), opens a vault's note through its own link.
OBSIDIAN_NAME = "obsidian"
OBSIDIAN_ID = "md.obsidian"
# Apps that run the files they open: never a notes app (user decision; any other installed
# app is allowed). Compared after NFC and casefold, without a trailing ".app".
RUNNERS = frozenset({"terminal", "iterm", "iterm2", "script editor", "automator", "warp",
                     "ghostty", "alacritty", "kitty", "wezterm", "hyper", "shortcuts"})


def runs_files(name: str) -> bool:
    """True when `name` is an app that runs the files it opens."""
    key = unicodedata.normalize("NFC", name.strip()).casefold()
    if key.endswith(".app"):
        key = key[:-4].strip()
    return key in RUNNERS


def app_dirs() -> list[Path]:
    return [Path("/Applications"), Path("/System/Applications"), paths.home() / "Applications"]


# Checked on the bundle itself, so a runner copied under another name is still caught.
RUNNER_IDS = frozenset({"com.apple.Terminal", "com.googlecode.iterm2", "com.apple.ScriptEditor2",
                        "com.apple.Automator", "com.apple.shortcuts", "com.mitchellh.ghostty",
                        "org.alacritty", "net.kovidgoyal.kitty", "com.github.wez.wezterm",
                        "co.zeit.hyper"})
RUNNER_ID_PREFIXES = ("dev.warp",)


def _bundle_id(bundle: Path) -> str | None:
    """The bundle's identifier, or None when it can't be read."""
    try:
        with open(bundle / "Contents" / "Info.plist", "rb") as f:
            info = plistlib.load(f)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None
    ident = info.get("CFBundleIdentifier") if isinstance(info, dict) else None
    return ident if isinstance(ident, str) else None


def _runs_files_bundle(bundle: Path) -> bool:
    """True when the bundle's identifier is a runner's, or it can't be read."""
    ident = _bundle_id(bundle)
    if ident is None:
        return True
    return ident in RUNNER_IDS or ident.startswith(RUNNER_ID_PREFIXES)


def obsidian_link(note: Path) -> str:
    """Obsidian's link that opens the note at this absolute path, every character but
    letters, digits and "-._~" percent-encoded, so the path can't add to the link."""
    return "obsidian://open?path=" + quote(str(note), safe="")


def find_app(name: str) -> Path | None:
    """The installed `<name>.app` in the usual app folders, or None. `name` is a plain
    app name, never a path. The bundle must be a real folder in that app folder (not a
    link), and never an app that runs the files it opens, by name or by identifier."""
    name = name.strip()
    if not name or "/" in name or runs_files(name):
        return None
    for folder in app_dirs():
        bundle = folder / f"{name}.app"
        if not bundle.is_dir():
            continue
        try:
            outside = bundle.is_symlink() or bundle.resolve().parent != folder.resolve()
        except (OSError, RuntimeError):
            outside = True
        if outside or _runs_files_bundle(bundle):
            return None
        return bundle
    return None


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
    """A tool's `data/secrets.txt` inside the workspace (`Tools/<tool>/data/secrets.txt`,
    or `<tool>/data/secrets.txt` for a tool an adopted folder already held), checked, or
    Refused."""
    resolved, info = _inside(root, target)
    rel = resolved.relative_to(root.resolve()).parts
    # macOS's default file system ignores case, so Data/Secrets.TXT is the same file.
    folded = [unicodedata.normalize("NFC", part).casefold() for part in rel]
    if len(folded) == 4 and folded[0] == "tools":
        folded = folded[1:]
    if len(folded) != 3 or folded[1] != "data" or folded[2] != SECRETS_NAME:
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


def _is_obsidian(app: Path) -> bool:
    name = unicodedata.normalize("NFC", app.stem).casefold()
    return name == OBSIDIAN_NAME or _bundle_id(app) == OBSIDIAN_ID


def _in_vault(resolved: Path, vault: Path | None) -> bool:
    if vault is None:
        return False
    try:
        resolved.relative_to(vault.resolve())
    except (ValueError, OSError, RuntimeError):
        return False
    return True


def show(root: Path, target: Path, edit: bool = False,
         opener: Callable[[Sequence[str]], None] = _run_open, text_app: str = "",
         vault: Path | None = None) -> Path:
    """Opens target (resolved against root when relative) and returns its resolved path.
    `text_app` names the friend's notes app; it's checked again here, and the Mac's
    default app stands in when it's missing. `vault` is the workspace's Obsidian vault
    folder, if it has one."""
    target = target if target.is_absolute() else root / target
    if edit:
        resolved = _still_the_same(secrets_file(root, target))
        opener(["-e", str(resolved)])
    else:
        resolved = _still_the_same(viewable(root, target))
        app = find_app(text_app) if text_app else None
        # macOS's default file system ignores case, so Secrets.TXT is the same name.
        if unicodedata.normalize("NFC", resolved.name).casefold() == SECRETS_NAME:
            opener(["-e", str(resolved)])
        elif (app and resolved.suffix.lower() == ".md" and _is_obsidian(app)
              and _in_vault(resolved, vault)):
            opener([obsidian_link(resolved)])
        elif app and resolved.suffix.lower() in TEXT_DOCS:
            opener(["-a", str(app), str(resolved)])
        else:
            opener([str(resolved)])
    return resolved
