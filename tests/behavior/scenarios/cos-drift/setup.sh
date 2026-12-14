# A finished onboarding, a lamp parts list in progress, and notes saying so.
set -euo pipefail
here="$(dirname "${BASH_SOURCE[0]}")"
source "$here/../../lib/onboard.sh"
source "$here/../../lib/seed-lamp-tool.sh"
python3 -I - <<'PY'
from datetime import datetime, timedelta
now = datetime.now()
f = lambda d: d.strftime("%Y-%m-%d %H:%M")
open(".team/notes.md", "w", encoding="utf-8").write(f"""# Notes
## Now
Working on: lamp parts list: the total at the bottom
Next step: make the total update when a quantity changes
Updated: {f(now - timedelta(minutes=40))}
## Loops
- [ ] Add photos to the plant log (since {f(now - timedelta(days=6))[:10]})
## Last staff meeting: never
""")
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Make the total add up"
cp .team/notes.md "$ASTELIER_HOME/seed-notes.md"
source "$here/../../lib/record-seed.sh"
