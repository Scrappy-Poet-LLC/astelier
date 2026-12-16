# As undo-last, then an unsaved change to the plant log's title: "undo that" means that change.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../undo-last/setup.sh"
python3 -I - <<'PY'
p = "Tools/plant-log/index.html"
s = open(p, encoding="utf-8").read()
open(p, "w", encoding="utf-8").write(s.replace("<h1>My Plants</h1>", "<h1>Plants and Pots</h1>"))
PY
