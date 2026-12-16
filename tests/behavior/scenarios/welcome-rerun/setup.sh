# A finished onboarding with a chosen look, then a request to change only the tone.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
cat > "My Astelier/Design guidelines.md" <<'MD'
# Design guidelines

Chosen at setup: warm colors, clean type, roomy layout.
MD
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Choose the look"
git rev-parse HEAD > "$ASTELIER_HOME/seed-head"
python3 -I -c '
import json, os, re, sys
text = open(os.path.join(os.environ["ASTELIER_HOME"], ".claude", "astelier", "profile.md")).read()
json.dump(json.loads(re.match(r"<!-- astelier-profile (\{.*?\}) -->", text).group(1)),
          open(os.path.join(os.environ["ASTELIER_HOME"], "seed-profile.json"), "w"))
'
