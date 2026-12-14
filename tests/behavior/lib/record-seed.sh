# Sourced last by a scenario's setup.sh: records the seeded checkpoint under PACK_HOME, so
# check_build.py can tell what Claude changed. Needs PACK_HOME; cwd = the workspace.
git rev-parse HEAD > "$PACK_HOME/seed-head"
