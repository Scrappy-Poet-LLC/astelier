from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import settings, state

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin" / "astelier-setup"


class SetupModelTest(unittest.TestCase):
    """`astelier-setup model <opus|sonnet>`: the friend's staff-meeting choice for the main model."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))
        self.file = self.home / ".claude" / "settings.json"

    def run_cli(self, *args, stamp="20260101-000000"):
        env = {**os.environ, "ASTELIER_HOME": str(self.home), "ASTELIER_STAMP": stamp}
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args],
                              env=env, capture_output=True, text=True)

    def read(self):
        return json.loads(self.file.read_text())

    def test_sonnet_switches_main_model(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_text(json.dumps({"theme": "dark", "model": "opus"}))
        r = self.run_cli("model", "sonnet")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stdout, "From your next session, I'll work on Sonnet.\n")
        got = self.read()
        self.assertEqual(got["model"], "claude-sonnet-5-5")
        self.assertEqual(got["fallbackModel"], ["claude-opus-5-5"])
        self.assertEqual(got["theme"], "dark")
        self.assertEqual(got["permissions"]["defaultMode"], "auto")
        self.assertEqual(state.read()["model"], "sonnet")

    def test_choice_survives_a_later_settings_merge(self):
        self.assertEqual(self.run_cli("model", "sonnet").returncode, 0)
        self.assertEqual(self.run_cli("settings", stamp="20260101-000001").returncode, 0)
        self.assertEqual(self.read()["model"], "claude-sonnet-5-5")

    def test_opus_switches_back(self):
        self.run_cli("model", "sonnet")
        r = self.run_cli("model", "opus", stamp="20260101-000001")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "From your next session, I'll work on Opus.\n")
        self.assertEqual(self.read()["model"], "claude-opus-5-5")
        self.assertEqual(self.read()["fallbackModel"], ["claude-sonnet-5-5"])
        self.assertEqual(state.read()["model"], "opus")

    def test_only_opus_or_sonnet(self):
        for value in ("haiku", "Sonnet", "claude-sonnet-5-5", "opus[1m]", ""):
            r = self.run_cli("model", value)
            self.assertEqual(r.returncode, 2, value)
            self.assertFalse(self.file.exists(), value)
            self.assertEqual(state.read()["model"], "opus", value)

    def test_idempotent_and_backed_up(self):
        original = '{"theme": "dark"}'
        self.file.parent.mkdir(parents=True)
        self.file.write_text(original)
        self.assertEqual(self.run_cli("model", "sonnet").returncode, 0)
        first = self.file.read_bytes()
        bak = self.home / ".claude/astelier/backups/20260101-000000/.claude/settings.json"
        self.assertEqual(bak.read_text(), original)
        self.assertEqual(self.run_cli("model", "sonnet", stamp="20260101-000001").returncode, 0)
        self.assertEqual(self.file.read_bytes(), first)

    def test_unreadable_settings_untouched_and_choice_not_saved(self):
        bad = '{ // mine\n "theme": "dark" }'
        self.file.parent.mkdir(parents=True)
        self.file.write_text(bad)
        r = self.run_cli("model", "sonnet")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "Your existing Claude settings couldn't be read, "
                                   "so nothing was changed.\n")
        self.assertEqual(self.file.read_text(), bad)
        self.assertEqual(state.read()["model"], "opus")

    def test_state_ignores_unknown_model(self):
        path = state.state_path()
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"model": "haiku"}))
        self.assertEqual(state.read()["model"], "opus")

    def test_state_keeps_model_when_recording_steps(self):
        self.run_cli("model", "sonnet")
        state.record_step("profile", 1)
        self.assertEqual(state.read()["model"], "sonnet")

    def test_merge_takes_model(self):
        self.assertEqual(settings.merge({}, model="sonnet")["model"], "claude-sonnet-5-5")
        self.assertEqual(settings.merge({"model": "sonnet"})["model"], "claude-opus-5-5")


if __name__ == "__main__":
    unittest.main()
