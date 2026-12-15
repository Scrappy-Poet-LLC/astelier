"""The workspace's saved versions: list them, check for unsaved changes, compare and restore.

Skills read and restore history through these, so no history command appears in the
friend's view. Every call goes through workspace.py's safe git invocation and refuses,
running nothing else, when the workspace's git config holds a setting outside the
known-safe set. Team notes in `.team/` and the research in `Research/` are never restored:
they record what's happening now, including the restore itself, and going back must not
roll back the research.
"""

from __future__ import annotations

from pathlib import Path

from . import workspace

TEAM = ".team"
RESEARCH = "Research"
# Folders that restore, diff and the unsaved-work check leave alone.
KEPT = (TEAM, RESEARCH)
_NOT_KEPT = tuple(f":(exclude,icase,literal){name}" for name in KEPT)


class Refused(Exception):
    """The request can't be carried out safely. Carries a plain sentence."""


def _git(root: Path, *args: str) -> str:
    return workspace._run_git(root, *args).stdout


def _checked(root: Path) -> Path:
    root = Path(root)
    workspace._check_config(root)
    return root


def _commit(root: Path, version: str) -> str:
    """The full ID of a saved version, or Refused."""
    if not version or version.startswith("-"):
        raise Refused("That saved version couldn't be found, so nothing was changed.")
    found = workspace._run_git(root, "rev-parse", "--verify", "-q", f"{version}^{{commit}}",
                               check=False)
    if found.returncode != 0:
        raise Refused("That saved version couldn't be found, so nothing was changed.")
    return found.stdout.strip()


def _tool_name(tool: str) -> str:
    """A top-level tool folder's name, or Refused."""
    parts = Path(tool.strip().rstrip("/")).parts
    if len(parts) != 1 or parts[0].casefold() in (".", "..", ".git", *(k.casefold() for k in KEPT)) or parts[0].startswith("-"):
        raise Refused("Only one tool's folder can be restored on its own, so nothing was changed.")
    return parts[0]


def log(root: Path, since: str | None = None, count: int = 20) -> str:
    """Saved versions, newest first: `<version> <weekday> <date> <time> <label>` per line."""
    root = _checked(root)
    if not workspace._has_commits(root):
        return ""
    args = ["log", f"--max-count={max(1, count)}",
            "--format=%h %ad %s", "--date=format-local:%a %Y-%m-%d %H:%M"]
    if since:
        args.append(f"--since={since}")
    return _git(root, *args)


def unsaved(root: Path) -> tuple[list[str], list[str]]:
    """Paths with unsaved changes: (outside the team notes or research, inside them)."""
    root = _checked(root)
    listing = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    outside, team = [], []
    entries = iter(listing.split("\0"))
    for entry in entries:
        if not entry:
            continue
        code, path = entry[:2], entry[3:]
        if code[0] in "RC":
            next(entries, None)  # the name it was renamed or copied from
        (team if any(path.casefold() == k.casefold() or path.casefold().startswith(k.casefold() + "/") for k in KEPT) else outside).append(path)
    return outside, team


def status(root: Path) -> str:
    outside, team = unsaved(root)
    lines = [f"Unsaved changes outside the team notes or research: {'yes' if outside else 'no'}",
             f"Unsaved changes in the team notes or research: {'yes' if team else 'no'}"]
    lines += [f"  {p}" for p in outside + team]
    return "\n".join(lines) + "\n"


def restore(root: Path, version: str, tool: str | None = None) -> None:
    """Put the workspace (or one tool's folder) back the way it was at `version`,
    leaving `.team/` and `Research/` alone. The caller then saves the result as a new version.

    Refuses when there are unsaved changes outside the team notes or research: they'd be lost.
    """
    root = _checked(root)
    target = _commit(root, version)
    outside, _ = unsaved(root)
    if outside:
        raise Refused("There are unsaved changes, so nothing was changed; save them first.")
    if tool:
        name = _tool_name(tool)
        # ls-tree takes paths literally; restore takes pathspecs, so the name is marked literal.
        if not _git(root, "ls-tree", "--name-only", target, "--", name).strip():
            raise Refused("That tool wasn't in that saved version, so nothing was changed.")
        paths = [f":(literal){name}/"]
    else:
        paths = [".", *_NOT_KEPT]
    _git(root, "restore", f"--source={target}", "--staged", "--worktree", "--", *paths)


def diff(root: Path, version: str, full: bool = False) -> str:
    """What differs between `version` and the workspace now, outside `.team/` and `Research/`: the changed
    files with a count of changed lines, and with `full`, the changed lines themselves."""
    root = _checked(root)
    target = _commit(root, version)
    args = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--stat"]
    if full:
        args.append("--patch")
    return _git(root, *args, target, "--", ".", *_NOT_KEPT)
