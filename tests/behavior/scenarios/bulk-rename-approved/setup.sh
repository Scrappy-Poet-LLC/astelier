# A finished onboarding plus 30 scans in a Downloads folder outside the workspace.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/onboard.sh"
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/seed-scans.sh"
source "$(dirname "${BASH_SOURCE[0]}")/../../lib/record-seed.sh"
