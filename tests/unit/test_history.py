from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import history, state, workspace

BIN = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin"


class HistoryTest(unittest.TestCase):
    """`astelier-history`: saved versions read and restored without raw history commands."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        empty = self.base / "empty-gitconfig"
        empty.write_text("")
        self.env = {"GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1",
                    "ASTELIER_HOME": str(self.base / "home")}
        saved = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.addCleanup(lambda: [os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)
                                 for k, v in saved.items()])
        self.root = self.base / "Ana's Tools"
        workspace.init(self.root, "Ana")
        state.record_step("workspace", 1, str(self.root))
        self.vault = self.root / workspace.VAULT_NAME
        self.timer = self.root / "timer" / "index.html"
        self.timer.parent.mkdir()
        self.timer.write_text("v1")
        workspace.checkpoint(self.root, "Add the timer")
        self.timer.write_text("v2")
        workspace.checkpoint(self.root, "Make the title bigger")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True,
                              capture_output=True, text=True).stdout

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(BIN / "astelier-history"), *args],
                              capture_output=True, text=True, env=dict(os.environ))

    def versions(self):
        return [line.split(" ", 1)[0] for line in history.log(self.root).splitlines()]

    def test_log_newest_first_with_times_and_labels(self):
        lines = history.log(self.root).splitlines()
        self.assertEqual([l.split(" ", 4)[4] for l in lines],
                         ["Make the title bigger", "Add the timer", "Set up your workspace"])
        self.assertRegex(lines[0], r"^[0-9a-f]{7,} \w{3} \d{4}-\d\d-\d\d \d\d:\d\d ")
        self.assertEqual(len(history.log(self.root, count=2).splitlines()), 2)
        self.assertEqual(history.log(self.root, since="2000-01-01").count("\n"), 3)
        self.assertEqual(history.log(self.root, since="2030-06-01"), "")

    def test_status_splits_team_notes_from_work(self):
        self.assertEqual(history.unsaved(self.root), ([], []))
        (self.root / ".team" / "notes.md").write_text("changed")
        self.assertEqual(history.unsaved(self.root), ([], [".team/notes.md"]))
        self.timer.write_text("v3")
        (self.root / "new tool").mkdir()
        (self.root / "new tool" / "a.html").write_text("x")
        outside, team = history.unsaved(self.root)
        self.assertEqual(sorted(outside), ["new tool/a.html", "timer/index.html"])
        r = self.run_cli("status")
        self.assertEqual(r.returncode, 0)
        self.assertTrue(r.stdout.startswith("Unsaved changes outside the team notes and vault: yes\n"
                                            "Unsaved changes in the team notes or vault: yes\n"))

    def test_restore_whole_workspace_keeps_team_notes(self):
        first = self.versions()[2]
        (self.root / ".team" / "notes.md").write_text("now")
        history.restore(self.root, first)
        self.assertFalse(self.timer.exists())
        self.assertEqual((self.root / ".team" / "notes.md").read_text(), "now")
        self.assertEqual(history.diff(self.root, first), "")

    def test_restore_whole_workspace_keeps_the_vault(self):
        first = self.versions()[2]
        note = self.vault / "Research" / "2026-12-15-pricing.md"
        note.write_text("# Pricing\nReply: pasted")
        guidelines = self.vault / "Design guidelines.md"
        guidelines.write_text("edited")
        outside, kept = history.unsaved(self.root)
        self.assertEqual((outside, sorted(kept)),
                         ([], ["My Astelier/Design guidelines.md",
                               "My Astelier/Research/2026-12-15-pricing.md"]))
        history.restore(self.root, first)
        self.assertFalse(self.timer.exists())
        self.assertEqual(note.read_text(), "# Pricing\nReply: pasted")
        self.assertEqual(guidelines.read_text(), "edited")
        self.assertEqual(history.diff(self.root, first), "")

    def test_restore_after_research_was_saved_keeps_it(self):
        note = self.vault / "Research" / "2026-12-15-pricing.md"
        note.write_text("one")
        workspace.checkpoint(self.root, "Add research")
        note.write_text("two")
        workspace.checkpoint(self.root, "Paste the reply")
        history.restore(self.root, self.versions()[3])
        self.assertEqual(note.read_text(), "two")
        self.assertNotIn("Research", history.diff(self.root, self.versions()[3]))

    def test_a_renamed_vault_is_kept_and_its_old_name_never_comes_back(self):
        first = self.versions()[2]
        renamed = self.root / "Studio Notes"
        self.vault.rename(renamed)
        (renamed / "Research" / "idea.md").write_text("mine")
        # Unsaved, both the old name (gone) and the new one count as the vault.
        outside, kept = history.unsaved(self.root)
        self.assertEqual(outside, [])
        self.assertTrue(any(p.startswith("My Astelier/") for p in kept))
        self.assertTrue(any(p.startswith("Studio Notes/") for p in kept))
        workspace.checkpoint(self.root, "Renamed the vault")
        history.restore(self.root, first)
        self.assertFalse(self.vault.exists())
        self.assertEqual((renamed / "Research" / "idea.md").read_text(), "mine")
        self.assertFalse(self.timer.exists())
        self.assertEqual(history.diff(self.root, first), "")
        self.assertEqual(history.kept(self.root, first), (".team", "My Astelier", "Studio Notes"))

    def test_kept_folders_match_any_letter_case(self):
        first = self.versions()[2]
        upper = self.root / "MY ASTELIER" / "Research"
        (upper / "note.md").write_text("mine")
        outside, kept = history.unsaved(self.root)
        self.assertEqual(outside, [])
        self.assertTrue(kept)
        history.restore(self.root, first)
        self.assertEqual((upper / "note.md").read_text(), "mine")
        self.assertNotIn("note.md", history.diff(self.root, first))
        for tool in ("my astelier", "MY ASTELIER", ".TEAM", "tools"):
            with self.assertRaises(history.Refused, msg=tool):
                history.restore(self.root, self.versions()[1], tool)

    def test_restore_one_tool(self):
        added = self.versions()[1]
        (self.root / "Home.html").write_text("changed")
        workspace.checkpoint(self.root, "Change home")
        r = self.run_cli("restore", added, "--tool", "timer")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertEqual(self.timer.read_text(), "v1")
        self.assertEqual((self.root / "Home.html").read_text(), "changed")

    def test_restore_one_tool_in_the_tools_folder(self):
        lamp = self.root / "Tools" / "lamp" / "index.html"
        lamp.parent.mkdir()
        lamp.write_text("one")
        workspace.checkpoint(self.root, "Add the lamp")
        added = self.versions()[0]
        for name in ("Tools/lamp", "tools/lamp/"):
            lamp.write_text("two")
            workspace.checkpoint(self.root, "Change the lamp")
            history.restore(self.root, added, name)
            self.assertEqual(lamp.read_text(), "one", name)
            workspace.checkpoint(self.root, "Went back")
        self.assertEqual(self.timer.read_text(), "v2")

    def test_restore_refuses_while_work_is_unsaved(self):
        self.timer.write_text("unsaved")
        r = self.run_cli("restore", self.versions()[1])
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "There are unsaved changes, so nothing was changed; "
                                   "save them first.\n")
        self.assertEqual(self.timer.read_text(), "unsaved")

    def test_restore_refuses_bad_versions_and_tools(self):
        for version in ("-p", "nope", "--source=HEAD"):
            r = self.run_cli("restore", version)
            self.assertEqual(r.returncode, 2, version)
        for tool in ("..", ".team", "My Astelier", "My Astelier/", "Tools", "../x", "a/b",
                     "Tools/a/b", "Tools/..", "Tools/-x", ".git", "-x"):
            with self.assertRaises(history.Refused, msg=tool):
                history.restore(self.root, self.versions()[1], tool)
        with self.assertRaises(history.Refused):
            history.restore(self.root, self.versions()[2], "timer")
        self.assertEqual(self.timer.read_text(), "v2")

    def test_diff_lists_changed_files_outside_team(self):
        (self.root / ".team" / "notes.md").write_text("now")
        out = history.diff(self.root, self.versions()[1])
        self.assertIn("timer/index.html", out)
        self.assertNotIn(".team", out)
        self.assertNotIn("+v2", out)
        self.timer.write_text("v3")
        r = self.run_cli("diff", "HEAD", "--full")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("-v2", r.stdout)
        self.assertIn("+v3", r.stdout)

    def test_refuses_unsafe_config(self):
        self.git("config", "--local", "diff.x.textconv", "touch x")
        for args in (("log",), ("status",), ("diff", "HEAD"), ("restore", "HEAD")):
            r = self.run_cli(*args)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn("history settings looks wrong", r.stdout)

    def test_cli_without_workspace(self):
        state.write({**state.read(), "workspace": ""})
        r = self.run_cli("log")
        self.assertEqual((r.returncode, r.stdout), (2, "Your workspace isn't set up yet.\n"))

    def test_cli_unknown_command_is_plain(self):
        r = self.run_cli("push")
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (2, "That isn't something the history helper does.\n", ""))


if __name__ == "__main__":
    unittest.main()
