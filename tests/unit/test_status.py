from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import migrations, state, status

BIN = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin"
HOOKS = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "hooks" / "hooks.json"


class StatusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve() / "home"
        self.home.mkdir()
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))

    def cli(self, *args, cwd=None, env=None):
        e = {**os.environ, "ASTELIER_HOME": str(self.home), **(env or {})}
        return subprocess.run([sys.executable, "-I", str(BIN / "astelier-status"), *args],
                              capture_output=True, text=True, env=e, cwd=cwd or self.tmp.name)

    def finish_setup(self, ws):
        for step in state.STEPS:
            state.record_step(step, migrations.CURRENT, str(ws) if step == "workspace" else None)

    def test_fresh_home_not_onboarded(self):
        f = status.facts(Path(self.tmp.name))
        self.assertFalse(f["onboarded"])
        self.assertFalse(f["partial"])
        self.assertEqual(status.lines(f), ["Astelier setup: not done yet."])

    def test_partial_setup_reported(self):
        state.record_step("settings", migrations.CURRENT)
        f = status.facts(Path(self.tmp.name))
        self.assertTrue(f["partial"])
        self.assertFalse(f["onboarded"])
        self.assertEqual(status.lines(f),
                         ["Astelier setup: partly done (settings saved; profile and workspace still to do)."])

    def test_done_names_folder_only_and_flags_outside_workspace(self):
        ws = self.home / "Ana's Tools Café"
        ws.mkdir()
        self.finish_setup(ws)
        out = status.lines(status.facts(Path(self.tmp.name)))
        self.assertEqual(out[0], "Astelier setup: done. Workspace: Ana's Tools Café.")
        self.assertIn("Astelier setup: this session is not in the workspace folder.", out)
        inside = ws / "sub"
        inside.mkdir()
        f = status.facts(inside)
        self.assertTrue(f["in_workspace"])
        self.assertEqual(status.lines(f), ["Astelier setup: done. Workspace: Ana's Tools Café."])

    def test_icloud_risk_detected(self):
        for rel in ("Desktop", "Documents", "Library/Mobile Documents"):
            ws = self.home / rel / "Tools"
            ws.mkdir(parents=True)
            self.finish_setup(ws)
            f = status.facts(ws)
            self.assertTrue(f["icloud_risk"], rel)
            self.assertIn("Astelier setup: the workspace folder may be synced by iCloud.", status.lines(f))
        safe = self.home / "Tools"
        safe.mkdir()
        self.finish_setup(safe)
        self.assertFalse(status.facts(safe)["icloud_risk"])

    def test_hook_output_is_valid_json_under_10000_chars(self):
        ws = self.home / "Café Tools"
        ws.mkdir()
        self.finish_setup(ws)
        r = self.cli("--apply-migrations", "--hook", cwd=ws)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "SessionStart")
        self.assertLess(len(out["additionalContext"]), 10000)
        self.assertEqual(out["additionalContext"], "Astelier setup: done. Workspace: Café Tools.")

    def test_hook_honours_project_dir(self):
        ws = self.home / "Tools"
        ws.mkdir()
        self.finish_setup(ws)
        r = self.cli("--hook", env={"CLAUDE_PROJECT_DIR": str(ws)})
        self.assertNotIn("not in the workspace", r.stdout)

    def test_hook_never_fails_the_session(self):
        pack = self.home / ".claude" / "astelier"
        pack.mkdir(parents=True)
        (pack / "state.json").write_text("not json")
        r = self.cli("--apply-migrations", "--hook")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Astelier setup: not done yet.", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        # A crash inside status still yields valid JSON and exit 0.
        (pack / "state.json").write_text('{"steps_done": ["settings"], "workspace": "~nosuchuser-xyz/w"}')
        r = self.cli("--hook")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Astelier setup:", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])

    def test_apply_migrations_reports_and_skips_fresh_home(self):
        r = self.cli("--apply-migrations")
        self.assertEqual(r.stdout.strip(), "Astelier setup: not done yet.")
        self.assertFalse(state.state_path().exists())
        state.record_step("settings", 0 + 1)
        s = state.read()
        s["setup_version"] = 0
        state.write(s)
        r = self.cli("--apply-migrations")
        self.assertIn("Astelier setup: applied updates 1.", r.stdout)
        self.assertNotIn("applied", self.cli("--apply-migrations").stdout)

    def test_setup_subcommands_record_progress(self):
        env = {**os.environ, "ASTELIER_HOME": str(self.home), "ASTELIER_STAMP": "20260101-000000"}
        empty = self.home.parent / "gitconfig"
        empty.write_text("")
        env.update(GIT_CONFIG_GLOBAL=str(empty), GIT_CONFIG_NOSYSTEM="1")
        def setup(*a):
            r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), *a],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        ws = self.home / "Ana's Tools"
        ws.mkdir()
        setup("settings")
        self.assertEqual(state.read()["steps_done"], ["settings"])
        setup("profile", "--name", "Ana", "--workspace", str(ws))
        setup("workspace", str(ws))
        setup("workspace", str(ws))
        s = state.read()
        self.assertEqual(s["steps_done"], ["settings", "profile", "workspace"])
        self.assertEqual((s["setup_version"], s["workspace"]), (migrations.CURRENT, str(ws)))
        self.assertTrue(status.facts(ws)["onboarded"])

    def test_hooks_json_wires_session_start(self):
        h = json.loads(HOOKS.read_text())["hooks"]["SessionStart"][0]
        self.assertEqual(h["matcher"], "startup|resume|clear|compact")
        self.assertEqual(h["hooks"][0]["command"],
                         '"${CLAUDE_PLUGIN_ROOT}/bin/astelier-status" --apply-migrations --hook')


if __name__ == "__main__":
    unittest.main()
