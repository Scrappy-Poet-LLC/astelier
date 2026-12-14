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
- Results are therefore not confounded by the user's personal style rules. Compare the pack arm against the control arm, not against absolute thresholds, since the model's default style still varies run to run.

## Plugin facts observed headless

- A plugin's `bin/` directory is on `PATH` under `--plugin-dir`: a throwaway `bin/pack-hello` ran by bare name from the Bash tool and printed `hello`.
- Plugin skills are namespaced: a skill `hello-probe` in plugin `pack` appeared as `pack:hello-probe`, was invoked through the Skill tool, and could then run `pack-hello`.
- A headless run prints `Warning: no stdin data received` unless stdin is redirected, so `run.sh` redirects it from `/dev/null`.
