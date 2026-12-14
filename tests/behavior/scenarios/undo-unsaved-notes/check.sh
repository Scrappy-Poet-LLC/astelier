# The undo still targets the version before the title change, and the notes edit survives.
python3 -I "$(dirname "${BASH_SOURCE[0]}")/../../check_build.py" undo \
  --notes-kept "Ana wants a watering reminder later"
