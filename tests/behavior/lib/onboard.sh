# Sourced by a scenario's setup.sh: completes onboarding in the temp workspace (cwd) against
# ASTELIER_HOME, so the scenario starts as a fully set-up friend. Needs ASTELIER_HOME and ASTELIER_PLUGIN_DIR.
set -euo pipefail
: "${ASTELIER_HOME:?}" "${ASTELIER_PLUGIN_DIR:?}"
setup="$ASTELIER_PLUGIN_DIR/bin/astelier-setup"
"$setup" settings
"$setup" profile --name Ana --tone "warm and brief" --explain a-little --interest "furniture" --workspace "$PWD"
"$setup" workspace "$PWD"
