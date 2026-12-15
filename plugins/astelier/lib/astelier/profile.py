"""The friend's personal choices: ~/.claude/<astelier>/profile.md and its import in ~/.claude/CLAUDE.md."""

from __future__ import annotations

import json
import os
import re
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path

from . import NAME, backup, paths

EXPLAIN_LEVELS = ("just-do-it", "a-little", "teach-me")
_EXPLAIN_PROSE = {
    "just-do-it": "just do it, no explanations unless asked",
    "a-little": "a little, one plain sentence of why when it helps",
    "teach-me": "teach me, walk through the reasoning in plain words",
}
# The friend's Claude plan, learned at onboarding; "" until they've said.
PLANS = ("pro", "max", "work", "unsure")
_PLAN_PROSE = {"pro": "Pro", "max": "Max", "work": "through their work",
               "unsure": "not sure which"}
_START = f"<!-- {NAME}:start -->"
_END = f"<!-- {NAME}:end -->"
BLOCK = f"{_START}\n@~/.claude/{NAME}/profile.md\n{_END}\n"
_BLOCK_RE = re.compile(re.escape(_START) + r".*?" + re.escape(_END) + r"\n?", re.DOTALL)
# Free-text answers are capped, and an "@" that starts a word is spelled out: profile.md is
# imported into Claude's memory, where "@path" would import another file.
TEXT_LIMIT = 200
_AT_WORD_RE = re.compile(r"(^|\s)@")
_DATA_RE = re.compile(r"\A<!-- " + re.escape(NAME) + r"-profile (\{.*?\}) -->\n", re.DOTALL)


@dataclass
class Profile:
    name: str = ""
    tone: str = ""
    explain: str = "a-little"
    interests: list[str] = field(default_factory=list)
    workspace: str = ""
    plan: str = ""
    editor: str = ""


class UnreadableFile(Exception):
    """An existing file couldn't be read as text."""


def profile_path() -> Path:
    return paths.astelier_dir() / "profile.md"


def claude_md_path() -> Path:
    return paths.home() / ".claude" / "CLAUDE.md"


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _no_imports(text: str) -> str:
    return _AT_WORD_RE.sub(r"\1at ", text)


def clean_text(text: str) -> str:
    """A free-text answer as it's saved: one line, capped, and unable to import a file."""
    return _no_imports(_one_line(text))[:TEXT_LIMIT].strip()


def render(p: Profile) -> str:
    # ensure_ascii escapes everything but ">" and "@", which only occur inside strings:
    # escaping ">" keeps a value from closing the comment, and "@" from importing a file.
    data = (json.dumps(asdict(p), ensure_ascii=True)
            .replace(">", "\\u003e").replace("@", "\\u0040"))
    lines = [f"<!-- {NAME}-profile {data} -->", ""]
    who = _one_line(p.name)
    lines.append(f"You're working with {who}." if who else "You're working with a friend.")
    if _one_line(p.tone):
        lines.append(f"Tone: {_one_line(p.tone)}.")
    lines.append(f"Explaining: {_EXPLAIN_PROSE[p.explain]}.")
    interests = [_one_line(i) for i in p.interests if _one_line(i)]
    if interests:
        lines.append(f"They're into: {', '.join(interests)}.")
    if p.plan in PLANS:
        lines.append(f"Their Claude plan: {_PLAN_PROSE[p.plan]}.")
    if _one_line(p.editor):
        lines.append(f"They read notes and text in {_no_imports(_one_line(p.editor))}.")
    if _one_line(p.workspace):
        lines.append(f"Their workspace folder is called {_no_imports(_one_line(p.workspace))}.")
    return "\n".join(lines) + "\n"


def read() -> Profile | None:
    try:
        text = profile_path().read_text(encoding="utf-8")
        m = _DATA_RE.match(text)
        d = json.loads(m.group(1)) if m else None
        if not isinstance(d, dict):
            return None
        interests = d.get("interests", [])
        explain = d.get("explain", "a-little")
        if explain not in EXPLAIN_LEVELS or not isinstance(interests, list):
            return None
        plan = d.get("plan", "")
        return Profile(str(d.get("name", "")), str(d.get("tone", "")), explain,
                       [str(i) for i in interests], str(d.get("workspace", "")),
                       plan if plan in PLANS else "", str(d.get("editor", "")))
    except (OSError, ValueError):
        return None


def own_notes() -> str | None:
    """The friend's ~/.claude/CLAUDE.md without the pack's import block, or None.

    Raises UnreadableFile when it exists but can't be read as text.
    """
    text = _read_text(claude_md_path())
    if text is None:
        return None
    rest = _BLOCK_RE.sub("", text).strip()
    return rest or None


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        raise UnreadableFile from exc


def _atomic_write(path: Path, text: str) -> None:
    path = path.resolve()  # write through a symlink so the link survives
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".astelier-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o7777)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _with_block(existing: str | None) -> str:
    if existing is None or not existing.strip():
        return BLOCK
    if _BLOCK_RE.search(existing):
        seen = []
        def once(m):
            seen.append(1)
            return BLOCK if len(seen) == 1 else ""
        return _BLOCK_RE.sub(once, existing)
    sep = "" if existing.endswith("\n\n") else ("\n" if existing.endswith("\n") else "\n\n")
    return existing + sep + BLOCK


def write(p: Profile, stamp: str) -> None:
    """Back up, then write profile.md and make sure CLAUDE.md imports it exactly once.

    Raises ValueError for an unknown `explain` level and UnreadableFile when an
    existing CLAUDE.md can't be read as text; nothing is changed in either case.
    """
    if p.explain not in EXPLAIN_LEVELS:
        raise ValueError(p.explain)
    if p.plan and p.plan not in PLANS:
        raise ValueError(p.plan)
    p = Profile(clean_text(p.name), clean_text(p.tone), p.explain,
                [c for c in (clean_text(i) for i in p.interests) if c], p.workspace,
                p.plan, clean_text(p.editor))
    claude_md = claude_md_path()
    existing = _read_text(claude_md)
    backup.backup(profile_path(), stamp)
    backup.backup(claude_md, stamp)
    _atomic_write(profile_path(), render(p))
    updated = _with_block(existing)
    if updated != existing:
        _atomic_write(claude_md, updated)
