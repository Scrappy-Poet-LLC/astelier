---
name: welcome
description: Use when the pack's setup isn't done or is partial, or when the user asks to change their name, tone, explanation level, interests or setup.
---

# Welcome

A short, friendly setup conversation, not a form. It saves the person's choices, sets up their workspace in the current folder and gives them a personal look for every tool they'll build. Everything they see stays in everyday words: no file names, locations, commands or code, and never the word "git".

The pack's marketplace, used once below: `Scrappy-Poet-LLC/claude-starter-pack`.

## Rules

- **Their words come first.** Anything already answered in their message (`$ARGUMENTS`) or earlier in the conversation is not asked again. When they say to go with your recommendation, take the recommended answer.
- **Their existing choices win.** A name, tone, explanation level, interests or roles they already have (saved choices, or their own notes for Claude) are kept and offered as the recommended answer. Their own notes are never rewritten.
- **One question at a time**, as a simple choice with the recommended option first and marked "(recommended)". Use the multiple-choice question tool when it's available; otherwise ask in plain text with numbered options and wait for the answer. Open answers (name, interests) are asked in plain words.
- **No tour.** Don't explain what the pack does, what gets saved or where. Between questions, the heads-up in step 1 is the only text before the last message.
- **Run each helper on its own**, as a single command, and write files with the file tools rather than the shell, so nothing stops to ask for permission.
- **A change, not a redo.** When setup is already done and they ask to change something specific ("change my tone to brisk"), change only that, then confirm it in one plain line. Nothing else is asked, rewritten or saved.

## Steps

1. **Settings first.** Unless setup is already done, write the line below, then run `pack-setup settings --marketplace Scrappy-Poet-LLC/claude-starter-pack` before anything else, so the later steps run without interruptions:
   > "Quick heads-up: you'll be asked to let me set things up. Press Allow."
   If it says the existing settings couldn't be read, stop and tell them in one line that the person who set up their Mac needs to take a look; nothing was changed.
2. **What's already there.** Run `pack-setup show`. It lists their saved choices, flags a folder iCloud may sync, and prints their own notes for Claude (for example "Call me Sam. Be formal." means the name is Sam and the tone is formal). If the workspace's `design-system/guidelines.md` has a "Chosen at setup:" line, their look is already chosen.
3. **Interview**, skipping anything already answered or kept:
   1. Their name: "What should I call you?"
   2. Tone: casual / warm and polished / brisk. An existing tone that isn't one of these is offered first.
   3. How much to explain: just do it (`just-do-it`) / a little (`a-little`) / teach me as we go (`teach-me`). Recommended: a little.
   4. What they're into: an open answer, kept as a short list.
   5. The workspace is the current folder; say so in one line, naming the folder. If `pack-setup show` flagged iCloud, say plainly that iCloud can mix up or remove files in a folder it syncs, so a folder outside Desktop and Documents is safer, and offer two choices: stop here so they can open a different folder and come back (recommended), or keep this one. If they stop, end there.
   6. Their look, unless it's already chosen: a color mood (warm / cool / calm neutral / bold), a type feel (clean / classic / friendly) and a density (roomy / balanced / compact). Recommended: warm, clean, balanced.
4. **Save their choices**: `pack-setup profile --name "<name>" --tone "<tone>" --explain <level> --interest "<one>" --interest "<two>" --workspace "$PWD"`. On a change, pass only the flags that changed; omitted ones keep what's saved.
5. **Workspace**: `pack-setup workspace "$PWD"`. It never replaces anything already there.
6. **Their look**: write `design-system/tokens.css`, `design-system/guidelines.md` and `design-system/sample.html` in the workspace from their three answers, exactly as [design-system.md](design-system.md) describes. They replace the starter files. Skip this when the look was already chosen and they didn't ask to change it.
7. **Save a version**: `pack-checkpoint "Set up your workspace"`.
8. **Show the look**: open the sample page in the Browser pane when it's available; otherwise `open design-system/sample.html`.
9. **Finish** with one plain line that they're set up, plus an invitation to ask for their first thing. For example: "You're all set, Ana. What would you like to make first?" Nothing else.

When a helper prints a problem, tell them in one plain line what didn't work and what happens next; don't repeat its wording or name it.
