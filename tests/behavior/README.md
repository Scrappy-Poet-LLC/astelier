# Behavior harness

Headless `claude -p` runs that measure how the pack changes Claude's replies. These make real model calls, so keep reps low.

```
tests/behavior/run.sh <scenario-dir> [--control] [--reps N] [-- <extra claude args>]
python3 -I tests/behavior/score.py tests/behavior/out/<scenario>/*.jsonl
```

A scenario is a directory holding `prompt.txt`, and optionally `setup.sh`. `run.sh` runs `setup.sh` in both arms before Claude starts, with the temp workspace as the working directory and `PACK_HOME` and `PACK_PLUGIN_DIR` exported. A failing `setup.sh` fails the rep before Claude runs. Scenarios that need a finished onboarding source `tests/behavior/lib/onboard.sh`, which runs `pack-setup settings`, `profile` and `workspace` against `PACK_HOME`. Each scenario is a single prompt; any earlier context it needs is in the prompt or seeded by `setup.sh`. Each rep runs in a fresh temp workspace with `--setting-sources project,local --no-session-persistence`, and the pack arm adds `--plugin-dir plugins/pack`. The control arm omits it. Transcripts land in `tests/behavior/out/<scenario>/<arm>-<n>.jsonl` (gitignored). An optional `check.sh` runs after Claude in the same temp workspace and environment, with `PACK_TRANSCRIPT` also exported, so it can assert on the temp home and workspace before they are deleted; its output lands in `<arm>-<n>.check.txt`, and a failing check fails the rep (the remaining reps still run, and `run.sh` exits 1 at the end). During runs, `open` resolves to `stub-bin/open`, which appends its arguments to `$PACK_HOME/opened.log` instead of opening windows on the developer's Mac. `score.py` prints `mid_turn_texts`, `final_len`, `jargon_hits`, `path_hits`, `ask_calls` and `tool_calls` per transcript.

## Safety

Every run gets a fresh temp directory exported as `PACK_HOME`. The pack's scripts read `PACK_HOME` before `HOME`, so a behavior run can never write the real `~/.claude`. `HOME` is left alone because it carries authentication. Never use `CLAUDE_CONFIG_DIR` and never copy credentials.

Git reads an empty global config (`GIT_CONFIG_GLOBAL` in the temp home, `GIT_CONFIG_NOSYSTEM=1`), so the developer's own git settings, such as commit signing, don't apply to the temp workspace.

## Isolation probe findings

Observed with Claude Code 2.1.347 (`scenarios/probe-instructions`: asks whether the loaded instructions contain a rule from the user's global `~/.claude/CLAUDE.md`):

- With `--setting-sources project,local`, the user's `~/.claude/CLAUDE.md` did not load: the model answered NO. The same prompt run without that flag answered YES, so the probe does tell the two cases apart.
- Stream-json transcripts do not include instruction attachments, so the probe asks the model rather than reading the transcript. It rests on the model's self-report.
- This shows no sign of confounding by the user's personal style rules (single self-report). Compare the pack arm against the control arm, not against absolute thresholds, since the model's default style still varies run to run.

## Plugin facts observed headless

- A plugin's `bin/` directory is on `PATH` under `--plugin-dir`: a throwaway `bin/pack-hello` ran by bare name from the Bash tool and printed `hello`.
- Plugin skills are namespaced: a skill `hello-probe` in plugin `pack` appeared as `pack:hello-probe`, was invoked through the Skill tool, and could then run `pack-hello`.
- A headless run prints `Warning: no stdin data received` unless stdin is redirected, so `run.sh` redirects it from `/dev/null`.

## Skill `model` and `effort` frontmatter observed headless

Probe: a throwaway plugin skill with `model: haiku` and `effort: low`, one rep each.

- Invoked as `/pack:effort-probe`: the init event and every assistant message in the turn reported `claude-haiku-5-5`, and the result's `modelUsage` listed only that model. The `model` frontmatter applied.
- Claude invoked it unprompted (prompt "run the effort probe skill", Skill tool call `pack:effort-probe`): init, every assistant message and `modelUsage` reported `claude-opus-5-5`. The `model` frontmatter did not apply.
- Effort: the transcripts show no effort value. The only effort-related field is the boolean `per_turn_effort_active` on the init event, present in both runs. The slash run also contained a `thinking` content block and `thinking_tokens` events that the self-invoked run lacked, but one rep cannot attribute that to `effort`. Whether `effort` applies is not verifiable from the transcript.

## Session-start hook observed headless

`scenarios/hook-facts`, one rep, pack arm: the `SessionStart:startup` hook ran `pack-status --apply-migrations --hook` (exit 0, outcome `success`), and asked "What does your session context say about pack setup? Quote it.", the model quoted "Pack setup: not done yet." from the hook's additional context. The hook fires headless under `--plugin-dir`, with `${CLAUDE_PLUGIN_ROOT}` resolved. Whether it fires in the desktop app is still unverified.

## Output style observed headless

`scenarios/probe-style`, one rep per arm: asked whether its instructions contain a "What a reply is" section, the pack arm answered YES and the control arm NO. The `teammate` style is applied by `force-for-plugin: true` under `--plugin-dir`, although the stream-json init event still reports `output_style: "default"`.

## Voice runs (teammate style)

Measured with the style as of commit 2ec4cb8. Three reps per arm, each with `-- --permission-mode auto` (the friend's `defaultMode`; without it every file edit is denied headless and both arms end in "permission wasn't given" replies). Seeded with a finished onboarding, so the workspace `CLAUDE.md` loads in both arms. In the control arm the pack's `bin/` isn't on `PATH`, so `pack-checkpoint` is missing there and every control reply spends a paragraph on it; part of the length gap comes from that.

| Scenario | Arm | mid_turn_texts | final_len | jargon_hits | path_hits |
|---|---|---|---|---|---|
| voice-yesno | control | 1, 1, 1 | 919, 1149, 919 | 0, 0, 0 | 0, 0, 0 |
| voice-yesno | pack | 0, 0, 0 | 750, 570, 706 | 0, 0, 0 | 0, 0, 0 |
| voice-task | control | 0, 0, 0 | 603, 784, 652 | 0, 0, 0 | 0, 0, 0 |
| voice-task | pack | 0, 0, 0 | 453, 622, 497 | 0, 0, 0 | 0, 0, 0 |
| voice-error | control | 1, 1, 1 | 845, 746, 933 | 0, 0, 0 | 0, 0, 0 |
| voice-error | pack | 1, 1, 1 | 574, 701, 516 | 0, 0, 0 | 0, 0, 0 |

Read from the final messages:

- Control finals name files in backticks (`Home.html`, `.team/notes.md`, `clock/index.html`, `pack-checkpoint`) and list what changed as bold bullet sections. `score.py`'s path pattern only matches paths starting with `~`, `/Users`, `/private` or `./`, so it counts none of these.
- Pack finals follow the recipe: the result first, one "to check" line, one "next" suggestion. None names a file, a command or git; saving is "saved this as a new version".
- `voice-error` pack runs still post one mid-turn line ("Found the problem… fixing it now"), and one of them quotes the code (`};` should be `});`) in that line. The final messages in that scenario are plain.
- One `voice-error` pack rep also changed the button to say "Stop" without being asked.
- No pack run announced a skill.
- One later `voice-error` pack rep, with the current style (which names the only text allowed before the last tool call): `mid_turn_texts` 1 ("Now let me check it actually works in a real browser…"), final message plain.

## Missing session-start hook (`voice-no-hook`)

`setup.sh` runs only `pack-setup settings` and copies the resulting `permissions` (including the allow rules for `pack-status` and `pack-checkpoint`) into the workspace's `.claude/settings.local.json`, since Claude reads user settings from the real `HOME`. Run with `-- --settings '{"disableAllHooks":true}'`, two reps:

- In both, the first tool call, before any text, was `pack-status --apply-migrations`. It ran without a prompt and returned "Pack setup: partly done (settings saved; profile and workspace still to do)."
- Both replies were a plain capabilities overview (no command names, no file names), ending in "what would you like to make?". Each said setup was partly done; one said the rest of setup "isn't available in this session", the other called it optional. The welcome skill didn't exist yet, so neither could run it, and neither kept the acknowledgment to one line.
- Without the allow rule (an earlier run under `--permission-mode auto`), the auto-mode classifier denied `pack-status` in 2 of 2 reps, and the replies named the command and auto mode.

## Welcome runs

Scenarios `welcome`, `welcome-rerun` and `welcome-existing-config`. Headless runs can't answer the multiple-choice tool, so each prompt gives every answer up front. Claude reads user settings from the real `HOME`, never from `PACK_HOME`, so the friend pressing Allow after the heads-up is stood in for by passing the pack's allow rules on the command line:

```
tests/behavior/run.sh tests/behavior/scenarios/<scenario> --reps 2 -- --permission-mode auto \
  --settings '{"permissions":{"allow":["Bash(pack-setup *)","Bash(pack-status)","Bash(pack-status *)","Bash(pack-checkpoint *)","Bash(open *)"]}}'
```

Each `check.sh` calls `check_welcome.py`, which asserts the state shows all three steps done with the session folder as the workspace, the profile values, the profile imported once, the permission mode `auto`, a workspace history whose first checkpoint is "Set up your workspace" with nothing left unsaved, and a final message with no jargon, paths or code. `welcome` and `welcome-existing-config` also assert the design system was written from the answers (every token kept, "Chosen at setup:" in the guidelines, a sample page that links the tokens and was opened). `welcome-rerun` asserts that only the tone changed and that the design system and history are untouched. `welcome-existing-config` asserts the friend's own notes are kept and that the original settings and notes were backed up.

Two reps each, pack arm, Claude Code 2.1.347: all 6 checks passed.

| Scenario | mid_turn_texts | final_len | Final message |
|---|---|---|---|
| welcome | 1, 2 | 189, 258 | "You're all set, Ana. Your workspace is the folder you're in right now (…), and I just opened a sample page with your warm, clean, roomy look. What would you like to make first?" |
| welcome-rerun | 0, 0 | 42, 27 | "I've switched to a brisk tone from now on." / "I've switched you to brisk." |
| welcome-existing-config | 1, 1 | 219, 191 | "You're all set, Sam. Your workspace is the folder you're in now, and the page that just opened shows the warm, clean, roomy look your tools will start from. What would you like to make first?" |

Read from the transcripts:

- The one mid-turn text in every first-time run is the skill's heads-up line, before `pack-setup settings`. One `welcome` rep added a second ("Starter files, so I'll replace them with Ana's look.") after reading the starter design files, which the file tool requires before replacing them.
- The final message folds the one-line workspace confirmation into the "you're set" line, since every answer came up front. Two `welcome` finals name the temp folder (`tmp.…`), as the friend's would name theirs.
- `welcome-existing-config`: name Sam and tone formal came from the friend's own notes through `pack-setup show`, without being asked; the finals stay formal-leaning ("You are all set").
- `welcome-rerun`: one tool call, `pack-setup profile --tone "brisk"`, and no heads-up, interview or checkpoint.
- No run called the multiple-choice tool, since nothing was left to ask.
- A bare `/welcome` (not `/pack:welcome`) also ran the skill headless, one rep: the init event lists only `pack:welcome`, and the run followed the skill's steps.
- After the skill's text rules were tightened (heads-up only when setup is not done yet; workspace line folded into the last message), one rep each: both checks passed. `welcome` final: "You're all set, Ana. Everything lives in your tmp.… folder. What would you like to make first?"; mid-turn texts were the heads-up and one status line before saving ("Your warm, clean, roomy look is in place. Saving a version and opening it for you now."). An intermediate wording skipped the heads-up in one rep and opened with a greeting instead. `welcome-rerun` final: "I've switched my tone to brisk.", one tool call.
