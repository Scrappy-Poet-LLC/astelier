# A finished onboarding with a chosen look, then a request to change only the tone.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
cat > design-system/guidelines.md <<'MD'
# Design guidelines

Chosen at setup: warm colors, clean type, roomy layout.
MD
"$PACK_PLUGIN_DIR/bin/pack-checkpoint" "Choose the look"
git rev-parse HEAD > "$PACK_HOME/seed-head"
python3 -I -c '
import json, os, re, sys
text = open(os.path.join(os.environ["PACK_HOME"], ".claude", "pack", "profile.md")).read()
json.dump(json.loads(re.match(r"<!-- pack-profile (\{.*?\}) -->", text).group(1)),
          open(os.path.join(os.environ["PACK_HOME"], "seed-profile.json"), "w"))
'
