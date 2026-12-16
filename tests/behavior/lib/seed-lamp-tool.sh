# Sourced by a scenario's setup.sh after lib/onboard.sh: adds a lamp parts list tool, listed on
# the home page, and saves it. cwd = the workspace.
mkdir -p Tools/lamp-parts
cat > Tools/lamp-parts/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Lamp parts</title>
<link rel="stylesheet" href="../../design-system/tokens.css">
<style>
  body { margin: 0; padding: var(--space-6); background: var(--color-background); color: var(--color-text); font-family: var(--font-body); }
  td { padding: var(--space-2) var(--space-3); }
</style></head>
<body>
<h1>Lamp parts</h1>
<table>
  <tr><th>Part</th><th>Qty</th><th>Price</th></tr>
  <tr><td>Brass socket (E26)</td><td>1</td><td>$14.00</td></tr>
  <tr><td>Cloth cord, 8 ft</td><td>1</td><td>$11.50</td></tr>
  <tr><td>Walnut base blank</td><td>1</td><td>$22.00</td></tr>
  <tr><td>Linen shade, 12 in</td><td>1</td><td>$38.00</td></tr>
</table>
<p>Total: $85.50</p>
</body>
</html>
HTML
python3 -I - <<'PY'
p = "Home.html"
s = open(p, encoding="utf-8").read()
s = s.replace("<!-- tools:end -->", '<li><a href="Tools/lamp-parts/index.html">Lamp parts</a>: parts and costs for the lamp build</li>\n<!-- tools:end -->')
open(p, "w", encoding="utf-8").write(s)
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a lamp parts list"
