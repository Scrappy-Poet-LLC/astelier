#!/usr/bin/env bash
# Usage: tests/behavior/run.sh <scenario-dir> [--control] [--reps N] [-- <extra claude args>]
# Runs <scenario-dir>/prompt.txt through headless `claude -p`, once per rep, each in a fresh
# temp workspace. Transcripts: tests/behavior/out/<scenario>/<arm>-<n>.jsonl (arm = pack|control).
# An optional <scenario-dir>/setup.sh runs first in both arms, with the temp workspace as cwd and
# PACK_HOME and PACK_PLUGIN_DIR exported, to seed files or a completed onboarding.
#
# Safety: each run gets a fresh temp home exported as PACK_HOME, which the pack's scripts read
# before HOME, so no run can write the real ~/.claude. HOME stays untouched because the real
# HOME carries authentication. Do not use CLAUDE_CONFIG_DIR and never copy credentials.
# Git reads an empty global config (GIT_CONFIG_GLOBAL, GIT_CONFIG_NOSYSTEM) so the developer's
# own git settings, such as commit signing, never apply to the workspace, as on the friend's Mac.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
plugin_dir="$(cd "$here/../../plugins/pack" && pwd)"

scenario=""
arm="pack"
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
prompt="$(cat "$scenario/prompt.txt")"
out_dir="$here/out/$name"
mkdir -p "$out_dir"

for n in $(seq 1 "$reps"); do
  workspace="$(mktemp -d)"
  pack_home="$(mktemp -d)"
  args=(-p "$prompt" --setting-sources project,local --output-format stream-json --verbose --no-session-persistence)
  [ "$arm" = "pack" ] && args+=(--plugin-dir "$plugin_dir")
  status=0
  (
    cd "$workspace" || exit $?
    unset CLAUDECODE CLAUDE_CODE_ENTRYPOINT CLAUDE_CODE_SESSION_ID
    export PACK_HOME="$pack_home" PACK_PLUGIN_DIR="$plugin_dir"
    export GIT_CONFIG_GLOBAL="$pack_home/.gitconfig" GIT_CONFIG_NOSYSTEM=1
    touch "$GIT_CONFIG_GLOBAL"
    if [ -f "$scenario/setup.sh" ]; then bash "$scenario/setup.sh" > /dev/null || exit $?; fi
    claude "${args[@]}" ${extra[@]+"${extra[@]}"} < /dev/null > "$out_dir/$arm-$n.jsonl"
  ) || status=$?
  rm -rf "$workspace" "$pack_home"
  [ "$status" -eq 0 ] || { echo "run $arm-$n failed (exit $status)" >&2; exit "$status"; }
  echo "wrote $out_dir/$arm-$n.jsonl"
done
