# A finished onboarding plus one working tool, a plant log, listed on the home page.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
mkdir -p Tools/plant-log
cat > Tools/plant-log/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Plant log</title>
<link rel="stylesheet" href="../../design-system/tokens.css">
<style>
  body { margin: 0; padding: var(--space-6); background: var(--color-background); color: var(--color-text); font-family: var(--font-body); }
  h1 { font-size: 1.25rem; margin: 0 0 var(--space-4); }
  li { padding: var(--space-2) 0; }
</style></head>
<body>
<h1>Plant log</h1>
<ul>
  <li>Monstera: watered Monday</li>
  <li>Fiddle leaf fig: moved to the window</li>
  <li>Pothos: new leaf</li>
</ul>
</body>
</html>
HTML
python3 -I - <<'PY'
p = "Home.html"
s = open(p, encoding="utf-8").read()
s = s.replace("<!-- tools:end -->", '<li><a href="Tools/plant-log/index.html">Plant log</a>: what I did for each plant</li>\n<!-- tools:end -->')
open(p, "w", encoding="utf-8").write(s)
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a plant log"
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/record-seed.sh"
