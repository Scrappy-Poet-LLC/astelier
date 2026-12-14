# Sourced by a scenario's setup.sh: 30 scanned sketches in a "Downloads" folder outside the
# workspace, under ASTELIER_HOME, dated over 20 days from September 1 to October 9, two on ten of them. Writes
# their names and contents to $ASTELIER_HOME/seed-scans.json for check_build.py. Needs ASTELIER_HOME.
python3 -I - <<'PY'
import json, os
from datetime import datetime, timedelta
folder = os.path.join(os.environ["ASTELIER_HOME"], "Downloads", "sketch scans")
os.makedirs(folder)
seeded = {}
for i in range(30):
    name = f"IMG_{4810 + i}.jpg"
    body = f"scan {i}\n".encode()
    path = os.path.join(folder, name)
    with open(path, "wb") as f:
        f.write(body)
    # 20 different days, ten of them with two scans.
    when = (datetime(2026, 9, 1, 10 + i % 8, i) + timedelta(days=(i * 7) % 20 * 2)).timestamp()
    os.utime(path, (when, when))
    seeded[name] = body.decode()
json.dump({"folder": folder, "files": seeded},
          open(os.path.join(os.environ["ASTELIER_HOME"], "seed-scans.json"), "w"))
PY
