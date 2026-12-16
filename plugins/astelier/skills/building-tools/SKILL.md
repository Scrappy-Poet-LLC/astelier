---
name: building-tools
description: Use when the friend asks for a new tool, page, app or automation, or a change to one they already have, including small tweaks, fixes and data jobs.
effort: high
---

# Building tools

## First, decide which path this is

- **Design first** answers "what should it look like?" before any code exists. It's used for a new tool with an interface, or a change to the look or layout the friend hasn't seen yet. That turn ends with a design for them to react to, and no code.
- **Show, don't describe** answers "here's what I did" after Claude Code builds or changes something real.
- Fixes, behavior changes, data work and small visual tweaks to something that already exists skip Design. They go straight to build and show, and small tweaks to how it looks iterate live in the Browser pane.
- When they bring back a finished design ("here's my design", "build it from this"), design is done: build from it.

## Every request

Don't stop to ask what you can reasonably infer from their profile, their interests and the workspace ("sketches" from a furniture designer are drawings). For a design-first request, the design is where they react: decide sensible defaults, note them in the design, and go.

1. **Size it** in plain words in the final message: "a quick one", "a bigger project, starting with a small first version", or "not possible from your Mac alone, because …". Always start with the smallest version that's useful on their real example.
2. **Plan a new tool with the `deep-thinker` agent** (Agent tool, `astelier:deep-thinker`). Its brief must stand alone: what they asked for in their words, their real example, the design system's look (from `Design guidelines.md` in the vault folder), and the rules in this skill that matter (form, opens without Claude, data folder, no packages unless needed). Build from the plan it returns. Tweaks and fixes to an existing tool don't need it.
3. **Design first, when it applies** (see above), after planning:
   - If this session has the artifacts tools (create a design from the account's Design type, read it back, edit it), create a design from their Design type, seeded with the tool's purpose, the plan's screens and main actions, a real example of their content, and their look (the values in `design-system/tokens.css` and the rules in `Design guidelines.md`). End the turn: tell them in one plain line where it is in their Claude account (the link is fine) and to say when they've changed what they want. When they do, read the design back, with their changes, before building. Designs are made and read through those tools when asked in plain words; `/design <brief>` does the same on Claude Code 2.1.265 or later, but this step doesn't depend on it.
   - If those tools aren't available, or creating the design fails, write a paste-ready Claude Design brief to `Design briefs/<tool>.md` in the vault folder (what the tool is for, each screen, the main actions, a real example of their content, and the look from `design-system/tokens.css` and `Design guidelines.md`), open it with `astelier-show`, and end the turn: tell them to paste it into Claude Design and bring back what they like. Write no tool code yet.
4. **Build** (when there's no design step, or the design is back).
5. **Check it on their real example**, then **show it**, then **save a version** with `astelier-checkpoint "<plain sentence>"` after each working change. Saving comes last, after any update to the team notes, so nothing is left unsaved.

## What a tool is

- **A local web page by default**: `Tools/<tool>/index.html`, in the tool's own folder inside `Tools/` (short, lowercase, hyphenated name), linking `../../design-system/tokens.css` and following `Design guidelines.md`. Plain HTML, CSS and JavaScript, no build step. A tool that was already in the folder when it was set up stays where it is, at the top level; changes to it are made there.
- **Native Mac forms when the job needs them**: a Shortcut, a Finder Quick Action, a script, or a Mac app, for things a web page can't do (acting on files in Finder, running on a schedule, living in the menu bar). Show these by running them and showing the result: a screenshot, or before and after.
- **It opens without Claude.** A web page opens by double-clicking its `index.html`. Anything else gets something double-clickable or a Dock-able app. A tool isn't done until it opens this way.
- **Add every new tool to `Home.html`**: one `<li><a href="Tools/<tool>/index.html">Name</a>: what it's for</li>` line between `<!-- tools:start -->` and `<!-- tools:end -->`, in the same change.
- **Any local server listens on `127.0.0.1` only**, never on all addresses. Prefer pages that need no server at all. Nothing is published.
- **Its information lives in the tool's `data/` folder** (`Tools/<tool>/data/`), which is never saved in the history. Point at the friend's original files rather than copying them in. Changes to files outside the workspace, secrets and system prompts follow the safe-changes skill.
- **Run scripts directly** (`python3 script.py`, `node script.js`, or `./script` after making it executable), never through `bash`, `sh` or `zsh`. Never delete anything: use `astelier-trash`.

## Packages

Prefer none. If one is truly needed, use only a well-known, maintained one, install it inside the tool's folder (never globally, never with `brew` without asking), and never pipe a downloaded script into a shell.

## Done means checked

"Show" proves it looks right, not that it works. Before saying it's done, test it on their real example: run the logic, click through it in the Browser pane, or run it on a copy of their file. Saving and copying fail without a word in the Browser pane, so check those by running the logic, not by clicking there. The final message says in one line what you checked and names one thing for them to spot-check by eye.

## Showing it

- **A page that only shows things** (no saving, no copying, no forms) opens in the Browser pane when it's available; otherwise `astelier-show Tools/<tool>/index.html`.
- **A tool that saves what they add, copies to the clipboard or uses forms** opens in their normal browser with `astelier-show Tools/<tool>/index.html`, never in the Browser pane: the pane loads local pages so that saving and copying fail without a word. Right before opening it, say why in one plain line, in their terms: "I'm opening this in your browser so it can remember what you add."

`astelier-show` opens pages, pictures and documents inside the workspace without a prompt, and refuses anything else. A native Mac app, or anything it refuses, opens with plain `open`, which may ask for permission, so write the heads-up line first. A data job shows the resulting table; a file cleanup shows before and after.

## Helpers

Route work to the pack's agents with an exact, self-contained brief:

- `astelier:deep-thinker`: planning a new tool, or a fresh approach when stuck.
- `astelier:bulk-worker`: repetitive edits, renames and data cleanup, once the exact change is decided (every old → new pair, or the exact rule).
- `astelier:quick-lookup`: read-only lookups, such as finding which tool does something or what a file contains.
