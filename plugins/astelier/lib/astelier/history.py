"""The workspace's saved versions: list them, check for unsaved changes, compare and restore.

Skills read and restore history through these, so no history command appears in the
friend's view. Every call goes through workspace.py's safe git invocation and refuses,
running nothing else, when the workspace's git config holds a setting outside the
known-safe set. Team notes in `.team/` and the vault folder (research, design guidelines,
anything else the friend reads in Obsidian) are never restored: they record what's happening
now, including the restore itself, and going back must not roll back what they read. The
vault is found by its id file, under whatever name it has now, had at the version being
compared, or had at the newest save, so a renamed vault is never brought back under its old
name.
"""

from __future__ import annotations

from pathlib import Path

from . import workspace

TEAM = ".team"
_VAULT_ID_PARTS = tuple(workspace.VAULT_ID.split("/"))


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


def _vaults_at(root: Path, version: str) -> set[str]:
    """Names of the top-level folders holding a vault id at a saved version."""
    listing = _git(root, "ls-tree", "-r", "-z", "--name-only", version)
    return {path.split("/")[0] for path in listing.split("\0")
            if tuple(path.split("/")[1:]) == _VAULT_ID_PARTS}


def kept(root: Path, *versions: str) -> tuple[str, ...]:
    """Folders restore, diff and the unsaved-work check leave alone: the team notes and
    the vault, under its name now and at each of `versions`."""
    names = {TEAM, *(p.name for p in workspace.vaults(root))}
    for version in versions:
        names |= _vaults_at(root, version)
    return tuple(sorted(names))


def _not_kept(names: tuple[str, ...]) -> list[str]:
    return [f":(exclude,icase,literal){name}" for name in names]


def _in(path: str, names: tuple[str, ...]) -> bool:
    folded = path.casefold()
    return any(folded == n.casefold() or folded.startswith(n.casefold() + "/") for n in names)


def _tool_name(tool: str, names: tuple[str, ...]) -> str:
    """One tool's folder: `Tools/<tool>`, or a top-level folder an adopted workspace already
    held. Refused otherwise."""
    parts = Path(tool.strip().rstrip("/")).parts
    bad = Refused("Only one tool's folder can be restored on its own, so nothing was changed.")
    if len(parts) == 2 and parts[0].casefold() == workspace.TOOLS.casefold():
        parts = (workspace.TOOLS, parts[1])
        name = parts[1]
    elif len(parts) == 1:
        name = parts[0]
        if name.casefold() in (workspace.TOOLS.casefold(), *(n.casefold() for n in names)):
            raise bad
    else:
        raise bad
    if name.casefold() in (".", "..", ".git") or parts[0].startswith("-") or name.startswith("-"):
        raise bad
    return "/".join(parts)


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
    """Paths with unsaved changes: (outside the team notes and vault, inside them)."""
    root = _checked(root)
    names = kept(root, "HEAD") if workspace._has_commits(root) else kept(root)
    listing = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    outside, team = [], []
    entries = iter(listing.split("\0"))
    for entry in entries:
        if not entry:
            continue
        code, path = entry[:2], entry[3:]
        if code[0] in "RC":
            next(entries, None)  # the name it was renamed or copied from
        (team if _in(path, names) else outside).append(path)
    return outside, team


def status(root: Path) -> str:
    outside, team = unsaved(root)
    lines = [f"Unsaved changes outside the team notes and vault: {'yes' if outside else 'no'}",
             f"Unsaved changes in the team notes or vault: {'yes' if team else 'no'}"]
    lines += [f"  {p}" for p in outside + team]
    return "\n".join(lines) + "\n"


def restore(root: Path, version: str, tool: str | None = None) -> None:
    """Put the workspace (or one tool's folder) back the way it was at `version`,
    leaving `.team/` and the vault alone. The caller then saves the result as a new version.

    Refuses when there are unsaved changes outside the team notes and vault: they'd be lost.
    """
    root = _checked(root)
    target = _commit(root, version)
    outside, _ = unsaved(root)
    if outside:
        raise Refused("There are unsaved changes, so nothing was changed; save them first.")
    names = kept(root, target, "HEAD")
    if tool:
        name = _tool_name(tool, names)
        # ls-tree takes paths literally; restore takes pathspecs, so the name is marked literal.
        if not _git(root, "ls-tree", "--name-only", target, "--", name).strip():
            raise Refused("That tool wasn't in that saved version, so nothing was changed.")
        paths = [f":(literal){name}/"]
    else:
        paths = [".", *_not_kept(names)]
    _git(root, "restore", f"--source={target}", "--staged", "--worktree", "--", *paths)


def diff(root: Path, version: str, full: bool = False) -> str:
    """What differs between `version` and the workspace now, outside `.team/` and the vault:
    the changed files with a count of changed lines, and with `full`, the changed lines
    themselves."""
    root = _checked(root)
    target = _commit(root, version)
    args = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--stat"]
    if full:
        args.append("--patch")
    return _git(root, *args, target, "--", ".", *_not_kept(kept(root, target, "HEAD")))
