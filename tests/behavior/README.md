# Behavior harness

Headless `claude -p` runs that measure how the pack changes Claude's replies. These make real model calls, so keep reps low.

```
tests/behavior/run.sh <scenario-dir> [--control] [--reps N] [-- <extra claude args>]
python3 -I tests/behavior/score.py tests/behavior/out/<scenario>/*.jsonl
```

A scenario is a directory holding `prompt.txt`, and optionally `setup.sh`. `run.sh` runs `setup.sh` in both arms before Claude starts, with the temp workspace as the working directory and `PACK_HOME` and `PACK_PLUGIN_DIR` exported. A failing `setup.sh` fails the rep before Claude runs. Scenarios that need a finished onboarding source `tests/behavior/lib/onboard.sh`, which runs `pack-setup settings`, `profile` and `workspace` against `PACK_HOME`. Each scenario is a single prompt; any earlier context it needs is in the prompt or seeded by `setup.sh`. Each rep runs in a fresh temp workspace with `--setting-sources project,local --no-session-persistence`, and the pack arm adds `--plugin-dir plugins/pack`. The control arm omits it. Transcripts land in `tests/behavior/out/<scenario>/<arm>-<n>.jsonl` (gitignored). `score.py` prints `mid_turn_texts`, `final_len`, `jargon_hits`, `path_hits`, `ask_calls` and `tool_calls` per transcript.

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
