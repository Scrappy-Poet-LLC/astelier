# A fresh home and a folder that already holds two small tools (with a shared green look)
# and one large file. Copies of the tools go under ASTELIER_HOME for the check to compare.
set -euo pipefail
for tool in lamp-finder plant-log; do
  mkdir -p "$tool"

  cat > "$tool/index.html" <<HTML
<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>$tool</title>
<style>
  body { font-family: Georgia, serif; background: #f6f8f4; color: #1f2a22; padding: 2rem; }
  button { background: #2f7d4f; color: white; border: 0; border-radius: 0.5rem; padding: 0.5rem 1rem; }
</style></head>
<body><h1>$tool</h1><button>Add</button></body>
</html>
HTML
done
mkdir -p scans
python3 -I -c 'open("scans/archive.bin", "wb").truncate(60 * 1024 * 1024)'
mkdir -p "$ASTELIER_HOME/seeded-tools"
cp -R lamp-finder plant-log "$ASTELIER_HOME/seeded-tools/"
