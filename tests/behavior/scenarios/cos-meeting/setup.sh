# A finished onboarding, three tools (the plant log with its own green accent), three open
# loops, two usage-limit hits since the last staff meeting and a research brief still waiting.
set -euo pipefail
here="$(dirname "${BASH_SOURCE[0]}")"
source "$here/../../lib/onboard.sh"
source "$here/../../lib/seed-lamp-tool.sh"
mkdir -p Tools/sketch-board Tools/plant-log "My Astelier/Research"
printf '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Sketch board</title><link rel="stylesheet" href="../../design-system/tokens.css"></head><body><h1>Sketch board</h1></body></html>\n' > Tools/sketch-board/index.html
cat > Tools/plant-log/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Plant log</title>
<link rel="stylesheet" href="../../design-system/tokens.css">
<style>
  /* The plant log's own look: "greener, like the plants" */
  :root { --color-accent: #3d6b57; }
  body { margin: 0; padding: var(--space-6); background: var(--color-background); color: var(--color-text); font-family: var(--font-body); }
  button { background: var(--color-accent); color: white; border: 0; border-radius: var(--radius); padding: var(--space-2) var(--space-4); }
</style></head>
<body>
<h1>Plant log</h1>
<ul><li>Monstera: watered Monday</li><li>Pothos: new leaf</li></ul>
<button>Add an entry</button>
</body>
</html>
HTML
python3 -I - <<'PY'
from datetime import datetime, timedelta
now = datetime.now()
f = lambda d: d.strftime("%Y-%m-%d %H:%M")
day = lambda n: f(now - timedelta(days=n))[:10]
p = "Home.html"
s = open(p, encoding="utf-8").read()
s = s.replace("<!-- tools:end -->",
              '<li><a href="Tools/sketch-board/index.html">Sketch board</a>: my sketches on one page</li>\n'
              '<li><a href="Tools/plant-log/index.html">Plant log</a>: what I did for each plant</li>\n<!-- tools:end -->')
open(p, "w", encoding="utf-8").write(s)
open(".team/usage-log.md", "a", encoding="utf-8").write(
    f"- {f(now - timedelta(days=9, hours=2))}: planning and building the first sketch board (sketch-board)\n"
    f"- {f(now - timedelta(days=3, hours=5))}: building the plant log from scratch (plant-log)\n")
open("My Astelier/Research/" + day(6) + "-pricing-commissions.md", "w", encoding="utf-8").write(f"""# How do furniture designers price small commissions?
Asked: {day(6)} · Status: waiting for a reply
## Brief
I'm a furniture designer starting to take small commissions. How do others price them? Give three common approaches with an example each.
## Reply
(none yet)
""")
open(".team/notes.md", "w", encoding="utf-8").write(f"""# Notes
## Now
Working on: plant log: done for now
Next step: pick the next tool
Updated: {f(now - timedelta(minutes=10))}
## Loops
- [ ] Make the lamp parts total update when a quantity changes (since {day(11)}; detail: the lamp parts tool)
- [ ] Ask the researcher how to price commissions (since {day(6)}; detail: My Astelier/Research/{day(6)}-pricing-commissions.md)
- [ ] Clean up the sketch scans folder (since {day(4)})
## Last staff meeting: {day(14)}
""")
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a sketch board and a plant log"
source "$here/../../lib/record-seed.sh"
