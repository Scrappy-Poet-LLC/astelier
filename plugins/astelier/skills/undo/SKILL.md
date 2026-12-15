---
name: undo
description: Use when the friend asks to undo something, go back to an earlier version, or restore how a tool was at some point ("undo that", "go back to yesterday's version", "put the timer back how it was this morning").
---

# Undo

Going back is always a new saved version: the history is never rewritten, so going back can itself be undone. Read, compare and restore saved versions only with `astelier-history` (each subcommand run as its own command); never run `git`, not even to look. The friend never hears the word "git"; to them these are saved versions.

- `astelier-history status`: whether anything is unsaved, outside the team notes and research and in them.
- `astelier-history log [--count N] [--since <when>]`: saved versions, newest first, one per line: version, day, date, time, label.
- `astelier-history restore <version> [--tool <folder>]`: puts the files back as they were at that version, the whole workspace or one tool's folder. It never touches the team notes in `.team/` (they record what's happening now, including this undo) or the `Research/` folder (going back never rolls back their research), and refuses while anything outside them is unsaved.
- `astelier-history diff <version> [--full]`: which files differ between that version and now, outside the team notes and research; `--full` adds the changed lines. `astelier-history diff <newest version> --full` shows what the unsaved changes are.

## "Undo that"

"That" is the most recent change, saved or not.

1. **Pick the target first**, before saving anything. Start with `astelier-history status` and `astelier-history log --count 2` (to see what an unsaved change is, `astelier-history diff <newest version> --full`, never `git diff`).
   - **Unsaved changes outside the team notes and research:** "that" is those changes, so the target is the newest saved version (the first line of the log).
   - **Nothing unsaved outside the team notes and research:** "that" is the newest saved version, so the target is the one before it (the second line).
   - **Nothing unsaved and only one saved version** (the first setup): there's nothing earlier to go back to. Say so plainly in one line, and change nothing.
2. If anything is unsaved (outside the team notes and research, or in them), save it with `astelier-checkpoint "Before undoing"`, so nothing is lost. This doesn't change the target from step 1.
3. Restore the workspace: `astelier-history restore <target>`.
4. Save it: `astelier-checkpoint "Undid: <what was undone, in plain words>"`.

## "Go back to <when>"

1. **Pick the target first**: list saved versions with `astelier-history log` (add `--since <when>` or a larger `--count` to reach further back) and pick the one nearest the time they named (the last one saved before it). If "when" could mean two different versions, ask which one, as a simple choice.
2. Save unsaved changes, as above.
3. Restore only what they asked about: one tool (`astelier-history restore <target> --tool <tool folder>`) or the whole workspace (`astelier-history restore <target>`).
4. Save it: `astelier-checkpoint "Went back to <version, in plain words>"`.

## Always show what changed back

Check the restore: `astelier-history diff <target>` lists nothing for a whole-workspace restore (for one tool, nothing under that tool's folder), and `astelier-history diff <the version before the restore>` shows what moved. Open the affected tool (Browser pane, or `astelier-show <tool>/index.html`), and say in the final message, in plain words, what's back the way it was ("The title is back to its old size"). When unsaved changes were undone, add that they're kept in a saved version in case they want them back. Offer one line: they can say "undo that" to undo the going back.

Information in a tool's `data/` folder isn't part of saved versions, so going back doesn't change it. Say so if what they want back lives there.
