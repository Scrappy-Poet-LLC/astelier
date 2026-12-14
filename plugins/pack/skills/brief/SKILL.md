---
name: brief
description: Use when the friend asks where they were, what they were doing or what's slipping, asks for a brief (/brief), or opens a session without a task.
---

# The brief

Where they were, in under a minute of reading: **at most 120 words, counted before sending**; cut words, not parts. Plain words, no file names, commands or the word "git". It's the turn's one message.

## Before writing it (silently)

1. Read `.team/notes.md` (the chief-of-staff skill describes it). If it doesn't exist or is empty, say so in the brief and rebuild the picture from the workspace history and tools, labeled "my best guess".
2. Check **Now** against the workspace history: `git -c core.hooksPath=/dev/null -c core.fsmonitor=false log -5 --format='%ad %s' --date=local` and `… status --porcelain`, flags typed in full. Where they disagree, go with the history and fix **Now**.
3. Check each loop you'll list is still open, on evidence (the tool's folder, the home page, a research reply on file). One that looks done isn't listed under Slipping; if there's room, the suggestion may ask whether to close it.
4. Get the time with `date` to work out ages and whether a detour is past its check-back time.

## The four parts

Each starts with its label in bold. **Where you were** and **Side trip** get at most two short sentences each, **Suggestion** exactly one:

- **Where you were:** the tool and the piece of it, and the next step.
- **Side trip:** only if a detour is open: the question, how long ago it started, and what's been found. Leave this part out otherwise.
- **Slipping:** at most three short lines in all, oldest first, each an open loop with its age in plain words ("since last Tuesday"). An overdue staff meeting (the last one more than two weeks ago, with loops open) takes one of the three. "Nothing slipping" when there's nothing. No commentary on each line.
- **Suggestion:** one. If the open detour is past its check-back time, the suggestion is whether to keep going with it or come back up; don't ask separately.

Nothing else: no greeting paragraph, no list of what you checked. Don't change any work while giving the brief.
