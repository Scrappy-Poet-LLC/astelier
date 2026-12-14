# Behavior harness

Headless `claude -p` runs that measure how the pack changes Claude's replies. These make real model calls, so keep reps low.

```
tests/behavior/run.sh <scenario-dir> [--control] [--reps N] [-- <extra claude args>]
python3 -I tests/behavior/score.py tests/behavior/out/<scenario>/*.jsonl
```

A scenario is a directory holding `prompt.txt`. Each rep runs in a fresh temp workspace with `--setting-sources project,local --no-session-persistence`, and the pack arm adds `--plugin-dir plugins/pack`. The control arm omits it. Transcripts land in `tests/behavior/out/<scenario>/<arm>-<n>.jsonl` (gitignored). `score.py` prints `mid_turn_texts`, `final_len`, `jargon_hits`, `path_hits`, `ask_calls` and `tool_calls` per transcript.

## Safety

Every run gets a fresh temp directory exported as `PACK_HOME`. The pack's scripts read `PACK_HOME` before `HOME`, so a behavior run can never write the real `~/.claude`. `HOME` is left alone because it carries authentication. Never use `CLAUDE_CONFIG_DIR` and never copy credentials.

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
