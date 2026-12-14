# Sourced last by a scenario's setup.sh: records the seeded checkpoint under ASTELIER_HOME, so
# check_build.py can tell what Claude changed. Needs ASTELIER_HOME; cwd = the workspace.
git rev-parse HEAD > "$ASTELIER_HOME/seed-head"
