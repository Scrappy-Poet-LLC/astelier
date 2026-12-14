---
name: undo
description: Use when the friend asks to undo something, go back to an earlier version, or restore how a tool was at some point ("undo that", "go back to yesterday's version", "put the timer back how it was this morning").
---

# Undo

Going back is always a new saved version: the history is never rewritten, so going back can itself be undone. Work from the workspace root, and start every history command with `git -c core.hooksPath=/dev/null -c core.fsmonitor=false`, written below as `git …` (type the flags out in full each time; a shell variable doesn't work). The friend never hears the word "git"; to them these are saved versions.

## "Undo that"

1. If there are unsaved changes (`git … status --porcelain` lists any), save them first with `pack-checkpoint "Before undoing"`, so nothing is lost.
2. Find the last saved version and the one before it: `git … log -2 --format='%h %ad %s' --date=local`.
3. Restore the whole workspace to the one before: `git … restore --source=<earlier> --staged --worktree -- .`
4. Save it: `pack-checkpoint "Undid: <what the undone version was, in plain words>"`.

## "Go back to <when>"

1. Save unsaved changes first, as above.
2. List saved versions with their times: `git … log --format='%h %ad %s' --date=local`. Pick the one nearest the time they named (the last one saved before it). If "that" or "when" could mean two different versions, ask which one, as a simple choice.
3. Restore only what they asked about: one tool (`-- <tool>/`) or the whole workspace (`-- .`): `git … restore --source=<version> --staged --worktree -- <tool>/`
4. Save it: `pack-checkpoint "Went back to <version, in plain words>"`.

## Always show what changed back

Look at what the restore changed (`git … diff --stat HEAD~1 HEAD`), open the affected tool, and say in the final message, in plain words, what's back the way it was ("The title is back to its old size"). Offer one line: they can say "undo that" to undo the going back.

Information in a tool's `data/` folder isn't part of saved versions, so going back doesn't change it. Say so if what they want back lives there.
