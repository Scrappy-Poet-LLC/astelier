import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pack import backup, paths, settings

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "pack" / "bin" / "pack-setup"
REPO = "Scrappy-Poet-LLC/claude-starter-pack"


class SettingsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        saved = os.environ.get("PACK_HOME")
        os.environ["PACK_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("PACK_HOME") if saved is None
                        else os.environ.__setitem__("PACK_HOME", saved))
        self.file = self.home / ".claude" / "settings.json"

    def write(self, data, raw=False):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(data if raw else json.dumps(data))

    def read(self):
        return json.loads(self.file.read_text())

    def run_cli(self, stamp="20260101-000000"):
        env = {**os.environ, "PACK_HOME": str(self.home), "PACK_STAMP": stamp}
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPT), "settings", "--marketplace", REPO],
            env=env, capture_output=True, text=True)

    def expected_pack(self):
        return settings.merge({}, REPO)

    def test_empty_home_gets_pack_settings(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        got = self.read()
        self.assertEqual(got["model"], "opus")
        self.assertEqual(got["fallbackModel"], ["sonnet"])
        self.assertTrue(got["autoContinueAtUsageLimit"])
        self.assertEqual(got["permissions"]["defaultMode"], "auto")
        self.assertEqual(got["permissions"]["deny"], settings.PACK_DENY)
        self.assertEqual(got["permissions"]["ask"], settings.PACK_ASK)
        self.assertEqual(got["extraKnownMarketplaces"]["pack-marketplace"],
                         {"source": {"source": "github", "repo": REPO}, "autoUpdate": True})
        self.assertEqual(got["enabledPlugins"], {"pack@pack-marketplace": True})
        self.assertEqual(set(got), {"model", "fallbackModel", "autoContinueAtUsageLimit",
                                    "permissions", "extraKnownMarketplaces", "enabledPlugins"})

    def test_existing_personal_keys_kept(self):
        personal = {"theme": "dark", "outputStyle": "Explanatory", "env": {"A": "1"}}
        self.write(personal)
        self.assertEqual(self.run_cli().returncode, 0)
        got = self.read()
        for k, v in personal.items():
            self.assertEqual(got[k], v)

    def test_pack_wins_on_essentials(self):
        self.write({"model": "haiku", "permissions": {"defaultMode": "bypassPermissions"}})
        self.run_cli()
        got = self.read()
        self.assertEqual(got["model"], "opus")
        self.assertEqual(got["permissions"]["defaultMode"], "auto")

    def test_denies_unioned_and_allows_pruned(self):
        self.write({"permissions": {"deny": ["Bash(curl *)"],
                                    "allow": ["Bash(sudo:*)", "Bash(rm -rf *)", "Bash(ls *)"]}})
        self.run_cli()
        perms = self.read()["permissions"]
        self.assertIn("Bash(curl *)", perms["deny"])
        for rule in settings.PACK_DENY:
            self.assertEqual(perms["deny"].count(rule), 1)
        self.assertEqual(perms["allow"], ["Bash(ls *)"])

    def test_prune_allows_matches_whole_commands(self):
        allow = ["Bash(git push origin main)", "Bash(git status *)", "Bash(sh)",
                 "Bash(shellcheck *)", "Bash(rmdir x)", "Bash(security find-generic-password *)",
                 "Bash(security list-keychains)", "Read(~/notes/**)"]
        self.assertEqual(settings.prune_allows(allow),
                         ["Bash(git status *)", "Bash(shellcheck *)", "Bash(rmdir x)",
                          "Bash(security list-keychains)", "Read(~/notes/**)"])

    def test_idempotent(self):
        self.write({"theme": "dark", "permissions": {"allow": ["Bash(sudo *)"]}})
        self.run_cli("20260101-000000")
        first = self.file.read_bytes()
        self.run_cli("20260101-000001")
        self.assertEqual(self.file.read_bytes(), first)
        second_backup = self.home / ".claude/pack/backups/20260101-000001/.claude/settings.json"
        self.assertEqual(second_backup.read_bytes(), first)

    def test_backup_before_write(self):
        original = '{ "theme":   "dark" }\n'
        self.write(original, raw=True)
        self.run_cli("20260102-030405")
        bak = self.home / ".claude/pack/backups/20260102-030405/.claude/settings.json"
        self.assertEqual(bak.read_text(), original)

    def test_same_stamp_does_not_clobber_backup(self):
        original = '{"theme": "dark"}'
        self.write(original, raw=True)
        self.run_cli("20260102-030405")
        self.run_cli("20260102-030405")
        bak = self.home / ".claude/pack/backups/20260102-030405/.claude/settings.json"
        self.assertEqual(bak.read_text(), original)

    def test_no_backup_when_no_file(self):
        self.assertIsNone(backup.backup(self.file, "x"))

    def test_invalid_json_untouched(self):
        bad = '{\n  // my notes\n  "theme": "dark"\n}\n'
        self.write(bad, raw=True)
        r = self.run_cli("20260103-000000")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.file.read_text(), bad)
        bak = self.home / ".claude/pack/backups/20260103-000000/.claude/settings.json"
        self.assertEqual(bak.read_text(), bad)
        self.assertNotIn(str(self.home), r.stdout + r.stderr)
        self.assertNotIn("settings.json", r.stdout + r.stderr)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1)

    def test_non_object_json_untouched(self):
        self.write("[1, 2]", raw=True)
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.file.read_text(), "[1, 2]")

    def test_paths_prefer_pack_home_then_home(self):
        self.assertEqual(paths.home(), self.home)
        del os.environ["PACK_HOME"]
        try:
            self.assertEqual(paths.home(), Path(os.environ["HOME"]))
        finally:
            os.environ["PACK_HOME"] = str(self.home)


if __name__ == "__main__":
    unittest.main()
