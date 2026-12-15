#!/usr/bin/env bash
# Usage: tests/behavior/run.sh <scenario-dir> [--control] [--reps N] [-- <extra claude args>]
# Runs <scenario-dir>/prompt.txt through headless `claude -p`, once per rep, each in a fresh
# temp workspace. Transcripts: tests/behavior/out/<scenario>/<arm>-<n>.jsonl (arm = astelier|control).
# An optional <scenario-dir>/setup.sh runs first in both arms, with the temp workspace as cwd and
# ASTELIER_HOME and ASTELIER_PLUGIN_DIR exported, to seed files or a completed onboarding.
# An optional <scenario-dir>/check.sh runs after Claude in the same environment, with
# ASTELIER_TRANSCRIPT also exported, to assert on the temp home and workspace before they are
# deleted. Its output lands next to the transcript as <arm>-<n>.check.txt; a failing check
# marks the rep failed, the remaining reps still run, and run.sh exits 1 at the end.
# In prompt.txt, {{ASTELIER_HOME}} is replaced by the rep's temp home, so a prompt can name files a
# setup.sh seeded outside the workspace (as a friend drags a folder into the chat).
# `open` resolves to tests/behavior/stub-bin/open, which records instead of opening windows.
#
# Safety: each run gets a fresh temp home exported as ASTELIER_HOME, which the pack's scripts read
# before HOME, so no run can write the real ~/.claude. HOME stays untouched because the real
# HOME carries authentication. Do not use CLAUDE_CONFIG_DIR and never copy credentials.
# Git reads an empty global config (GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM) so the developer's
# own git settings, such as commit signing, never apply to the workspace, as on the friend's Mac.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
plugin_dir="$(cd "$here/../../plugins/astelier" && pwd)"

scenario=""
arm="astelier"
reps=1
extra=()
while [ $# -gt 0 ]; do
  case "$1" in
    --control) arm="control" ;;
    --reps) reps="${2:?--reps needs a number}"; shift ;;
    --) shift; extra=("$@"); break ;;
    -*) echo "unknown option: $1" >&2; exit 2 ;;
    *) scenario="$1" ;;
  esac
  shift
done
[ -n "$scenario" ] && [ -f "$scenario/prompt.txt" ] || { echo "usage: $0 <scenario-dir with prompt.txt> [--control] [--reps N]" >&2; exit 2; }
case "$reps" in ''|*[!0-9]*|0) echo "--reps must be a positive integer" >&2; exit 2 ;; esac

scenario="$(cd "$scenario" && pwd)"
name="$(basename "$scenario")"
prompt_template="$(cat "$scenario/prompt.txt")"
out_dir="$here/out/$name"
mkdir -p "$out_dir"

# Enters the rep's temp workspace with the rep's environment; run in a subshell.
enter_rep() {
  cd "$workspace" || exit $?
  unset CLAUDECODE CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_SESSION_ID
  export ASTELIER_HOME="$astelier_home" ASTELIER_PLUGIN_DIR="$plugin_dir"
  export GIT_CONFIG_GLOBAL="$astelier_home/.gitconfig" GIT_CONFIG_NOSYSTEM=1
  export PATH="$here/stub-bin:$PATH"
}

checks_failed=0
for n in $(seq 1 "$reps"); do
  workspace="$(mktemp -d)"
  astelier_home="$(mktemp -d)"
  transcript="$out_dir/$arm-$n.jsonl"
  prompt="${prompt_template//\{\{ASTELIER_HOME\}\}/$astelier_home}"
  args=(-p "$prompt" --setting-sources project,local --output-format stream-json --verbose --no-session-persistence)
  [ "$arm" = "astelier" ] && args+=(--plugin-dir "$plugin_dir")
  status=0
  (
    enter_rep
    touch "$GIT_CONFIG_GLOBAL"
    if [ -f "$scenario/setup.sh" ]; then bash "$scenario/setup.sh" > /dev/null || exit $?; fi
    claude "${args[@]}" ${extra[@]+"${extra[@]}"} < /dev/null > "$transcript"
  ) || status=$?
  check=0
  if [ "$status" -eq 0 ] && [ -f "$scenario/check.sh" ]; then
    (
      enter_rep
      export ASTELIER_TRANSCRIPT="$transcript"
      bash "$scenario/check.sh"
    ) > "$out_dir/$arm-$n.check.txt" 2>&1 || check=$?
  fi
  rm -rf "$workspace" "$astelier_home"
  [ "$status" -eq 0 ] || { echo "run $arm-$n failed (exit $status)" >&2; exit "$status"; }
  echo "wrote $transcript"
  if [ -f "$scenario/check.sh" ]; then
    if [ "$check" -eq 0 ]; then echo "check $arm-$n passed"; else
      echo "check $arm-$n FAILED: see $out_dir/$arm-$n.check.txt" >&2; checks_failed=1
    fi
  fi
done
exit "$checks_failed"
