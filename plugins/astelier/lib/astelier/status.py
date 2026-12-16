"""Plain-language facts about the friend's setup, printed at session start."""

from __future__ import annotations

import json
import os
from pathlib import Path

from . import migrations, paths, state

# Folders macOS may sync to iCloud, relative to home.
SYNCED = (("Desktop",), ("Documents",), ("Library", "Mobile Documents"))


def _under(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def icloud_risk(folder: Path) -> bool:
    """True when `folder` sits in a location macOS may sync to iCloud."""
    home = paths.home().resolve()
    folder = Path(folder).expanduser().resolve()
    return any(_under(folder, home.joinpath(*p)) for p in SYNCED)


def facts(cwd: Path) -> dict:
    s = state.read()
    done = [step for step in state.STEPS if step in s["steps_done"]]
    ws = Path(s["workspace"]).expanduser().resolve() if s["workspace"] else None
    return {
        "onboarded": len(done) == len(state.STEPS),
        "partial": 0 < len(done) < len(state.STEPS),
        "steps_done": done,
        "workspace": ws,
        "in_workspace": bool(ws) and _under(Path(cwd).resolve(), ws),
        "icloud_risk": bool(ws) and icloud_risk(ws),
        "migrations_applied": [],
        "workspace_moved": False,
        "vault": s["vault"],
        "version": s["setup_version"],
    }


def lines(f: dict) -> list[str]:
    out = []
    if f["onboarded"]:
        # One line whatever the folder is called, so a name can't add a line of its own.
        vault = f" Vault: {' '.join(f['vault'].split())}." if f.get("vault") else ""
        out.append(f"Astelier setup: done. Workspace: {f['workspace'].name}.{vault}")
    elif f["partial"]:
        todo = [step for step in state.STEPS if step not in f["steps_done"]]
        out.append(f"Astelier setup: partly done ({', '.join(f['steps_done'])} saved; "
                   f"{' and '.join(todo)} still to do).")
    else:
        out.append("Astelier setup: not done yet.")
    if f.get("workspace_moved"):
        out.append("Astelier setup: workspace moved; record updated.")
    if f["onboarded"] and not f["in_workspace"]:
        out.append("Astelier setup: this session is not in the workspace folder.")
    if f["icloud_risk"]:
        out.append("Astelier setup: the workspace folder may be synced by iCloud.")
    if f["migrations_applied"]:
        out.append("Astelier setup: applied updates " + ", ".join(str(v) for v in f["migrations_applied"]) + ".")
    return out


def hook_json(text: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                              "additionalContext": text}})


def run(apply_migrations: bool, hook: bool) -> str:
    cwd = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()) if hook else Path.cwd()
    applied: list[int] = []
    # A home that never started setup has nothing to update.
    if apply_migrations and state.read()["steps_done"]:
        applied = migrations.apply_pending()
    try:
        moved = state.follow_rename(cwd)
    except OSError:
        moved = False
    root, _ = state.recorded_workspace()
    if root is not None:
        try:
            state.follow_vault(root)
        except OSError:
            pass
    f = facts(cwd)
    f["migrations_applied"] = applied
    f["workspace_moved"] = moved
    text = "\n".join(lines(f))
    return hook_json(text) if hook else text
