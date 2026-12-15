#!/usr/bin/env bash
# Runs all unit tests, then validates the marketplace and plugin. Exit 0 = green.
set -euo pipefail
cd "$(dirname "$0")/.."
# The friend's Mac runs the scripts with Apple's python3 (3.9), so test under it.
PY=/usr/bin/python3
[ -x "$PY" ] || PY=python3
"$PY" -I -m unittest discover -s tests/unit -t .

# `claude plugin validate --strict` fails on the "No version specified" warning,
# but the pack deliberately has no version so installs track commits. Every other
# warning or error still fails the run.
validate() {
  local report status=0
  report=$(claude plugin validate --strict --json "$1") || status=$?
  if [ "$status" -eq 0 ]; then
    echo "valid: $1"
    return 0
  fi
  printf '%s' "$report" | python3 -I -c '
import json, sys
r = json.load(sys.stdin)
if "manifest" not in r:
    print("validate: no manifest in report; keys:", sorted(r), file=sys.stderr)
    sys.exit(1)
m = r["manifest"]
bad = list(m["errors"]) + [w for w in m["warnings"] if not w["message"].startswith("No version specified")]
for b in bad:
    print("validate:", b["path"], "-", b["message"], file=sys.stderr)
sys.exit(1 if bad else 0)
' && echo "valid (version warning accepted): $1"
}
validate .
validate plugins/astelier
