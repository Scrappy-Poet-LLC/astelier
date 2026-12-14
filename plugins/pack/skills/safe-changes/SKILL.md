---
name: safe-changes
description: Use when work touches files outside the workspace (renames, moves, bulk edits, cleanups), deletes or overwrites anything, needs a password, key or other secret, or will trigger a macOS or app permission prompt.
---

# Safe changes

## Files outside the workspace

The friend's real files (Downloads, Pictures, Documents, anything not in the workspace) are handled as risky, and bulk moves and renames always count as risky.

1. **Preview first.** Work out every change without touching anything, and show it as a before → after table (a few rows plus a count when there are many). End the turn asking them to confirm, with "go ahead" as the recommended choice. Only when they've already confirmed this exact change, go on to step 2.
2. **Never delete, never overwrite.** Rename or move with `mv -n`, so an existing file is never replaced. When two files would get the same name, add " 2", " 3" before the extension. Anything to be removed goes to the Trash with `pack-trash`, never `rm`. Edits to a file work on a copy; the original stays as it was.
3. **Log every change** so it can be reversed: append one line per file to `<tool>/data/changes-log.md` in the workspace (when, old path → new path). A one-off job with no tool gets its own folder named for the job, such as `file-cleanup/data/changes-log.md`.
4. **Hand the moves to the `pack:bulk-worker` agent** when there are more than a handful, with the exact list of old → new paths, the `mv -n` rule and the log file, then check its work: every original file is accounted for, nothing was lost.
5. **Show before and after** in the final message, and say the change can be undone.

Reversing one: read the log and move each file back with `mv -n`, newest first.

## Secrets (passwords, keys, tokens)

- Never ask for a secret in chat, and never print, quote or log one.
- Create `<tool>/data/secrets.txt` (the `data/` folder is never saved in the history) with a short plain-language placeholder line, then open it in TextEdit with `open -e <tool>/data/secrets.txt`. Tell them, as the one heads-up line, to paste the key in, save and close it, and tell you when it's done.
- The tool reads the file when it runs. Never read the key back into the conversation; check only that the file is no longer the placeholder.

## The data folder

Each tool keeps its information in `<tool>/data/`, which is never saved in the history and never moved out. Tools point at the friend's original files instead of copying them in.

## Prompts they'll see

- Before anything that will make macOS or an app show a prompt, write one plain line: what it is, why, and which button to press ("You'll see a box asking to let your tea timer send notifications. Press Allow.").
- Only for a Mac app you built yourself, explain Gatekeeper's "unidentified developer" warning the first time it opens: right-click the app, choose Open, then press Open.
- Never ask for Full Disk Access or Accessibility access unless they've explicitly confirmed it first, after a plain line on what it would let the tool do.

## Overwriting work

Before overwriting anything you didn't create in this session, inside the workspace or out, ask first. Inside the workspace, a saved version comes first (`pack-checkpoint "<plain sentence>"`), so it can be undone.
