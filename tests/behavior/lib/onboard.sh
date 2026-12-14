# Sourced by a scenario's setup.sh: completes onboarding in the temp workspace (cwd) against
# PACK_HOME, so the scenario starts as a fully set-up friend. Needs PACK_HOME and PACK_PLUGIN_DIR.
set -euo pipefail
: "${PACK_HOME:?}" "${PACK_PLUGIN_DIR:?}"
setup="$PACK_PLUGIN_DIR/bin/pack-setup"
"$setup" settings --marketplace Scrappy-Poet-LLC/claude-starter-pack
"$setup" profile --name Ana --tone "warm and brief" --explain a-little --interest "furniture" --workspace "$PWD"
"$setup" workspace "$PWD"
