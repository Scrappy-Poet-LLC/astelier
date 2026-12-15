# As undo-last, plus an unsaved edit to the team notes, as the chief of staff leaves them.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../undo-last/setup.sh"
printf '\nDetour note: Ana wants a watering reminder later.\n' >> .team/notes.md
