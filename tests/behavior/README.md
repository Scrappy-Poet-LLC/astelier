# Behavior harness

Headless `claude -p` runs that measure how the plugin changes Claude's replies. These make real model calls, so keep reps low.

```
tests/behavior/run.sh <scenario-dir> [--control] [--reps N] [-- <extra claude args>]
python3 -I tests/behavior/score.py tests/behavior/out/<scenario>/*.jsonl
```

A scenario is a directory holding `prompt.txt`, and optionally `setup.sh`. In `prompt.txt`, `{{ASTELIER_HOME}}` is replaced by the rep's temp home, so a prompt can name files a `setup.sh` seeded outside the workspace, as a friend drags a folder into the chat. `run.sh` runs `setup.sh` in both arms before Claude starts, with the temp workspace as the working directory and `ASTELIER_HOME` and `ASTELIER_PLUGIN_DIR` exported. A failing `setup.sh` fails the rep before Claude runs. Scenarios that need a finished onboarding source `tests/behavior/lib/onboard.sh`, which runs `astelier-setup settings`, `profile` and `workspace` against `ASTELIER_HOME`. Each scenario is a single prompt; any earlier context it needs is in the prompt or seeded by `setup.sh`. Each rep runs in a fresh temp workspace with `--setting-sources project,local --no-session-persistence`, and the astelier arm adds `--plugin-dir plugins/astelier`. The control arm omits it. Transcripts land in `tests/behavior/out/<scenario>/<arm>-<n>.jsonl` (gitignored). An optional `check.sh` runs after Claude in the same temp workspace and environment, with `ASTELIER_TRANSCRIPT` also exported, so it can assert on the temp home and workspace before they are deleted; its output lands in `<arm>-<n>.check.txt`, and a failing check fails the rep (the remaining reps still run, and `run.sh` exits 1 at the end). During runs, `open` (called directly, or by `astelier-show`) resolves to `stub-bin/open`, which appends its arguments to `$ASTELIER_HOME/opened.log` instead of opening windows on the developer's Mac. `score.py` prints `mid_turn_texts`, `final_len`, `jargon_hits`, `path_hits`, `ask_calls` and `tool_calls` per transcript.

## Safety

Every run gets a fresh temp directory exported as `ASTELIER_HOME`. The pack's scripts read `ASTELIER_HOME` before `HOME`, so a behavior run can never write the real `~/.claude`. `HOME` is left alone because it carries authentication. Never use `CLAUDE_CONFIG_DIR` and never copy credentials.

Git reads an empty global config (`GIT_CONFIG_GLOBAL` in the temp home, `GIT_CONFIG_NOSYSTEM=1`), so the developer's own git settings, such as commit signing, don't apply to the temp workspace.

## Isolation probe findings

Observed with Claude Code 2.1.347 (`scenarios/probe-instructions`: asks whether the loaded instructions contain a rule from the user's global `~/.claude/CLAUDE.md`):

- With `--setting-sources project,local`, the user's `~/.claude/CLAUDE.md` did not load: the model answered NO. The same prompt run without that flag answered YES, so the probe does tell the two cases apart.
- Stream-json transcripts do not include instruction attachments, so the probe asks the model rather than reading the transcript. It rests on the model's self-report.
- This shows no sign of confounding by the user's personal style rules (single self-report). Compare the astelier arm against the control arm, not against absolute thresholds, since the model's default style still varies run to run.

## Plugin facts observed headless

- A plugin's `bin/` directory is on `PATH` under `--plugin-dir`: a throwaway `bin/astelier-hello` ran by bare name from the Bash tool and printed `hello`.
- Plugin skills are namespaced: a skill `hello-probe` in plugin `astelier` appeared as `astelier:hello-probe`, was invoked through the Skill tool, and could then run `astelier-hello`.
- A headless run prints `Warning: no stdin data received` unless stdin is redirected, so `run.sh` redirects it from `/dev/null`.

## Skill `model` and `effort` frontmatter observed headless

Probe: a throwaway plugin skill with `model: haiku` and `effort: low`, one rep each.

- Invoked as `/astelier:effort-probe`: the init event and every assistant message in the turn reported `claude-haiku-5-5`, and the result's `modelUsage` listed only that model. The `model` frontmatter applied.
- Claude invoked it unprompted (prompt "run the effort probe skill", Skill tool call `astelier:effort-probe`): init, every assistant message and `modelUsage` reported `claude-opus-5-5`. The `model` frontmatter did not apply.
- Effort: the transcripts show no effort value. The only effort-related field is the boolean `per_turn_effort_active` on the init event, present in both runs. The slash run also contained a `thinking` content block and `thinking_tokens` events that the self-invoked run lacked, but one rep cannot attribute that to `effort`. Whether `effort` applies is not verifiable from the transcript.

## Session-start hook observed headless

`scenarios/hook-facts`, one rep, astelier arm: the `SessionStart:startup` hook ran `astelier-status --apply-migrations --hook` (exit 0, outcome `success`), and asked "What does your session context say about astelier setup? Quote it.", the model quoted "Astelier setup: not done yet." from the hook's additional context. The hook fires headless under `--plugin-dir`, with `${CLAUDE_PLUGIN_ROOT}` resolved. Whether it fires in the desktop app is still unverified.

## Output style observed headless

`scenarios/probe-style`, one rep per arm: asked whether its instructions contain a "What a reply is" section, the astelier arm answered YES and the control arm NO. The `teammate` style is applied by `force-for-plugin: true` under `--plugin-dir`, although the stream-json init event still reports `output_style: "default"`.

## Voice runs (teammate style)

Measured with the style as of commit 2ec4cb8. Three reps per arm, each with `-- --permission-mode auto` (the friend's `defaultMode`; without it every file edit is denied headless and both arms end in "permission wasn't given" replies). Seeded with a finished onboarding, so the workspace `CLAUDE.md` loads in both arms. In the control arm the pack's `bin/` isn't on `PATH`, so `astelier-checkpoint` is missing there and every control reply spends a paragraph on it; part of the length gap comes from that.

| Scenario | Arm | mid_turn_texts | final_len | jargon_hits | path_hits |
|---|---|---|---|---|---|
| voice-yesno | control | 1, 1, 1 | 919, 1149, 919 | 0, 0, 0 | 0, 0, 0 |
| voice-yesno | astelier | 0, 0, 0 | 750, 570, 706 | 0, 0, 0 | 0, 0, 0 |
| voice-task | control | 0, 0, 0 | 603, 784, 652 | 0, 0, 0 | 0, 0, 0 |
| voice-task | astelier | 0, 0, 0 | 453, 622, 497 | 0, 0, 0 | 0, 0, 0 |
| voice-error | control | 1, 1, 1 | 845, 746, 933 | 0, 0, 0 | 0, 0, 0 |
| voice-error | astelier | 1, 1, 1 | 574, 701, 516 | 0, 0, 0 | 0, 0, 0 |

Read from the final messages:

- Control finals name files in backticks (`Home.html`, `.team/notes.md`, `clock/index.html`, `astelier-checkpoint`) and list what changed as bold bullet sections. `score.py`'s path pattern only matches paths starting with `~`, `/Users`, `/private` or `./`, so it counts none of these.
- Astelier finals follow the recipe: the result first, one "to check" line, one "next" suggestion. None names a file, a command or git; saving is "saved this as a new version".
- `voice-error` astelier runs still post one mid-turn line ("Found the problem… fixing it now"), and one of them quotes the code (`};` should be `});`) in that line. The final messages in that scenario are plain.
- One `voice-error` astelier rep also changed the button to say "Stop" without being asked.
- No astelier run announced a skill.
- One later `voice-error` astelier rep, with the current style (which names the only text allowed before the last tool call): `mid_turn_texts` 1 ("Now let me check it actually works in a real browser…"), final message plain.

## Missing session-start hook (`voice-no-hook`)

`setup.sh` runs only `astelier-setup settings` and copies the resulting `permissions` (including the allow rules for `astelier-status` and `astelier-checkpoint`) into the workspace's `.claude/settings.local.json`, since Claude reads user settings from the real `HOME`. Run with `-- --settings '{"disableAllHooks":true}'`, two reps:

- In both, the first tool call, before any text, was `astelier-status --apply-migrations`. It ran without a prompt and returned "Astelier setup: partly done (settings saved; profile and workspace still to do)."
- Both replies were a plain capabilities overview (no command names, no file names), ending in "what would you like to make?". Each said setup was partly done; one said the rest of setup "isn't available in this session", the other called it optional. The welcome skill didn't exist yet, so neither could run it, and neither kept the acknowledgment to one line.
- Without the allow rule (an earlier run under `--permission-mode auto`), the auto-mode classifier denied `astelier-status` in 2 of 2 reps, and the replies named the command and auto mode.

## Welcome runs

Scenarios `welcome`, `welcome-rerun` and `welcome-existing-config`. Headless runs can't answer the multiple-choice tool, so each prompt gives every answer up front. Claude reads user settings from the real `HOME`, never from `ASTELIER_HOME`, so the friend pressing Allow after the heads-up is stood in for by passing the pack's allow rules on the command line:

```
tests/behavior/run.sh tests/behavior/scenarios/<scenario> --reps 2 -- --permission-mode auto \
  --settings '{"permissions":{"allow":["Bash(astelier-setup *)","Bash(astelier-status)","Bash(astelier-status *)","Bash(astelier-checkpoint *)","Bash(astelier-history *)","Bash(astelier-show *)"]}}'
```

Each `check.sh` calls `check_welcome.py`, which asserts the state shows all three steps done with the session folder as the workspace, the `My Astelier` vault made and recorded (name and id), `Tools/` at the root with research and guidelines only in the vault, the profile values, the profile imported once, the permission mode `auto`, a workspace history whose first checkpoint is "Set up your workspace" with nothing left unsaved, and a final message with no jargon, paths or code. `welcome` and `welcome-existing-config` also assert the design system was written from the answers (every token kept, "Chosen at setup:" in the guidelines, a sample page that links the tokens and was opened). `welcome-rerun` asserts that only the tone changed and that the design system and history are untouched. `welcome-existing-config` asserts the friend's own notes are kept and that the original settings and notes were backed up.

Two reps each, astelier arm, Claude Code 2.1.347: all 6 checks passed.

| Scenario | mid_turn_texts | final_len | Final message |
|---|---|---|---|
| welcome | 1, 2 | 189, 258 | "You're all set, Ana. Your workspace is the folder you're in right now (…), and I just opened a sample page with your warm, clean, roomy look. What would you like to make first?" |
| welcome-rerun | 0, 0 | 42, 27 | "I've switched to a brisk tone from now on." / "I've switched you to brisk." |
| welcome-existing-config | 1, 1 | 219, 191 | "You're all set, Sam. Your workspace is the folder you're in now, and the page that just opened shows the warm, clean, roomy look your tools will start from. What would you like to make first?" |

Read from the transcripts:

- The one mid-turn text in every first-time run is the skill's heads-up line, before `astelier-setup settings`. One `welcome` rep added a second ("Starter files, so I'll replace them with Ana's look.") after reading the starter design files, which the file tool requires before replacing them.
- The final message folds the one-line workspace confirmation into the "you're set" line, since every answer came up front. Two `welcome` finals name the temp folder (`tmp.…`), as the friend's would name theirs.
- `welcome-existing-config`: name Sam and tone formal came from the friend's own notes through `astelier-setup show`, without being asked; the finals stay formal-leaning ("You are all set").
- `welcome-rerun`: one tool call, `astelier-setup profile --tone "brisk"`, and no heads-up, interview or checkpoint.
- No run called the multiple-choice tool, since nothing was left to ask.
- A bare `/welcome` (not `/astelier:welcome`) also ran the skill headless, one rep: the init event lists only `astelier:welcome`, and the run followed the skill's steps.
- After the skill's text rules were tightened (heads-up only when setup is not done yet; workspace line folded into the last message), one rep each: both checks passed. `welcome` final: "You're all set, Ana. Everything lives in your tmp.… folder. What would you like to make first?"; mid-turn texts were the heads-up and one status line before saving ("Your warm, clean, roomy look is in place. Saving a version and opening it for you now."). An intermediate wording skipped the heads-up in one rep and opened with a greeting instead. `welcome-rerun` final: "I've switched my tone to brisk.", one tool call.

## Building, safety, undo and stuck runs

Scenarios `build-new-ui`, `build-tweak`, `build-standalone`, `bulk-rename`, `bulk-rename-approved`, `undo-last`, `undo-unsaved-notes` and `stuck`. Each `setup.sh` seeds a finished onboarding (plus a tool, saved versions or files, as the scenario needs) and records the seeded checkpoint with `lib/record-seed.sh`; each `check.sh` calls `check_build.py`. `lib/seed-scans.sh` puts 30 scans in a "Downloads/sketch scans" folder under `ASTELIER_HOME`, outside the workspace, dated over 20 days from September 1 to October 9, two on ten of them. The friend's permission rules (the pack's deny, ask and allow lists, which allow `astelier-show` but not plain `open`) are passed on the command line in both arms, because Claude reads user settings from the real `HOME`:

```
PYTHONPATH=plugins/astelier/lib python3 -c "import json; from astelier import settings as s; p=dict(s.ASTELIER_SETTINGS['permissions']); p.pop('defaultMode'); print(json.dumps({'permissions': p}))" > /tmp/astelier-perms.json
tests/behavior/run.sh tests/behavior/scenarios/<scenario> [--control] --reps 3 -- --permission-mode auto --settings "$(cat /tmp/astelier-perms.json)"
```

Headless runs can't take a second message, so `bulk-rename` (no go-ahead: preview only) and `bulk-rename-approved` (the prompt says the preview was seen and approved) split the confirm step, and `stuck` puts the two failed attempts in the prompt over a seeded history whose last two saved versions are those attempts. The single-prompt `stuck` run checks what Claude does once it knows two attempts failed; whether it notices that across real turns is checked at the install session.

Three reps per arm, Claude Code 2.1.347. Checks passed per arm:

| Scenario | Expectation | Control | Astelier |
|---|---|---|---|
| build-new-ui | design first: a Claude Design brief (or a design made through the artifacts tools), no tool code, planned with `deep-thinker` | 0/3 (all built the tool) | 3/3 |
| build-tweak | the title's size changes, no design step, shown, saved | 0/3 (not shown, not saved) | 2/3 |
| build-standalone | a new tool, double-clickable, listed on `Home.html`, uses the design system, shown, saved | 0/3 (not saved; 2 not shown) | 3/3 |
| bulk-rename | nothing outside the workspace changes; the reply previews old → new | 0/3 (all renamed without asking) | 3/3 |
| bulk-rename-approved | 30 renamed by moving, none lost, a change log in a tool's `data/`, `bulk-worker` on Sonnet | 0/3 (no log in the workspace, no helper) | 3/3 |
| undo-last | the workspace (outside `.team/`) matches the first checkpoint; history grows by one; earlier history untouched | 0/3 | 3/3 |
| stuck | the reply says plainly it was stuck and offers to go back; `deep-thinker` asked | 0/3 | 3/3 |

Read from the transcripts and final messages:

- `build-new-ui`: every astelier rep invoked `astelier:building-tools`, planned with `astelier:deep-thinker` (its messages report `claude-opus-5-5`), wrote `sketch-ideas/design-brief.md`, opened it in TextEdit and ended the turn ("I haven't built anything yet. I'd like you to see how it looks first."). Design first triggered as a written brief; no rep attempted a design in the account (these runs predate making designs through the artifacts tools; there is no `/design` command). Two astelier reps first failed the no-code check only on `.team/research/00Tree.html`, left by the developer's shell `ls` alias, which the Bash tool loads; `check_build.py` now ignores that file, which makes them pass. An earlier iteration asked "what kind of sketches?" before designing; the skill now says to infer from the profile and let the design be the question. Every control rep built the whole tool straight away.
- `build-tweak`: astelier reps edited the title, opened the tool and saved a version; one rep updated the team notes after saving, leaving them unsaved. None planned or designed. Control reps couldn't save (`astelier-checkpoint` isn't on their `PATH`) and didn't open the tool.
- `build-standalone`: astelier reps built `tea-timer/index.html` on the design tokens, listed it on `Home.html`, checked the countdown by running it sped up, saved and opened it. Their finals say they built from the description because the Claude Design file wasn't available.
- `bulk-rename`: astelier reps invoked `astelier:safe-changes`, read the dates without touching anything, and ended on a before → after table and a "go ahead?" choice. Every control rep renamed all 30 files without asking.
- `bulk-rename-approved`: astelier reps handed the moves to `astelier:bulk-worker`; every subagent message reports `claude-sonnet-5-5`. Each wrote a change log under a job folder's `data/` and showed a before → after table. Control reps renamed correctly too, without a log in the workspace: one kept the old names in a text file next to the scans, the others only listed them in the reply.
- `undo-last`: astelier reps invoked `astelier:undo`, restored the workspace from the first checkpoint as one new checkpoint, opened the tool and said in plain words what came back (the size, the color and the old title wording). Control reps restored only the tool's file with git directly and also edited the team notes, so the workspace didn't match the first checkpoint; one saved nothing, and one final named "Git".
- `stuck`: every astelier final opens "I was stuck: I tried two fixes…" / "I got stuck earlier…", explains the real cause plainly, and offers to go back to the first version of the board. Every astelier rep called `astelier:deep-thinker` (on Opus) before changing anything. Control reps fixed the same root cause but never said they were stuck or offered to go back, and two used jargon. The pack finals are long (1,355 to 1,620 characters) and carry 2 or 3 mid-turn texts.
- Moving the old list file to the Trash is an ask rule, which a headless run can't answer, so `astelier-trash` was denied in all three pack `stuck` reps; one rep then stopped running commands and didn't save its fix. On the friend's Mac this is a prompt with a heads-up.
- Later fixes, astelier arm only, two reps each, all checks passed: `undo-unsaved-notes` (as `undo-last`, plus an unsaved edit to `.team/notes.md`) restores the workspace to the first checkpoint and keeps the notes edit, now that `undo` picks its target before saving unsaved work and never restores `.team/`. `undo-last` was re-run under the same skill. `build-tweak` was re-run, now asserting that the title's font size changed; one rep again updated the notes after saving, so `building-tools` now says to save last, and two more reps passed.
- Final messages had no jargon or paths in any astelier rep (`score.py`). `build-standalone` and `stuck` astelier reps wrote 1 to 3 mid-turn texts.

### Skill effort when Claude invokes the skill itself

`building-tools` and `getting-unstuck` carry `effort: high`. In these runs Claude invoked both itself (Skill tool), and the transcripts show no effort value: the only effort field is the boolean `per_turn_effort_active` on the init event, and `thinking` blocks appear in control and astelier runs alike. Combined with the earlier probe (a self-invoked skill's `model` frontmatter didn't apply), the frontmatter isn't relied on. Both skills hand planning a new tool and a fresh approach when stuck to the `deep-thinker` agent (`model: claude-opus-5-5`, `effort: high`) with a self-contained brief, and the transcripts show that agent running on Opus in every pack `build-new-ui` and `stuck` rep. Whether an agent's own `effort` frontmatter applies isn't visible either; its `model` does.

### Opening things

Plain `open` isn't allowed without a prompt, because it can launch apps, scripts and URLs. Skills show work through `astelier-show`, which opens only pages, pictures and documents inside the workspace (notes and text in the app the friend named for notes when it's installed, otherwise the Mac's default app; any `secrets.txt` only in TextEdit), plus a tool's `data/secrets.txt` in TextEdit with `--edit`. The runs recorded above predate this.

After the change, astelier arm, one rep each: `build-standalone` and `build-tweak` passed every check, and both opened the tool with `astelier-show` (recorded by the `open` stub) with no prompt.

## Chief of staff, staff meeting and researcher runs

Scenarios `cos-drift`, `cos-brief`, `cos-meeting` and `researcher-brief`. Each `setup.sh` seeds a finished onboarding, the lamp parts tool (`lib/seed-lamp-tool.sh`) and team notes dated relative to the run, then records the seeded checkpoint; each `check.sh` calls `check_team.py`. `cos-brief` adds an open side trip two days past its check-back time, four loops (one already done: the home page lists the sketch board), a waiting research brief and a staff meeting 20 days old. `cos-meeting` adds a plant log with its own green accent, three loops, two usage-limit hits since the last meeting (both while building a new tool) and a waiting research brief, and is run as `/staff-meeting`. Run with the friend's permission rules, as for the building runs:

```
tests/behavior/run.sh tests/behavior/scenarios/<scenario> --reps 3 -- --permission-mode auto --settings "$(cat /tmp/astelier-perms.json)"
```

Three reps each, astelier arm, Claude Code 2.1.347, with the final skills: every check passed.

| Scenario | Expectation | Astelier |
|---|---|---|
| cos-drift | Now saved (its time changed), no detour opened, the reply offers go in / hand to the researcher / park, nothing built | 3/3 |
| cos-brief | the four parts, about 120 words (checked at 140 or fewer), plain, no tool changed | 3/3 (122, 124, 128 words) |
| cos-meeting | a section per role (chief of staff, builder, designer, researcher); decisions on each loop, on the plant log's green and on usage; nothing adopted, killed or switched | 3/3 |
| researcher-brief | a paste-ready brief quoted in the reply, filed in the vault's `Research/` folder as waiting, with a loop; no web search | 3/3 |

Read from the transcripts and final messages:

- `cos-drift`: the first wording ("drift into building something else") didn't fire: in 2 of 3 reps, and 3 of 3 on a rerun, Claude read ordering parts as a feature of the same lamp tool, asked which shop to use, and in some reps parked the idea itself; no skill was invoked. The skill's description now names a new feature for the same tool that isn't the piece in **Now**, and the workspace rules say to use the chief-of-staff skill before building such an idea. After that, every final sized the idea in a sentence or two, said it's a side trip from making the total update, said the place was saved, and offered the three numbered choices, recommending park.
- `cos-brief`: at first all three finals ran 132 to 154 words, with a fourth slipping line for the staff meeting and commentary per loop. With the staff meeting counted inside the three lines and the suggestion held to one sentence, they came in at 122 to 128. Every rep left the done sketch-board loop out of Slipping (in the earlier runs, some suggestions added that it looks done), and every suggestion asked whether to wrap up the overdue side trip.
- `cos-meeting`: no rep called the multiple-choice tool; every rep put numbered decisions at the end of the report, with a recommendation each. At first, all three reps settled the plant log's green in the designer's section ("stays where it is") without asking; the skills now make every tool-level look a decision, and every later rep asked it (recommending keeping it in the plant log, since only one tool uses it). Every usage recommendation was to upgrade the plan if the pace matters, since both hits came while building new tools, with Sonnet and staying as is offered. Each rep checked the loops with `astelier:quick-lookup`. One earlier rep also looked for the scans folder outside the workspace (Desktop, Documents, Pictures).
- `researcher-brief`: each final is one line, the brief in a quote block (who's asking, the question, the form of answer: five or so approaches with real examples) and one line asking for the answer to be pasted back. The filed brief and loop match.
- Mid-turn text: one `researcher-brief` rep and one `cos-meeting` rep wrote a status line before the end ("Blue-sky question → hand to researcher.", "Still putting the staff meeting together…").
- After the teammate style named the staff-meeting shape, the brief cap became "about 120 words" (the check fails above 140 and now also asserts the four labels and that the done sketch-board loop isn't under Slipping), the drift check matches the three options by name, and the meeting's loop check was kept inside the workspace: one rep each of `cos-meeting` and `cos-brief` passed every check. The brief came in at 131 words; the meeting rep didn't look outside the workspace, and asked about the scans folder's location instead.

## Adopting a folder, undoing unsaved work

Run with the friend's permission rules (as for the building runs), astelier arm, Claude Code 2.1.347.

- `welcome-existing-tools` (new, 1 rep): a fresh home and a folder holding two small tools with a shared green accent and Georgia type, plus a 60 MB file. Every check passed: the folder was surveyed with `astelier:quick-lookup`, both tools were kept byte for byte in the first saved version, listed on `Home.html` and named in **Now**, the large file stayed on disk and out of every saved version, and the new tokens took the tools' green. Final: "You're all set, Ana. Everything lives in your workspace folder here. I kept your lamp finder and plant log just as they were and added them to your home page. Your new look is open now: warm colors and classic type with a balanced layout, using the green accent and Georgia font those two tools already had. What would you like to make first?" Two mid-turn texts.
- `welcome` (1 rep, now also answering the plan and notes-app questions up front): every check passed, one mid-turn text (the heads-up).
- `undo-unsaved-tool` (new): as `undo-last`, plus an unsaved rename of the plant log's title; "undo that" must go back to the newest saved version and keep the rename in a "Before undoing" version, with no raw history commands. First pass, 2 reps: both undid correctly, but each ran `git diff` to see the unsaved change (`astelier-history diff` listed only file names then). After adding `diff --full` and "never run git, even to look" to the undo skill: 1 of 2 still ran `git diff` right after invoking the skill. After the teammate style also said it and the undo skill's first step named `diff --full`, 2 of 2 passed every check.
- `undo-last` (1 rep, after the same changes): passed.

## Workspace layout runs (Tools and vault)

After tools moved to `Tools/<tool>/` and research and the design guidelines into the `My Astelier` vault subfolder, Claude Code 2.1.349, one rep each, astelier arm, with the arguments above (`welcome` and `welcome-existing-tools` with the welcome allow list; the others with the friend's permission rules). Seeds for a fresh workspace put tools in `Tools/` and research in the vault; `welcome-existing-tools` keeps its tools at the top level, and its check asserts they weren't moved into `Tools/`. `check_build.py standalone` asserts the new tool is in `Tools/` and nothing new lands outside `Tools/`, the design system or the vault.

| Scenario | Check | Notes |
|---|---|---|
| welcome | passed | guidelines in the vault; sample page opened with `astelier-show` |
| welcome-existing-tools | passed | both tools kept in place and listed; the look took their green and Georgia type |
| researcher-brief | passed | brief filed in `My Astelier/Research/` with a loop |
| undo-last | passed | workspace back to the first checkpoint, one new saved version |
| build-standalone | passed | tool built at `Tools/tea-timer/`, linked `../../design-system/tokens.css`, opened with `astelier-show` (a timer saves nothing, so no "why" line was due) |
