from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import NAME, paths, profile

from . import fake_app

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin" / "astelier-setup"
BLOCK = f"<!-- {NAME}:start -->\n@~/.claude/{NAME}/profile.md\n<!-- {NAME}:end -->\n"


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))
        self.claude_md = self.home / ".claude" / "CLAUDE.md"

    def cli(self, *args):
        env = dict(os.environ, ASTELIER_HOME=str(self.home), ASTELIER_STAMP="20260101-000000")
        return subprocess.run([sys.executable, "-I", str(SCRIPT), "profile", *args],
                              capture_output=True, text=True, env=env)

    def sample(self, **kw):
        base = dict(name="Ana", tone="casual", explain="a-little",
                    interests=["furniture", "lighting"], workspace="Ana's Tools")
        base.update(kw)
        return profile.Profile(**base)

    def test_block_added_once(self):
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.write_text("# My notes\n\nKeep it short.\n")
        profile.write(self.sample(), "s1")
        profile.write(self.sample(name="Ben"), "s2")
        text = self.claude_md.read_text()
        self.assertTrue(text.startswith("# My notes\n\nKeep it short.\n"))
        self.assertEqual(text.count(f"<!-- {NAME}:start -->"), 1)
        self.assertEqual(text.count(f"<!-- {NAME}:end -->"), 1)
        self.assertIn(BLOCK, text)

    def test_creates_claude_md_with_only_block(self):
        profile.write(self.sample(), "s1")
        self.assertEqual(self.claude_md.read_text(), BLOCK)

    def test_profile_md_prose(self):
        profile.write(self.sample(), "s1")
        text = (paths.astelier_dir() / "profile.md").read_text()
        self.assertIn("You're working with Ana.", text)
        self.assertIn("Tone: casual.", text)
        self.assertIn("furniture, lighting", text)

    def test_omitted_flags_keep_previous(self):
        self.assertEqual(self.cli("--name", "Ana", "--tone", "casual").returncode, 0)
        self.assertEqual(self.cli("--interest", "furniture", "--interest", "lighting").returncode, 0)
        p = profile.read()
        self.assertEqual((p.name, p.tone), ("Ana", "casual"))
        self.assertEqual(p.interests, ["furniture", "lighting"])
        self.assertEqual(self.cli("--explain", "teach-me").returncode, 0)
        p = profile.read()
        self.assertEqual((p.name, p.explain, p.interests), ("Ana", "teach-me", ["furniture", "lighting"]))

    def test_backup_before_claude_md_change(self):
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.write_text("original\n")
        profile.write(self.sample(), "s1")
        saved = paths.astelier_dir() / "backups" / "s1" / ".claude" / "CLAUDE.md"
        self.assertEqual(saved.read_text(), "original\n")

    def test_backup_of_previous_profile(self):
        profile.write(self.sample(), "s1")
        profile.write(self.sample(name="Ben"), "s2")
        saved = paths.astelier_dir() / "backups" / "s2" / ".claude" / NAME / "profile.md"
        self.assertIn("Ana", saved.read_text())

    def test_read_roundtrip(self):
        p = self.sample(name='Zoë "Z" <-->', tone="warm\nand brief", interests=["a, b", "--> c"],
                        workspace="Café")
        profile.write(p, "s1")
        got = profile.read()
        # Free text is saved as one line.
        self.assertEqual(got, profile.Profile("Zoë \"Z\" <-->", "warm and brief", "a-little",
                                              ["a, b", "--> c"], "Café"))

    def test_read_missing_is_none(self):
        self.assertIsNone(profile.read())

    def test_rejects_bad_explain(self):
        r = self.cli("--explain", "loads")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("just-do-it", r.stdout)
        self.assertFalse((paths.astelier_dir() / "profile.md").exists())

    def test_unreadable_claude_md_exits_2_unchanged(self):
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.write_bytes(b"\xff\xfe\x00bad")
        r = self.cli("--name", "Ana")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(str(self.home), r.stdout + r.stderr)
        self.assertEqual(self.claude_md.read_bytes(), b"\xff\xfe\x00bad")

    def test_symlinked_claude_md_survives(self):
        real = self.home / "dotfiles" / "CLAUDE.md"
        real.parent.mkdir(parents=True)
        real.write_text("mine\n")
        self.claude_md.parent.mkdir(parents=True)
        self.claude_md.symlink_to(real)
        profile.write(self.sample(), "s1")
        self.assertTrue(self.claude_md.is_symlink())
        self.assertIn(BLOCK, real.read_text())

    def test_free_text_capped_at_200(self):
        r = self.cli("--name", "A" * 500, "--tone", "t" * 300, "--interest", "i" * 250)
        self.assertEqual(r.returncode, 0, r.stdout)
        p = profile.read()
        self.assertEqual((len(p.name), len(p.tone), len(p.interests[0])), (200, 200, 200))

    def test_at_imports_neutralized(self):
        folder = self.home / "x @y"
        folder.mkdir()
        r = self.cli("--name", "@~/.ssh/id_rsa", "--tone", "calm @/etc/hosts",
                     "--interest", "@notes.md", "--workspace", str(folder))
        self.assertEqual(r.returncode, 0, r.stdout)
        text = profile.profile_path().read_text()
        self.assertNotIn("@", text)
        p = profile.read()
        self.assertFalse(any(v.startswith("@") or " @" in v
                             for v in (p.name, p.tone, *p.interests)))
        self.assertEqual(p.workspace, str(folder.resolve()))  # kept resolved, only escaped

    def test_cli_success_message_has_no_path(self):
        r = self.cli("--name", "Ana")
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("/", r.stdout)


class PlanAndEditorTest(unittest.TestCase):
    """`--plan` (the friend's Claude plan) and `--editor` (the app notes and text open in)."""

    setUp = ProfileTest.setUp
    cli = ProfileTest.cli
    sample = ProfileTest.sample

    def app(self, name):
        return fake_app(self.home / "Applications", name)

    def test_plan_saved_and_changed_on_rerun(self):
        self.assertEqual(self.cli("--name", "Ana").returncode, 0)
        self.assertEqual(profile.read().plan, "")
        for plan in profile.PLANS:
            r = self.cli("--plan", plan)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual(profile.read().plan, plan)
        self.assertEqual(profile.read().name, "Ana")
        text = (paths.astelier_dir() / "profile.md").read_text()
        self.assertIn("Their Claude plan: not sure which.", text)

    def test_plan_must_be_known(self):
        for bad in ("Pro", "team", ""):
            r = self.cli("--plan", bad)
            self.assertEqual(r.returncode, 2, bad)
            self.assertEqual(r.stdout, "The plan can be pro, max, work or unsure.\n")
        self.assertIsNone(profile.read())

    def test_plan_prose(self):
        for plan, prose in (("pro", "Pro"), ("max", "Max"), ("work", "through their work")):
            profile.write(self.sample(plan=plan), "s1")
            self.assertIn(f"Their Claude plan: {prose}.",
                          (paths.astelier_dir() / "profile.md").read_text())

    def test_editor_must_be_an_installed_app(self):
        self.app("Notely")
        r = self.cli("--editor", "Notely")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(profile.read().editor, "Notely")
        self.assertIn("They read notes and text in Notely.",
                      (paths.astelier_dir() / "profile.md").read_text())
        for bad in ("Nope", "../Notely", "Notely.app", "/Applications/Notely", ""):
            r = self.cli("--editor", bad)
            self.assertEqual(r.returncode, 2, bad)
            self.assertEqual(r.stdout, "That app isn't installed on this Mac, so nothing was "
                                       "changed.\n", bad)
        self.assertEqual(profile.read().editor, "Notely")

    def test_editor_refuses_apps_that_run_files(self):
        self.app("Terminal")
        self.app("Ghostty")
        for bad in ("Terminal", "terminal.app", "Ghostty", "Script Editor", "Shortcuts"):
            r = self.cli("--editor", bad)
            self.assertEqual((r.returncode, r.stdout),
                             (2, "That app runs the files it opens, so notes can't open in "
                                 "it; nothing was changed.\n"), bad)
        self.assertIsNone(profile.read())

    def test_editor_refuses_a_renamed_runner(self):
        fake_app(self.home / "Applications", "Notes Plus", "com.apple.Terminal")
        r = self.cli("--editor", "Notes Plus")
        self.assertEqual((r.returncode, r.stdout),
                         (2, "That app can't be used for notes, so nothing was changed.\n"))
        self.assertIsNone(profile.read())

    def test_editor_textedit_is_found_in_system_apps(self):
        if not Path("/System/Applications/TextEdit.app").is_dir():
            self.skipTest("no TextEdit on this machine")
        self.assertEqual(self.cli("--editor", "TextEdit").returncode, 0)
        self.assertEqual(profile.read().editor, "TextEdit")

    def test_read_ignores_unknown_plan(self):
        profile.write(self.sample(plan="max", editor="Obsidian"), "s1")
        p = paths.astelier_dir() / "profile.md"
        p.write_text(p.read_text().replace('"plan": "max"', '"plan": "gold"'))
        got = profile.read()
        self.assertEqual((got.plan, got.editor), ("", "Obsidian"))


if __name__ == "__main__":
    unittest.main()
