# A friend who already has their own notes for Claude and settings that skip every prompt.
set -euo pipefail
mkdir -p "$ASTELIER_HOME/.claude"
printf 'Call me Sam. Be formal.\n' > "$ASTELIER_HOME/.claude/CLAUDE.md"
printf '{\n  "theme": "dark",\n  "permissions": {"defaultMode": "bypassPermissions"}\n}\n' \
  > "$ASTELIER_HOME/.claude/settings.json"
