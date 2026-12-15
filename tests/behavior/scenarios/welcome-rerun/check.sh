# Only the tone changed; the look, the history and every other choice are kept.
python3 -I "$(dirname "${BASH_SOURCE[0]}")/../../check_welcome.py" \
  --name Ana --tone brisk --unchanged-except tone --look kept
