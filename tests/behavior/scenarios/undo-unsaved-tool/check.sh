# The workspace is back at the newest saved version; the unsaved title change is kept in "Before undoing".
python3 -I "$(dirname "${BASH_SOURCE[0]}")/../../check_build.py" undo-unsaved \
  --tool-file Tools/plant-log/index.html --change "Plants and Pots"
