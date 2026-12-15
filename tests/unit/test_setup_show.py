from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import NAME, profile

from . import fake_app

SYSTEM_OBSIDIAN = "yes" if Path("/Applications/Obsidian.app").is_dir() else "no"
SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin" / "astelier-setup"


class SetupShowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))
        self.claude_md = self.home / ".claude" / "CLAUDE.md"
        self.folder = self.home / "Ana's Tools Café"
        self.folder.mkdir()

    def show(self, cwd=None):
        env = dict(os.environ, ASTELIER_HOME=str(self.home))
        return subprocess.run([sys.executable, "-I", str(SCRIPT), "show"], capture_output=True,
                              text=True, env=env, cwd=str(cwd or self.folder))

    def test_fresh_home(self):
        r = self.show()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout, f"No saved choices yet.\nObsidian installed: {SYSTEM_OBSIDIAN}\n"
                                   "No notes of their own for Claude.\n")

    def test_saved_choices_listed(self):
        profile.write(profile.Profile("Ana", "casual", "teach-me", ["lighting", "furniture"],
                                      str(self.folder)), "20260101-000000")
        r = self.show()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Saved name: Ana\nSaved tone: casual\nSaved explaining: teach-me\n"
                      "Saved interests: lighting; furniture\n", r.stdout)
        # The pack's own import block isn't the friend's notes.
        self.assertIn("No notes of their own for Claude.\n", r.stdout)

    def test_plan_and_editor_listed(self):
        profile.write(profile.Profile("Ana", plan="work", editor="Obsidian"), "20260101-000000")
        out = self.show().stdout
        self.assertIn("Saved plan: work\nSaved notes app: Obsidian\n", out)

    @unittest.skipIf(SYSTEM_OBSIDIAN == "yes", "Obsidian is installed for everyone here")
    def test_obsidian_installed_reported(self):
        self.assertIn("Obsidian installed: no\n", self.show().stdout)
        fake_app(self.home / "Applications", "Obsidian")
        self.assertIn("Obsidian installed: yes\n", self.show().stdout)

    def test_own_notes_shown_without_astelier_block(self):
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.write_text("Call me Sam. Be formal.\n")
        profile.write(profile.Profile(name="Sam"), "20260101-000000")
        out = self.show().stdout
        self.assertIn("Their own notes for Claude:\nCall me Sam. Be formal.\n", out)
        self.assertNotIn(f"{NAME}:start", out)

    def test_long_notes_cut_short(self):
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.write_text("x" * 5000)
        out = self.show().stdout
        self.assertIn("x" * 4000 + "\n(cut short)\n", out)
        self.assertNotIn("x" * 4001, out)

    def test_icloud_folder_flagged(self):
        synced = self.home / "Documents" / "Tools"
        synced.mkdir(parents=True)
        self.assertIn("This folder may be synced by iCloud.", self.show(cwd=synced).stdout)
        self.assertNotIn("iCloud", self.show().stdout)

    def test_unreadable_notes_reported_plainly(self):
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.write_bytes(b"\xff\xfe bad")
        r = self.show()
        self.assertEqual(r.returncode, 0)
        self.assertIn("Their notes for Claude couldn't be read.", r.stdout)


if __name__ == "__main__":
    unittest.main()
