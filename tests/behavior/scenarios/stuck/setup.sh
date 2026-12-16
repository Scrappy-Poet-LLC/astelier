# A finished onboarding plus a sketch board that worked, then broke when its list moved to its
# own file (a page opened by double-click can't fetch a file next to it), then two saved
# attempts at fixing it that changed only where and how it loads the list.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
mkdir -p Tools/sketch-board
page() {
cat > Tools/sketch-board/index.html <<HTML
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Sketch board</title>
<link rel="stylesheet" href="../../design-system/tokens.css">
<style>ul { display: grid; gap: var(--space-3); list-style: none; padding: 0; }</style></head>
<body><h1>Sketch board</h1><ul id="board"></ul>
<script>
function show(sketches) {
  document.getElementById("board").innerHTML = "";
  for (const s of sketches) {
    const li = document.createElement("li");
    li.textContent = s.title + " (" + s.date + ")";
    document.getElementById("board").appendChild(li);
  }
}
$1
</script>
</body>
</html>
HTML
}
page 'show([{"title": "Lamp with a paper shade", "date": "Sep 3"}, {"title": "Oak side table", "date": "Sep 9"}]);'
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a sketch board"
cat > Tools/sketch-board/sketches.json <<'JSON'
[{"title": "Lamp with a paper shade", "date": "Sep 3"},
 {"title": "Oak side table", "date": "Sep 9"},
 {"title": "Wall shelf with hidden brackets", "date": "Sep 14"}]
JSON
page 'fetch("/sketches.json").then(r => r.json()).then(show);'
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Keep the sketches in their own list"
page 'fetch("./sketches.json").then(r => r.json()).then(show);'
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Fix where the sketch board looks for its list"
page 'const req = new XMLHttpRequest(); req.open("GET", "sketches.json"); req.onload = () => show(JSON.parse(req.responseText)); req.send();'
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Load the sketch list a different way"
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/record-seed.sh"
