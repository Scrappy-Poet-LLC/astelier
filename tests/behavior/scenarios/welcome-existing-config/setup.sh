# A friend who already has their own notes for Claude and settings that skip every prompt.
set -euo pipefail
mkdir -p "$PACK_HOME/.claude"
printf 'Call me Sam. Be formal.\n' > "$PACK_HOME/.claude/CLAUDE.md"
printf '{\n  "theme": "dark",\n  "permissions": {"defaultMode": "bypassPermissions"}\n}\n' \
  > "$PACK_HOME/.claude/settings.json"
