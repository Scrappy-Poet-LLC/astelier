---
name: undo
description: Use when the friend asks to undo something, go back to an earlier version, or restore how a tool was at some point ("undo that", "go back to yesterday's version", "put the timer back how it was this morning").
---

# Undo

Going back is always a new saved version: the history is never rewritten, so going back can itself be undone. Read, compare and restore saved versions only with `astelier-history` (each subcommand run as its own command); never run `git`, not even to look. The friend never hears the word "git"; to them these are saved versions.

- `astelier-history status`: whether anything is unsaved, outside the team notes and vault and in them.
- `astelier-history log [--count N] [--since <when>]`: saved versions, newest first, one per line: version, day, date, time, label.
- `astelier-history restore <version> [--tool <folder>]`: puts the files back as they were at that version, the whole workspace or one tool's folder (`Tools/<tool>`, or `<tool>` for a tool that was already at the top level when the folder was set up). It never touches the team notes in `.team/` (they record what's happening now, including this undo) or the vault folder (`My Astelier`, under whatever name it has now: going back never rolls back their research or design guidelines), and refuses while anything outside them is unsaved.
- `astelier-history diff <version> [--full]`: which files differ between that version and now, outside the team notes and vault; `--full` adds the changed lines. `astelier-history diff <newest version> --full` shows what the unsaved changes are.

## "Undo that"

"That" is the most recent change, saved or not.

1. **Pick the target first**, before saving anything. Start with `astelier-history status` and `astelier-history log --count 2` (to see what an unsaved change is, `astelier-history diff <newest version> --full`, never `git diff`).
   - **Unsaved changes outside the team notes and vault:** "that" is those changes, so the target is the newest saved version (the first line of the log).
   - **Nothing unsaved outside the team notes and vault:** "that" is the newest saved version, so the target is the one before it (the second line).
   - **Nothing unsaved and only one saved version** (the first setup): there's nothing earlier to go back to. Say so plainly in one line, and change nothing.
2. If anything is unsaved (outside the team notes and vault, or in them), save it with `astelier-checkpoint "Before undoing"`, so nothing is lost. This doesn't change the target from step 1.
3. Restore the workspace: `astelier-history restore <target>`.
4. Save it: `astelier-checkpoint "Undid: <what was undone, in plain words>"`.

## "Go back to <when>"

1. **Pick the target first**: list saved versions with `astelier-history log` (add `--since <when>` or a larger `--count` to reach further back) and pick the one nearest the time they named (the last one saved before it). If "when" could mean two different versions, ask which one, as a simple choice.
2. Save unsaved changes, as above.
3. Restore only what they asked about: one tool (`astelier-history restore <target> --tool Tools/<tool>`, or `--tool <tool>` for a tool at the top level) or the whole workspace (`astelier-history restore <target>`).
4. Save it: `astelier-checkpoint "Went back to <version, in plain words>"`.

## Always show what changed back

Check the restore: `astelier-history diff <target>` lists nothing for a whole-workspace restore (for one tool, nothing under that tool's folder), and `astelier-history diff <the version before the restore>` shows what moved. Open the affected tool where it opens (the building-tools skill's "Showing it"), and say in the final message, in plain words, what's back the way it was ("The title is back to its old size"). When unsaved changes were undone, add that they're kept in a saved version in case they want them back. Offer one line: they can say "undo that" to undo the going back.

Information in a tool's `data/` folder isn't part of saved versions, so going back doesn't change it. Say so if what they want back lives there. The same goes for the vault folder: going back to an earlier look puts back its values, but not the design guidelines; if the guidelines' "Chosen at setup:" or "Adopted" lines no longer match, update them in the same change.
