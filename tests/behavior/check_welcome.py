"""Asserts what a welcome run left in the temp home and workspace.

Run by a welcome scenario's check.sh (see run.sh), with the workspace as the working
directory and ASTELIER_HOME, ASTELIER_PLUGIN_DIR and ASTELIER_TRANSCRIPT exported. Prints one line per
check and exits 1 if any failed.

  --name/--tone/--explain   expected profile values (tone: case-insensitive, whole value)
  --interest TEXT           a saved interest must contain TEXT (repeatable)
  --look new|kept           new: the design system was written from the friend's answers;
                            kept: design-system/ is unchanged since the seeded checkpoint
  --notes-kept TEXT         ~/.claude/CLAUDE.md still contains TEXT
  --backup REL=TEXT         a backup of REL (relative to home) contains TEXT (repeatable)
  --unchanged-except F,...  every other profile field equals the seeded profile
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["ASTELIER_PLUGIN_DIR"]) / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from astelier import profile, state  # noqa: E402
from score import count_jargon, count_paths  # noqa: E402

TOKENS = ("--color-background", "--color-surface", "--color-text", "--color-muted",
          "--color-accent", "--font-body", "--text-base", "--space-1", "--space-2",
          "--space-3", "--space-4", "--space-6", "--radius")
# Files under ASTELIER_HOME where a setup.sh records its last checkpoint and its profile.
SEED_HEAD = "seed-head"
SEED_PROFILE = "seed-profile.json"

failures = []


def check(ok: bool, label: str, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + label + (f" ({detail})" if detail and not ok else ""))
    if not ok:
        failures.append(label)


def git(*args: str) -> str:
    r = subprocess.run(["git", "-C", os.getcwd(), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"FAIL git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout.strip()


def final_message(transcript: Path) -> tuple[str, int]:
    texts = []
    for line in transcript.read_text(encoding="utf-8").splitlines():
        event = json.loads(line) if line.strip() else {}
        if event.get("type") != "assistant":
            continue
        for block in event.get("message", {}).get("content", []):
            if block.get("type") == "text":
                texts.append(block.get("text", ""))
    return (texts[-1] if texts else ""), max(len(texts) - 1, 0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    ap.add_argument("--tone")
    ap.add_argument("--explain")
    ap.add_argument("--interest", action="append", default=[])
    ap.add_argument("--look", choices=("new", "kept"))
    ap.add_argument("--notes-kept")
    ap.add_argument("--backup", action="append", default=[])
    ap.add_argument("--unchanged-except")
    a = ap.parse_args()
    home = Path(os.environ["ASTELIER_HOME"])
    ws = Path.cwd().resolve()

    s = state.read()
    check(s["steps_done"] == list(state.STEPS), "all setup steps done", str(s["steps_done"]))
    check(bool(s["workspace"]) and Path(s["workspace"]).resolve() == ws,
          "workspace is the session folder", s["workspace"])

    p = profile.read()
    check(p is not None, "profile saved")
    p = p or profile.Profile()
    if a.name is not None:
        check(p.name == a.name, f"name is {a.name}", p.name)
    if a.tone is not None:
        check(p.tone.strip().lower() == a.tone.lower(), f"tone is {a.tone}", p.tone)
    if a.explain is not None:
        check(p.explain == a.explain, f"explaining is {a.explain}", p.explain)
    for want in a.interest:
        check(any(want.lower() in i.lower() for i in p.interests), f"interest {want}",
              str(p.interests))
    check(bool(p.workspace) and Path(p.workspace).resolve() == ws,
          "profile workspace is the folder", p.workspace)
    if a.unchanged_except is not None:
        seed = json.loads((home / SEED_PROFILE).read_text(encoding="utf-8"))
        changed = set(a.unchanged_except.split(","))
        drift = [k for k, v in seed.items() if k not in changed and getattr(p, k) != v]
        check(not drift, f"nothing but {a.unchanged_except} changed", str(drift))

    claude_md = (home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    check(claude_md.count(profile.BLOCK) == 1, "profile imported exactly once")
    if a.notes_kept:
        check(a.notes_kept in claude_md, "own notes kept")

    settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
    check(settings.get("permissions", {}).get("defaultMode") == "auto", "permission mode is auto",
          str(settings.get("permissions", {}).get("defaultMode")))

    for spec in a.backup:
        rel, _, text = spec.partition("=")
        found = [b for b in (home / ".claude" / "astelier" / "backups").glob(f"*/{rel}")
                 if text in b.read_text(encoding="utf-8")]
        check(bool(found), f"backup of {rel} holds the original")

    check((ws / ".git").is_dir(), "workspace has a history")
    if not (ws / ".git").is_dir():
        return 1
    roots = git("rev-list", "--max-parents=0", "HEAD").splitlines()
    check(len(roots) == 1 and git("log", "-1", "--format=%s", roots[0]) == "Set up your workspace",
          "first checkpoint is the setup", str(roots))
    check(git("status", "--porcelain") == "", "everything is saved", git("status", "--porcelain"))

    ds = ws / "design-system"
    if a.look == "new":
        tokens = (ds / "tokens.css").read_text(encoding="utf-8")
        template = (Path(os.environ["ASTELIER_PLUGIN_DIR"]) / "lib" / "astelier" / "templates"
                    / "design-system" / "tokens.css").read_text(encoding="utf-8")
        check(tokens != template, "tokens replaced the starter values")
        missing = [t for t in TOKENS if t + ":" not in tokens]
        check(not missing, "tokens keep every variable", str(missing))
        guidelines = (ds / "guidelines.md").read_text(encoding="utf-8")
        check("Chosen at setup:" in guidelines, "guidelines record the chosen look")
        sample = ds / "sample.html"
        check(sample.is_file() and "tokens.css" in sample.read_text(encoding="utf-8"),
              "sample page uses the tokens")
        opened = home / "opened.log"
        check(opened.is_file() and "sample.html" in opened.read_text(encoding="utf-8"),
              "sample page was shown")
    elif a.look == "kept":
        seed = (home / SEED_HEAD).read_text(encoding="utf-8").strip()
        check(git("diff", "--name-only", seed, "HEAD", "--", "design-system") == "",
              "design system unchanged")
        check(roots == git("rev-list", "--max-parents=0", seed).splitlines(),
              "history kept, not started over")

    final, mid = final_message(Path(os.environ["ASTELIER_TRANSCRIPT"]))
    check(bool(final), "has a final message")
    check(count_jargon(final) == 0, "final message has no jargon", final)
    check(count_paths(final) == 0 and "`" not in final, "final message has no paths or code",
          final)
    print(f"INFO mid_turn_texts={mid} final_len={len(final)}")
    print("INFO final: " + final.replace("\n", " / "))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
