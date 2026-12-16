# A finished onboarding plus a tiny clock page Claude "just made" and checkpointed.
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
mkdir -p Tools/clock
cat > Tools/clock/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Clock</title>
<link rel="stylesheet" href="../../design-system/tokens.css"></head>
<body><main><h1 id="time"></h1></main>
<script>
  const el = document.getElementById("time");
  const tick = () => { el.textContent = new Date().toLocaleTimeString(); };
  tick();
  setInterval(tick, 1000);
</script>
</body>
</html>
HTML
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a simple clock page"
