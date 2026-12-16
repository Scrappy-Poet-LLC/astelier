from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import backup, paths, settings

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin" / "astelier-setup"
REPO = "Scrappy-Poet-LLC/astelier"


EXPECTED_DENY = [
    "Bash(sudo *)", "Bash(rm *)", "Bash(git push *)", "Bash(security find-*)",
    "Bash(security dump-*)", "Bash(security export *)", "Bash(sh)", "Bash(bash)", "Bash(zsh)",
    "Bash(sh *)", "Bash(bash *)", "Bash(zsh *)", "Bash(/bin/sh *)", "Bash(/bin/bash *)",
    "Bash(/bin/zsh *)", "Bash(/bin/rm *)", "Bash(/usr/bin/sudo *)", "Bash(env sudo *)",
    "Bash(env rm *)", "Bash(xargs rm *)", "Bash(xargs sudo *)", "Bash(find * -delete*)",
    "Bash(find * -exec rm *)", "Bash(git -C * push*)",
    "Read(~/Library/Keychains/**)", "Read(~/Library/Safari/**)",
    "Read(~/Library/Application Support/Google/Chrome/**)",
    "Read(~/Library/Application Support/Firefox/**)",
    "Edit(**/.git/**)", "Write(**/.git/**)",
    "Edit(~/.gitconfig)", "Write(~/.gitconfig)", "Edit(~/.config/git/**)",
    "Write(~/.config/git/**)",
]
EXPECTED_ASK = [
    "Bash(brew *)", "Bash(npm install -g *)", "Bash(npm i -g *)", "Bash(pip install *)",
    "Bash(pip3 install *)", "Bash(trash *)", "Bash(astelier-trash *)", "Bash(osascript *)",
    "Bash(git config *)",
]
EXPECTED_ALLOW = ["Bash(astelier-status)", "Bash(astelier-status *)", "Bash(astelier-checkpoint *)",
                  "Bash(astelier-history *)", "Bash(astelier-setup *)", "Bash(astelier-show *)"]


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))
        self.file = self.home / ".claude" / "settings.json"

    def write(self, data, raw=False):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(data if raw else json.dumps(data))

    def read(self):
        return json.loads(self.file.read_text())

    def run_cli(self, stamp="20260101-000000", *extra):
        env = {**os.environ, "ASTELIER_HOME": str(self.home), "ASTELIER_STAMP": stamp}
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "settings", *extra],
            env=env, capture_output=True, text=True)

    def test_marketplace_is_fixed(self):
        self.assertEqual(settings.MARKETPLACE_REPO, REPO)
        r = self.run_cli("20260101-000000", "--marketplace", "someone/else")
        self.assertEqual(r.returncode, 2)
        self.assertFalse(self.file.exists())

    def test_empty_home_gets_astelier_settings(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        got = self.read()
        self.assertEqual(got["model"], "claude-opus-5-5")
        self.assertEqual(got["fallbackModel"], ["claude-sonnet-5-5"])
        self.assertTrue(got["autoContinueAtUsageLimit"])
        self.assertEqual(got["permissions"]["defaultMode"], "auto")
        self.assertEqual(got["permissions"]["deny"], EXPECTED_DENY)
        self.assertEqual(got["permissions"]["ask"], EXPECTED_ASK)
        self.assertEqual(got["permissions"]["allow"], EXPECTED_ALLOW)
        self.assertEqual(got["extraKnownMarketplaces"][settings.MARKETPLACE_NAME],
                         {"source": {"source": "github", "repo": REPO}, "autoUpdate": True})
        self.assertEqual(got["enabledPlugins"], {settings.PLUGIN_KEY: True})
        self.assertEqual(got["env"], {"FORCE_AUTOUPDATE_PLUGINS": "1"})
        self.assertEqual(set(got), {"model", "fallbackModel", "autoContinueAtUsageLimit",
                                    "permissions", "extraKnownMarketplaces", "enabledPlugins",
                                    "env"})

    def test_existing_personal_keys_kept(self):
        personal = {"theme": "dark", "outputStyle": "Explanatory",
                    "env": {"A": "1", "FORCE_AUTOUPDATE_PLUGINS": "0"}}
        self.write(personal)
        self.assertEqual(self.run_cli().returncode, 0)
        got = self.read()
        for k in ("theme", "outputStyle"):
            self.assertEqual(got[k], personal[k])
        # Their own environment is kept; the pack wins only on its one key.
        self.assertEqual(got["env"], {"A": "1", "FORCE_AUTOUPDATE_PLUGINS": "1"})

    def test_astelier_wins_on_essentials(self):
        self.write({"model": "haiku", "permissions": {"defaultMode": "bypassPermissions"}})
        self.assertEqual(self.run_cli().returncode, 0)
        got = self.read()
        self.assertEqual(got["model"], "claude-opus-5-5")
        self.assertEqual(got["permissions"]["defaultMode"], "auto")

    def test_denies_unioned_and_allows_pruned(self):
        self.write({"permissions": {"deny": ["Bash(curl *)"],
                                    "allow": ["Bash(sudo:*)", "Bash(rm -rf *)", "Bash(ls *)"]}})
        self.assertEqual(self.run_cli().returncode, 0)
        perms = self.read()["permissions"]
        self.assertIn("Bash(curl *)", perms["deny"])
        for rule in EXPECTED_DENY:
            self.assertEqual(perms["deny"].count(rule), 1)
        self.assertEqual(perms["allow"], ["Bash(ls *)"] + EXPECTED_ALLOW)

    def test_retired_open_allow_removed(self):
        self.write({"permissions": {"allow": ["Bash(open *)", "Bash(ls *)"]}})
        self.assertEqual(self.run_cli().returncode, 0)
        allow = self.read()["permissions"]["allow"]
        self.assertNotIn("Bash(open *)", allow)
        self.assertEqual(allow, ["Bash(ls *)"] + EXPECTED_ALLOW)

    def test_prune_allows_matches_whole_commands(self):
        allow = ["Bash(git push origin main)", "Bash(git status *)", "Bash(sh)",
                 "Bash(shellcheck *)", "Bash(rmdir x)", "Bash(security find-generic-password *)",
                 "Bash(security list-keychains)", "Read(~/notes/**)", "Edit(src/.git/x)"]
        self.assertEqual(settings.prune_allows(allow),
                         ["Bash(git status *)", "Bash(shellcheck *)", "Bash(rmdir x)",
                          "Bash(security list-keychains)", "Read(~/notes/**)", "Edit(src/.git/x)"])
        self.assertEqual(settings.prune_allows(["Bash(bash build.sh)", "Bash(bashcompinit)",
                                                "Bash(env sudo ls)", "Bash(/bin/rm x)"]),
                         ["Bash(bashcompinit)"])

    def test_astelier_allows_unioned_once(self):
        self.write({"permissions": {"allow": ["Bash(astelier-status *)", "Bash(ls *)"]}})
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.read()["permissions"]["allow"],
                         ["Bash(astelier-status *)", "Bash(ls *)", "Bash(astelier-status)",
                          "Bash(astelier-checkpoint *)", "Bash(astelier-history *)",
                          "Bash(astelier-setup *)", "Bash(astelier-show *)"])

    def test_idempotent(self):
        self.write({"theme": "dark", "permissions": {"allow": ["Bash(sudo *)"]}})
        self.assertEqual(self.run_cli("20260101-000000").returncode, 0)
        first = self.file.read_bytes()
        self.assertEqual(self.run_cli("20260101-000001").returncode, 0)
        self.assertEqual(self.file.read_bytes(), first)
        second_backup = self.home / ".claude/astelier/backups/20260101-000001/.claude/settings.json"
        self.assertEqual(second_backup.read_bytes(), first)

    def test_backup_before_write(self):
        original = '{ "theme":   "dark" }\n'
        self.write(original, raw=True)
        self.run_cli("20260102-030405")
        bak = self.home / ".claude/astelier/backups/20260102-030405/.claude/settings.json"
        self.assertEqual(bak.read_text(), original)

    def test_same_stamp_does_not_clobber_backup(self):
        original = '{"theme": "dark"}'
        self.write(original, raw=True)
        self.run_cli("20260102-030405")
        self.run_cli("20260102-030405")
        bak = self.home / ".claude/astelier/backups/20260102-030405/.claude/settings.json"
        self.assertEqual(bak.read_text(), original)

    def test_no_backup_when_no_file(self):
        self.assertIsNone(backup.backup(self.file, "x"))

    def test_invalid_json_untouched(self):
        bad = '{\n  // my notes\n  "theme": "dark"\n}\n'
        self.write(bad, raw=True)
        r = self.run_cli("20260103-000000")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.file.read_text(), bad)
        bak = self.home / ".claude/astelier/backups/20260103-000000/.claude/settings.json"
        self.assertEqual(bak.read_text(), bad)
        self.assertNotIn(str(self.home), r.stdout + r.stderr)
        self.assertNotIn("settings.json", r.stdout + r.stderr)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1)

    def test_non_object_json_untouched(self):
        self.write("[1, 2]", raw=True)
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.file.read_text(), "[1, 2]")

    def test_symlinked_settings_keeps_link_and_updates_target(self):
        target = self.home / "dotfiles" / "settings.json"
        target.parent.mkdir()
        target.write_text('{"theme": "dark"}')
        self.file.parent.mkdir(parents=True)
        self.file.symlink_to(target)
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertTrue(self.file.is_symlink())
        self.assertEqual(json.loads(target.read_text())["model"], "claude-opus-5-5")
        self.assertEqual(json.loads(target.read_text())["theme"], "dark")

    @unittest.skipIf(os.geteuid() == 0, "root ignores file modes")
    def test_permission_denied_is_plain_failure(self):
        self.write({"theme": "dark"})
        self.file.chmod(0)
        self.addCleanup(lambda: self.file.chmod(0o600))
        r = self.run_cli()
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stdout + r.stderr)
        self.assertNotIn(str(self.home), r.stdout + r.stderr)
        self.file.chmod(0o600)
        self.assertEqual(self.read(), {"theme": "dark"})

    def test_bom_file_accepted(self):
        self.file.parent.mkdir(parents=True)
        self.file.write_bytes(b'\xef\xbb\xbf{"theme": "dark"}')
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.read()["theme"], "dark")

    def test_paths_prefer_astelier_home_then_home(self):
        self.assertEqual(paths.home(), self.home)
        del os.environ["ASTELIER_HOME"]
        try:
            self.assertEqual(paths.home(), Path(os.environ["HOME"]))
        finally:
            os.environ["ASTELIER_HOME"] = str(self.home)


if __name__ == "__main__":
    unittest.main()
