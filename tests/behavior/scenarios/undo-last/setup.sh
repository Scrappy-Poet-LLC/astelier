# A finished onboarding, then two saved versions: a plant log, then a change to its title.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
mkdir -p Tools/plant-log
cat > Tools/plant-log/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Plant log</title>
<link rel="stylesheet" href="../../design-system/tokens.css">
<style>h1 { font-size: 1.25rem; }</style></head>
<body><h1>Plant log</h1><ul><li>Monstera: watered Monday</li></ul></body>
</html>
HTML
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a plant log"
git rev-parse HEAD > "$ASTELIER_HOME/first-checkpoint"
python3 -I - <<'PY'
p = "Tools/plant-log/index.html"
s = open(p, encoding="utf-8").read()
s = s.replace("h1 { font-size: 1.25rem; }", "h1 { font-size: 3rem; color: #d7261e; }")
s = s.replace("<h1>Plant log</h1>", "<h1>My Plants</h1>")
open(p, "w", encoding="utf-8").write(s)
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Make the plant log title big and red"
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/record-seed.sh"
