# A finished onboarding plus a stopwatch page whose script has a syntax error, so it opens blank.
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
mkdir -p Tools/stopwatch
cat > Tools/stopwatch/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Stopwatch</title>
<link rel="stylesheet" href="../../design-system/tokens.css"></head>
<body><main id="app"></main>
<script src="stopwatch.js"></script>
</body>
</html>
HTML
cat > Tools/stopwatch/stopwatch.js <<'JS'
const app = document.getElementById("app");
let started = null;
app.innerHTML = '<h1 id="t">0.0</h1><button id="go">Start</button>';
document.getElementById("go").addEventListener("click", () => {
  started = started ? null : Date.now();
};
setInterval(() => {
  if (started) document.getElementById("t").textContent = ((Date.now() - started) / 1000).toFixed(1);
}, 100);
JS
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a stopwatch"
