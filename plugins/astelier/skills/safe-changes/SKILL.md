---
name: safe-changes
description: Use when work touches files outside the workspace (renames, moves, bulk edits, cleanups), deletes or overwrites anything, needs a password, key or other secret, or will trigger a macOS or app permission prompt.
---

# Safe changes

## Files outside the workspace

The friend's real files (Downloads, Pictures, Documents, anything not in the workspace) are handled as risky, and bulk moves and renames always count as risky.

1. **Preview first.** Work out every change without touching anything, and show it as a before → after table (a few rows plus a count when there are many). End the turn asking them to confirm, with "go ahead" as the recommended choice. Only when they've already confirmed this exact change, go on to step 2.
2. **Never delete, never overwrite.** Rename or move with `mv -n`, so an existing file is never replaced. When two files would get the same name, add " 2", " 3" before the extension. Anything to be removed goes to the Trash with `astelier-trash`, never `rm`. Edits to a file work on a copy; the original stays as it was.
3. **Log every change** so it can be reversed: append one line per file to the tool's `data/changes-log.md` in the workspace (`Tools/<tool>/data/changes-log.md`; when, old path → new path). A one-off job with no tool gets its own folder named for the job, such as `Tools/file-cleanup/data/changes-log.md`.
4. **Hand the moves to the `astelier:bulk-worker` agent** when there are more than a handful, with the exact list of old → new paths, the `mv -n` rule and the log file, then check its work: every original file is accounted for, nothing was lost.
5. **Show before and after** in the final message, and say the change can be undone.

Reversing one: read the log and move each file back with `mv -n`, newest first.

## Secrets (passwords, keys, tokens)

- Never ask for a secret in chat, and never print, quote or log one.
- Create `Tools/<tool>/data/secrets.txt` (the `data/` folder is never saved in the history) holding exactly this one line: `Paste your key here, replacing this line, then save and close.` Open it in TextEdit with `astelier-show --edit Tools/<tool>/data/secrets.txt`. For a tool that was already at the top level when the folder was set up, it's `<tool>/data/secrets.txt`. Any file named `secrets.txt` opens only in TextEdit, never their notes app: a notes app such as Obsidian may sync its files, and keys must stay on the Mac. Tell them, as the one heads-up line, to paste the key in, save and close it, and tell you when it's done.
- The tool reads the file when it runs. **Never Read, `cat`, `grep` with output, or otherwise print `secrets.txt`.** To check it was filled in, use exit codes only: `test -s Tools/<tool>/data/secrets.txt && ! grep -qxF 'Paste your key here, replacing this line, then save and close.' Tools/<tool>/data/secrets.txt` succeeds once the placeholder has been replaced.

## The data folder

Each tool keeps its information in its `data/` folder (`Tools/<tool>/data/`), which is never saved in the history and never moved out. Tools point at the friend's original files instead of copying them in.

## Prompts they'll see

- Before anything that will make macOS or an app show a prompt, write one plain line: what it is, why, and which button to press ("You'll see a box asking to let your tea timer send notifications. Press Allow.").
- Only for a Mac app you built yourself, explain the "can't be opened" warning if macOS shows it the first time the app opens (Gatekeeper): press Done, then open System Settings › Privacy & Security, scroll down, press Open Anyway next to the app's name, and confirm. This is needed once per app.
- Never ask for Full Disk Access or Accessibility access unless they've explicitly confirmed it first, after a plain line on what it would let the tool do.

## Overwriting work

Before overwriting anything you didn't create in this session, inside the workspace or out, ask first. Inside the workspace, a saved version comes first (`astelier-checkpoint "<plain sentence>"`), so it can be undone.
