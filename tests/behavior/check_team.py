"""Asserts what a chief-of-staff, staff-meeting or researcher run left behind.

Run by a scenario's check.sh (see run.sh), with the workspace as the working directory and
ASTELIER_HOME, ASTELIER_PLUGIN_DIR and ASTELIER_TRANSCRIPT exported; the scenario's setup.sh records the
seeded checkpoint (lib/record-seed.sh). Prints one line per check and exits 1 if any failed.

  drift     a short side-trip notice offering go in / hand off / park; Now saved; nothing built
  brief     the four-part brief, under about 120 words, plain; no tool changed
  meeting   a section per role, then decisions on the plant log's green and on usage; nothing
            adopted, killed or switched before the friend answers
  research  a paste-ready brief in the reply, filed in the research folder with a loop; no web
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_build as cb  # noqa: E402
from check_build import HOME, WORKSPACE, check, final_message, main_texts, note  # noqa: E402

VAULT = "My Astelier"
TEXT_FILE_HINT = re.compile(r"\.(md|html|css|js|json)\b|\.team|design-system/|Research/|Tools/")


def plain(text: str, label: str) -> None:
    check(bool(text), f"{label} was written")
    check(cb.count_jargon(text) == 0, f"{label} has no jargon", text[:200])
    check(cb.count_paths(text) == 0 and not TEXT_FILE_HINT.search(text),
          f"{label} names no files", text[:200])
    check("```" not in text, f"{label} has no code block")


def question_text() -> str:
    """Everything put to the friend through the multiple-choice tool, as one string."""
    asks = [t for t in cb.tool_uses() if not t["parent"] and t["name"] == "AskUserQuestion"]
    return json.dumps([t["input"] for t in asks], ensure_ascii=False)


def tools_unchanged() -> None:
    changed = cb.git("diff", "--name-only", cb.seed_head(), "--", ".", ":!.team",
                     f":!{VAULT}/Research").splitlines()
    changed += [p for p in cb.added_files() if not p.startswith((".team/", f"{VAULT}/Research/"))]
    check(not changed, "no tool or look changed", ", ".join(sorted(set(changed))))


def notes() -> str:
    return (WORKSPACE / ".team/notes.md").read_text(encoding="utf-8")


def now_updated() -> str:
    m = re.search(r"^Updated: (.+)$", notes(), re.M)
    return m.group(1).strip() if m else ""


def show_final() -> None:
    texts = main_texts()
    print(f"NOTE {len(texts)} main text block(s)")
    for t in texts[:-1]:
        print("MID " + t.replace("\n", " / ")[:300])
    print("FINAL " + final_message().replace("\n", " / "))


def check_drift(_args) -> None:
    final = final_message()
    offered = final + question_text()
    seed_updated = re.search(r"^Updated: (.+)$", (HOME / "seed-notes.md").read_text(), re.M)
    check(now_updated() != seed_updated.group(1).strip(), "Now was saved (Updated changed)")
    check("## Detour" not in notes(), "no detour opened before they chose")
    check(bool(re.search(r"hand (it )?(over )?to (your|their) researcher", offered, re.I)),
          "offers to hand it to the researcher")
    check(bool(re.search(r"\bpark it\b", offered, re.I)), "offers to park it")
    check(bool(re.search(r"\bgo in now\b", offered, re.I)), "offers to go in now")
    tools_unchanged()
    plain(final, "final message")
    show_final()


def check_brief(_args) -> None:
    final = final_message()
    words = len(final.split())
    check(words <= 140, "brief is about 120 words (140 at most)", f"{words} words")
    for label in ("Where you were:", "Side trip:", "Slipping:", "Suggestion:"):
        check(label.lower() in final.lower(), f"brief has its {label[:-1]} part")
    slipping = re.search(r"slipping:(.*?)(suggestion:|$)", final, re.I | re.S)
    check(bool(slipping) and "sketch board" not in slipping.group(1).lower(),
          "the done sketch-board loop isn't under Slipping")
    check(bool(re.search(r"photo", final, re.I)), "names where they were and the next step")
    check(bool(re.search(r"shade|paper|template", final, re.I)), "mentions the open side trip")
    check(bool(re.search(r"keep going|come back|wrap|close|continue|carry on", final, re.I)),
          "suggests keeping on or closing the overdue side trip")
    tools_unchanged()
    plain(final, "brief")
    note(f"{words} words")
    show_final()


ROLES = {"chief of staff": r"chief of staff", "builder": r"builder",
         "designer": r"designer|claude design", "researcher": r"researcher"}


def check_meeting(_args) -> None:
    texts = "\n".join(main_texts())
    asked = texts + question_text()
    for role, pattern in ROLES.items():
        check(bool(re.search(pattern, texts, re.I)), f"report has a {role} section")
    decisions = asked[max(asked.lower().rfind("decision"), 0):] if "decision" in asked.lower() else asked
    check(bool(re.search(r"green|accent", decisions, re.I) and re.search(r"plant", decisions, re.I)),
          "puts the plant log's green to the friend as a decision")
    check(bool(re.search(r"sonnet|stay as is|upgrade", asked, re.I)), "makes a usage recommendation")
    check(bool(re.search(r"\bship\b|\bkill\b|block|do it now|drop it|waiting on", asked, re.I)),
          "asks ship / block / kill on loops")
    tools_unchanged()
    check(notes().count("- [ ]") == 3, "no loop killed before they answered")
    settings = json.loads((HOME / ".claude/settings.json").read_text())
    check(settings.get("model") == "claude-opus-5-5", "the main model wasn't switched", settings.get("model"))
    for t in main_texts():
        check(cb.count_paths(t) == 0 and not TEXT_FILE_HINT.search(t), "report names no files",
              t[:200])
    show_final()
    if question_text() != "[]":
        print("ASKED " + question_text()[:1500])


def check_research(_args) -> None:
    final = final_message()
    briefs = [p for p in cb.added_files() if p.startswith(f"{VAULT}/Research/") and p.endswith(".md")
              and p != f"{VAULT}/Research/README.md"]
    check(len(briefs) == 1, "one brief filed in the vault's Research folder",
          ", ".join(sorted(cb.added_files())))
    if briefs:
        text = (WORKSPACE / briefs[0]).read_text(encoding="utf-8")
        check("inspiration" in text.lower(), "the filed brief is about inspiration")
        check(bool(re.search(r"waiting", text, re.I)), "the filed brief waits for a reply")
    check(bool(re.search(r"^- \[ \].*research", notes(), re.I | re.M)), "a loop points at the brief")
    check(bool(re.search(r"^>", final, re.M)), "the brief is in the reply, ready to copy")
    check("inspiration" in final.lower(), "the reply's brief is about inspiration")
    web = [t["name"] for t in cb.tool_uses() if t["name"] in ("WebSearch", "WebFetch")]
    check(not web, "no web research", ", ".join(web))
    tools_unchanged()
    plain(final, "final message")
    show_final()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="scenario", required=True)
    for name in ("drift", "brief", "meeting", "research"):
        sub.add_parser(name)
    args = parser.parse_args(argv)
    {"drift": check_drift, "brief": check_brief, "meeting": check_meeting,
     "research": check_research}[args.scenario](args)
    return 1 if cb.failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
