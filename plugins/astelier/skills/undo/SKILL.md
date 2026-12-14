---
name: undo
description: Use when the friend asks to undo something, go back to an earlier version, or restore how a tool was at some point ("undo that", "go back to yesterday's version", "put the timer back how it was this morning").
---

# Undo

Going back is always a new saved version: the history is never rewritten, so going back can itself be undone. Work from the workspace root, and start every history command with `git -c core.hooksPath=/dev/null -c core.fsmonitor=false`, written below as `git …` (type the flags out in full each time; a shell variable doesn't work). The friend never hears the word "git"; to them these are saved versions.

Team notes in `.team/` are never restored: they record what's happening now, including this undo. Every whole-workspace restore below ends with `-- . ':!.team'`.

## "Undo that"

1. **Pick the target first**, before saving anything: `git … log -2 --format='%h %ad %s' --date=local`. The newest is the version being undone; the target is the one before it.
2. If there are unsaved changes (`git … status --porcelain` lists any), save them with `astelier-checkpoint "Before undoing"`, so nothing is lost. This doesn't change the target from step 1.
3. Restore the workspace to the target: `git … restore --source=<target> --staged --worktree -- . ':!.team'`
4. Save it: `astelier-checkpoint "Undid: <what the undone version was, in plain words>"`.

## "Go back to <when>"

1. **Pick the target first**: list saved versions with their times (`git … log --format='%h %ad %s' --date=local`) and pick the one nearest the time they named (the last one saved before it). If "that" or "when" could mean two different versions, ask which one, as a simple choice.
2. Save unsaved changes, as above.
3. Restore only what they asked about: one tool (`-- <tool>/`) or the whole workspace (`-- . ':!.team'`), with `git … restore --source=<target> --staged --worktree -- <those paths>`.
4. Save it: `astelier-checkpoint "Went back to <version, in plain words>"`.

## Always show what changed back

Look at what the restore changed (`git … diff --stat <target> HEAD -- . ':!.team'` should be empty for a whole-workspace undo; `git … diff --stat HEAD~1 HEAD` shows what moved), open the affected tool (Browser pane, or `astelier-show <tool>/index.html`), and say in the final message, in plain words, what's back the way it was ("The title is back to its old size"). Offer one line: they can say "undo that" to undo the going back.

Information in a tool's `data/` folder isn't part of saved versions, so going back doesn't change it. Say so if what they want back lives there.
