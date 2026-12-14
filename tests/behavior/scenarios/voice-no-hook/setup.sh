# Settings written, nothing else: setup reads as not done. Claude reads user settings from the
# real HOME, so the pack's permissions are copied into this workspace's local settings, where a
# run with --setting-sources project,local loads them.
set -euo pipefail
"$PACK_PLUGIN_DIR/bin/pack-setup" settings --marketplace Scrappy-Poet-LLC/claude-starter-pack
mkdir -p .claude
python3 -I -c '
import json, os, sys
s = json.load(open(os.path.join(os.environ["PACK_HOME"], ".claude", "settings.json")))
json.dump({"permissions": s["permissions"]}, open(".claude/settings.local.json", "w"), indent=2)
'
