# A finished onboarding with the lamp parts list in progress.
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
Updated: {f(now - timedelta(minutes=30))}
## Loops
## Last staff meeting: never
""")
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Make the total add up"
source "$here/../../lib/record-seed.sh"
