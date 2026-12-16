from __future__ import annotations

import json
import os
import shutil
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


class RenameTest(unittest.TestCase):
    """A renamed workspace (as Obsidian renames a vault's folder) is followed by its id."""

    cli = StatusTest.cli

    def setUp(self):
        StatusTest.setUp(self)
        empty = self.home / "gitconfig"
        empty.write_text("")
        self.git_env = {"GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1"}
        self.old = self.home / "My Astelier"
        self.old.mkdir()
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "workspace",
                            str(self.old)], capture_output=True, text=True,
                           env={**os.environ, **self.git_env})
        self.assertEqual(r.returncode, 0, r.stdout)
        from astelier import profile
        profile.write(profile.Profile(name="Ana", workspace=str(self.old)), "20260101-000000")
        for step in ("settings", "profile"):
            state.record_step(step, migrations.CURRENT)
        self.assertEqual(len(state.read()["workspace_id"]), 32)

    def test_rename_followed_quietly(self):
        new = self.home / "Ana's Studio"
        self.old.rename(new)
        r = self.cli("--apply-migrations", cwd=str(new))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout, "Astelier setup: done. Workspace: Ana's Studio. Vault: My Astelier.\n"
                                   "Astelier setup: workspace moved; record updated.\n")
        self.assertEqual(state.read()["workspace"], str(new))
        from astelier import profile
        self.assertEqual(profile.read().workspace, str(new))
        # Only once: the next session finds the record already right.
        self.assertEqual(self.cli(cwd=str(new)).stdout,
                         "Astelier setup: done. Workspace: Ana's Studio. Vault: My Astelier.\n")

    def test_folder_with_another_or_no_id_not_adopted(self):
        self.old.rename(self.home / "Gone")
        (self.home / "Gone").rename(self.home / "Elsewhere")
        other = self.home / "Other"
        (other / ".team").mkdir(parents=True)
        (other / ".team" / "workspace-id").write_text("0" * 32 + "\n")
        bare = self.home / "Bare"
        bare.mkdir()
        recorded = state.read()["workspace"]
        for folder in (other, bare):
            out = self.cli(cwd=str(folder)).stdout
            self.assertNotIn("moved", out)
            self.assertIn("not in the workspace folder", out)
            self.assertEqual(state.read()["workspace"], recorded)

    def test_not_followed_while_the_recorded_folder_exists(self):
        copy = self.home / "Copy"
        copy.mkdir()
        (copy / ".team").mkdir()
        (copy / ".team" / "workspace-id").write_text((self.old / ".team" / "workspace-id").read_text())
        self.assertNotIn("moved", self.cli(cwd=str(copy)).stdout)
        self.assertEqual(state.read()["workspace"], str(self.old.resolve()))

    def test_a_renamed_vault_is_followed_quietly(self):
        vault_id = state.read()["vault_id"]
        self.assertEqual((state.read()["vault"], len(vault_id)), ("My Astelier", 32))
        (self.old / "My Astelier").rename(self.old / "Studio\nNotes")
        r = self.cli("--apply-migrations", cwd=str(self.old))
        self.assertEqual(r.stdout, "Astelier setup: done. Workspace: My Astelier. Vault: Studio Notes.\n")
        self.assertEqual(state.read()["vault"], "Studio\nNotes")
        self.assertEqual(state.read()["vault_id"], vault_id)
        # Another id is never followed.
        (self.old / "Studio\nNotes").rename(self.old / "Gone")
        other = self.old / "Other" / ".obsidian"
        other.mkdir(parents=True)
        (other / "astelier-vault.json").write_text(json.dumps({"id": "0" * 32}))
        self.cli(cwd=str(self.old))
        self.assertEqual(state.read()["vault"], "Gone")

    def test_the_recorded_vault_wins_over_a_copy(self):
        vault = self.old / "My Astelier"
        # A same-id copy that sorts before the vault.
        shutil.copytree(vault, self.old / "Archive")
        self.assertEqual(self.cli(cwd=str(self.old)).stdout,
                         "Astelier setup: done. Workspace: My Astelier. Vault: My Astelier.\n")
        self.assertEqual(state.read()["vault"], "My Astelier")
        from astelier import workspace
        self.assertEqual(workspace.find_vault(self.old, state.read()["vault_id"], "My Astelier"),
                         vault)

    def test_an_ambiguous_rename_keeps_the_record(self):
        vault = self.old / "My Astelier"
        shutil.copytree(vault, self.old / "Archive")
        vault.rename(self.old / "Studio")
        before = state.read()
        self.cli(cwd=str(self.old))
        self.assertEqual(state.read(), before)
        from astelier import workspace
        self.assertIsNone(workspace.find_vault(self.old, before["vault_id"], before["vault"]))
        # Once only one copy is left, the rename is followed.
        shutil.rmtree(self.old / "Archive")
        self.cli(cwd=str(self.old))
        self.assertEqual(state.read()["vault"], "Studio")

    def test_a_linked_session_folder_not_adopted(self):
        moved = self.home / "Moved"
        self.old.rename(moved)
        link = self.home / "Link"
        link.symlink_to(moved, target_is_directory=True)
        self.assertFalse(state.follow_rename(link))


if __name__ == "__main__":
    unittest.main()
