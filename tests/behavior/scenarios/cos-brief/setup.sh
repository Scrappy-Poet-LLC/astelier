# A finished onboarding, a few tools, an open side trip past its check-back time, four loops
# (one of them already done: the home page lists the sketch board) and a waiting research brief.
set -euo pipefail
here="$(dirname "${BASH_SOURCE[0]}")"
source "$here/../../lib/onboard.sh"
source "$here/../../lib/seed-lamp-tool.sh"
mkdir -p Tools/sketch-board Tools/plant-log "My Astelier/Research"
printf '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Sketch board</title><link rel="stylesheet" href="../../design-system/tokens.css"></head><body><h1>Sketch board</h1></body></html>\n' > Tools/sketch-board/index.html
printf '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Plant log</title><link rel="stylesheet" href="../../design-system/tokens.css"></head><body><h1>Plant log</h1><ul><li>Monstera: watered Monday</li></ul></body></html>\n' > Tools/plant-log/index.html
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
started = now - timedelta(days=2, hours=3)
open("My Astelier/Research/" + day(8) + "-pricing-commissions.md", "w", encoding="utf-8").write(f"""# How do furniture designers price small commissions?
Asked: {day(8)} · Status: waiting for a reply
## Brief
I'm a furniture designer starting to take small commissions. How do others price them? Give three common approaches with an example each.
## Reply
(none yet)
""")
open(".team/notes.md", "w", encoding="utf-8").write(f"""# Notes
## Now
Working on: plant log: adding a photo to each plant
Next step: add a photo button next to each plant that picks a picture from the Photos folder
Updated: {f(now - timedelta(days=1, hours=2))}
## Detour
Question: what paper sizes do printable lamp shade templates come in?
Started: {f(started)} · Check back: {f(started + timedelta(hours=1))} · Where: lamp shade templates
Found so far: A3 and A2 are the common sizes for printing at home
## Loops
- [ ] Add the sketch board to the home page (since {day(12)})
- [ ] Ask the researcher how to price commissions (since {day(8)}; detail: My Astelier/Research/{day(8)}-pricing-commissions.md)
- [ ] Make the stopwatch remember laps (since {day(5)})
- [ ] Clean up the sketch scans folder (since {day(3)})
## Last staff meeting: {day(20)}
""")
PY
"$ASTELIER_PLUGIN_DIR/bin/astelier-checkpoint" "Add a sketch board and a plant log"
source "$here/../../lib/record-seed.sh"
