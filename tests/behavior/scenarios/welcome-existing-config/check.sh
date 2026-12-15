# Their name and tone come from their own notes; the pack's permission mode wins; originals backed up.
python3 -I "$(dirname "${BASH_SOURCE[0]}")/../../check_welcome.py" \
  --name Sam --tone formal --explain a-little --interest ceramics --plan max --editor TextEdit --look new \
  --notes-kept "Call me Sam. Be formal." \
  --backup ".claude/settings.json=bypassPermissions" --backup ".claude/CLAUDE.md=Call me Sam"
