"""Merge the pack's essential settings into the user's Claude settings."""

from __future__ import annotations

import copy
import json
import os
import tempfile

from . import NAME, backup, paths, state

MARKETPLACE_NAME = f"{NAME}-marketplace"
# The only marketplace setup ever registers. Setup runs without a permission prompt,
# so taking the repo as an argument would let anything that can run it register an
# auto-updating source of code.
MARKETPLACE_REPO = "Scrappy-Poet-LLC/astelier"
PLUGIN_KEY = f"{NAME}@{MARKETPLACE_NAME}"

ASTELIER_DENY = [
    "Bash(sudo *)",
    "Bash(rm *)",
    "Bash(git push *)",
    "Bash(security find-*)",
    "Bash(security dump-*)",
    "Bash(security export *)",
    "Bash(sh)",
    "Bash(bash)",
    "Bash(zsh)",
    "Bash(sh *)",
    "Bash(bash *)",
    "Bash(zsh *)",
    "Bash(/bin/sh *)",
    "Bash(/bin/bash *)",
    "Bash(/bin/zsh *)",
    "Bash(/bin/rm *)",
    "Bash(/usr/bin/sudo *)",
    "Bash(env sudo *)",
    "Bash(env rm *)",
    "Bash(xargs rm *)",
    "Bash(xargs sudo *)",
    "Bash(find * -delete*)",
    "Bash(find * -exec rm *)",
    "Bash(git -C * push*)",
    "Read(~/Library/Keychains/**)",
    "Read(~/Library/Safari/**)",
    "Read(~/Library/Application Support/Google/Chrome/**)",
    "Read(~/Library/Application Support/Firefox/**)",
    # Workspace and personal git hooks and config could run code during an unprompted checkpoint.
    "Edit(**/.git/**)",
    "Write(**/.git/**)",
    "Edit(~/.gitconfig)",
    "Write(~/.gitconfig)",
    "Edit(~/.config/git/**)",
    "Write(~/.config/git/**)",
]
ASTELIER_ASK = [
    "Bash(brew *)",
    "Bash(npm install -g *)",
    "Bash(npm i -g *)",
    "Bash(pip install *)",
    "Bash(pip3 install *)",
    "Bash(trash *)",
    f"Bash({NAME}-trash *)",
    "Bash(osascript *)",
    # Workspace git config can make an unprompted checkpoint run code.
    "Bash(git config *)",
]

# The pack's own status, checkpoint, history and setup helpers run without a prompt; auto
# mode's classifier otherwise blocks them, and onboarding runs setup several times.
# astelier-history reads and restores the recorded workspace only, refusing a restore
# while anything is unsaved. astelier-show opens only documents inside the workspace
# (plain `open` could run apps and scripts), which is how work is shown. Trashing stays
# an ask.
ASTELIER_ALLOW = [
    f"Bash({NAME}-status)",
    f"Bash({NAME}-status *)",
    f"Bash({NAME}-checkpoint *)",
    f"Bash({NAME}-history *)",
    f"Bash({NAME}-setup *)",
    f"Bash({NAME}-show *)",
]

# Full model IDs, pinned so an alias moving to a new model never changes the friend's
# setup unannounced. Keyed by the friend's choice (state.MAIN_MODELS).
MODEL_IDS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5"}

ASTELIER_SETTINGS = {
    "model": MODEL_IDS["opus"],
    "fallbackModel": [MODEL_IDS["sonnet"]],
    "autoContinueAtUsageLimit": True,
    "permissions": {"defaultMode": "auto", "deny": ASTELIER_DENY, "ask": ASTELIER_ASK,
                    "allow": ASTELIER_ALLOW},
    "extraKnownMarketplaces": {
        MARKETPLACE_NAME: {"source": {"source": "github", "repo": MARKETPLACE_REPO},
                           "autoUpdate": True}
    },
    "enabledPlugins": {PLUGIN_KEY: True},
    # Desktop sessions run with the auto-updater off, so plugins never update there on their
    # own; this asks Claude Code to update them anyway. Untested in the desktop app: the
    # install-session runbook checks it a day after install.
    "env": {"FORCE_AUTOUPDATE_PLUGINS": "1"},
}


# Allow rules earlier builds granted and the pack now takes back: plain `open` can launch
# apps, scripts and URLs without a prompt; astelier-show opens workspace documents instead.
RETIRED_ALLOW = [
    "Bash(open *)",
]


class UnreadableSettings(Exception):
    """The existing settings file exists but isn't a readable JSON object."""


def _rule_prefix(rule: str) -> str:
    """'Bash(rm *)' -> 'Bash(rm'; drops the closing paren and a trailing wildcard."""
    rule = rule.strip()
    if rule.endswith(")"):
        rule = rule[:-1]
    if rule.endswith("*"):
        rule = rule[:-1]
    if rule.endswith(":"):
        rule = rule[:-1]
    return rule.rstrip(" ") if not rule.endswith("-") else rule


def _denied_prefixes() -> list[str]:
    # Rules with a wildcard in the middle can't be matched as a prefix; skip them.
    prefixes = [_rule_prefix(r) for r in ASTELIER_DENY if r.startswith("Bash(")]
    return [p for p in prefixes if "*" not in p]


def _covered(rule: str, prefix: str) -> bool:
    norm = _rule_prefix(rule)
    if norm == prefix:
        return True
    if not norm.startswith(prefix):
        return False
    # "Bash(sh" must not catch "Bash(shellcheck"; "Bash(security find-" ends in a
    # separator already, so anything after it is a match.
    return prefix.endswith("-") or norm[len(prefix)] == " "


def prune_allows(allow: list[str]) -> list[str]:
    prefixes = _denied_prefixes()
    return [r for r in allow if not any(_covered(r, p) for p in prefixes)]


def _union(existing: list, added: list) -> list:
    out = list(existing)
    out.extend(x for x in added if x not in out)
    return out


def merge(existing: dict, model: str = "opus") -> dict:
    """The friend's settings with the pack's essentials; `model` is the main model
    they chose (see state.MAIN_MODELS), written as its pinned ID."""
    out = copy.deepcopy(existing)
    pack = copy.deepcopy(ASTELIER_SETTINGS)
    pack["model"] = MODEL_IDS[model]
    # The fallback covers overloads of the main model, so it's always the other one.
    other = "opus" if model == "sonnet" else "sonnet"
    pack["fallbackModel"] = [MODEL_IDS[other]]

    for key in ("model", "fallbackModel", "autoContinueAtUsageLimit"):
        out[key] = pack[key]

    perms = out.get("permissions")
    if not isinstance(perms, dict):
        perms = {}
    perms["defaultMode"] = pack["permissions"]["defaultMode"]
    for key in ("deny", "ask"):
        current = perms.get(key)
        perms[key] = _union(current if isinstance(current, list) else [], pack["permissions"][key])
    current = perms.get("allow")
    kept = [r for r in prune_allows(current) if r not in RETIRED_ALLOW] \
        if isinstance(current, list) else []
    perms["allow"] = _union(kept, pack["permissions"]["allow"])
    out["permissions"] = perms

    for key in ("extraKnownMarketplaces", "enabledPlugins", "env"):
        section = out.get(key)
        if not isinstance(section, dict):
            section = {}
        section.update(pack[key])
        out[key] = section
    return out


def _load(path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:  # ValueError covers bad JSON and bad UTF-8
        raise UnreadableSettings from exc
    if not isinstance(data, dict):
        raise UnreadableSettings
    return data


def write_user_settings(stamp: str, model: str | None = None) -> None:
    """Back up, merge and atomically write ~/.claude/settings.json, with `model` as the
    main model, or the one saved in the setup state when it's None.

    Raises UnreadableSettings (after backing up) if the existing file can't be
    parsed; the file is left exactly as it was.
    """
    path = paths.user_settings()
    try:
        backup.backup(path, stamp)
    except OSError as exc:
        raise UnreadableSettings from exc
    existing = _load(path) if path.exists() else {}
    # Write through a symlink so the link itself is preserved.
    path = path.resolve()
    merged = merge(existing, model or state.read()["model"])
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".settings-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2, ensure_ascii=False)
            f.write("\n")
        if path.exists():
            os.chmod(tmp, path.stat().st_mode & 0o7777)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
