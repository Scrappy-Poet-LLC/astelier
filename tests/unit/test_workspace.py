from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import workspace

BIN = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin"


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        # Keep the developer's global git config (and signing) out of the tests.
        empty = self.base / "empty-gitconfig"
        empty.write_text("")
        self.env = {"GIT_CONFIG_GLOBAL": str(empty), "GIT_CONFIG_NOSYSTEM": "1",
                    "ASTELIER_HOME": str(self.base / "home")}
        saved = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.addCleanup(lambda: [os.environ.pop(k) if v is None else os.environ.__setitem__(k, v)
                                 for k, v in saved.items()])
        self.root = self.base / "Workspace"

    def git(self, *args, root=None):
        return subprocess.run(["git", "-C", str(root or self.root), *args], check=True,
                              capture_output=True, text=True).stdout

    def log(self, root=None):
        return self.git("log", "--format=%s", root=root).splitlines()

    def test_checkpoint_skips_workspace_git_hooks(self):
        workspace.init(self.root, "Ana")
        marker = self.base / "hook-ran"
        hook = self.root / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(parents=True, exist_ok=True)
        hook.write_text(f"#!/bin/sh\ntouch '{marker}'\nexit 1\n")
        hook.chmod(0o755)
        (self.root / "note.txt").write_text("hi")
        self.assertTrue(workspace.checkpoint(self.root, "Add a note"))
        self.assertFalse(marker.exists())
        self.assertEqual(self.log()[0], "Add a note")

    def test_checkpoint_refuses_config_that_runs_code(self):
        workspace.init(self.root, "Ana")
        before = self.log()
        marker = self.base / "filter-ran"
        self.git("config", "--local", "filter.x.clean", f"touch '{marker}'; cat")
        (self.root / ".gitattributes").write_text("* filter=x\n")
        (self.root / "note.txt").write_text("hi")
        with self.assertRaises(workspace.UnsafeGitConfig):
            workspace.checkpoint(self.root, "Add a note")
        self.assertFalse(marker.exists())
        self.assertEqual(self.log(), before)

    def assert_refused(self):
        before = self.log()
        (self.root / "note.txt").write_text("hi")
        with self.assertRaises(workspace.UnsafeGitConfig):
            workspace.checkpoint(self.root, "Add a note")
        self.assertEqual(self.log(), before)

    def test_checkpoint_refuses_worktree_scope_config(self):
        workspace.init(self.root, "Ana")
        marker = self.base / "filter-ran"
        self.git("config", "extensions.worktreeConfig", "true")
        self.git("config", "--worktree", "filter.x.clean", f"touch '{marker}'; cat")
        (self.root / ".gitattributes").write_text("* filter=x\n")
        self.assert_refused()
        self.assertFalse(marker.exists())

    def test_checkpoint_refuses_include(self):
        workspace.init(self.root, "Ana")
        extra = self.base / "extra.gitconfig"
        extra.write_text("[user]\n\tname = Someone\n")
        self.git("config", "include.path", str(extra))
        self.assert_refused()

    def test_checkpoint_ignores_global_config(self):
        workspace.init(self.root, "Ana")
        marker = self.base / "global-filter-ran"
        Path(os.environ["GIT_CONFIG_GLOBAL"]).write_text(
            f"[filter \"x\"]\n\tclean = touch '{marker}'; cat\n")
        (self.root / ".gitattributes").write_text("* filter=x\n")
        self.assertTrue(workspace.checkpoint(self.root, "Add attributes"))
        self.assertFalse(marker.exists())

    def test_fresh_workspace_config_is_allowed(self):
        workspace.init(self.root, "Ana")
        (self.root / "note.txt").write_text("hi")
        self.assertTrue(workspace.checkpoint(self.root, "Add a note"))

    def test_init_creates_layout_and_first_checkpoint(self):
        workspace.init(self.root, "Ana")
        vault = self.root / "My Astelier"
        for rel in (".gitignore", "CLAUDE.md", "Home.html", "design-system/tokens.css",
                    ".team/notes.md", ".team/usage-log.md", "My Astelier/Research/README.md",
                    "My Astelier/Design guidelines.md"):
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertTrue((self.root / "Tools").is_dir())
        for gone in ("Research", "design-system/guidelines.md", ".obsidian"):
            self.assertFalse((self.root / gone).exists(), gone)
        self.assertEqual((vault / "Design guidelines.md").read_text(), "# Design guidelines\n")
        readme = (vault / "Research/README.md").read_text()
        self.assertTrue(readme.startswith("# Research\n"))
        self.assertNotIn("git", readme.lower())
        self.assertNotIn("Research", (self.root / "Home.html").read_text())
        tracked = self.git("ls-files").splitlines()
        self.assertIn("My Astelier/Research/README.md", tracked)
        self.assertEqual(self.log(), ["Set up your workspace"])
        self.assertEqual(self.git("config", "user.name").strip(), "Ana")
        self.assertEqual(self.git("config", "user.email").strip(), "workspace@localhost")
        self.assertEqual(self.git("status", "--porcelain"), "")
        notes = (self.root / ".team/notes.md").read_text()
        self.assertTrue(notes.startswith("# Notes\n## Now\nWorking on: (nothing yet)\nNext step: (none yet)\nUpdated: 20"))
        self.assertTrue(notes.endswith("## Loops\n## Last staff meeting: never\n"))
        self.assertEqual((self.root / ".team/usage-log.md").read_text(), "# Usage limits hit\n")
        home = (self.root / "Home.html").read_text()
        self.assertIn("<title>Ana&#x27;s tools</title>", home)
        self.assertIn("<!-- tools:start -->", home)
        self.assertIn("<!-- tools:end -->", home)
        self.assertIn("design-system/tokens.css", home)
        self.assertNotIn("git", home.lower())
        self.assertIsNotNone(workspace.read_id(self.root))
        self.assertIn(".team/workspace-id", tracked)
        # The vault holds only its id among Obsidian's settings: nothing to hide.
        self.assertEqual([p.name for p in (vault / ".obsidian").iterdir()], ["astelier-vault.json"])
        self.assertIn("My Astelier/.obsidian/astelier-vault.json", tracked)
        vault_id = workspace.read_vault_id(vault)
        self.assertRegex(vault_id or "", r"^[0-9a-f]{32}$")
        self.assertNotEqual(vault_id, workspace.read_id(self.root))
        self.assertEqual(workspace.find_vault(self.root), vault)
        self.assertEqual(workspace.find_vault(self.root, vault_id), vault)
        self.assertIsNone(workspace.find_vault(self.root, "0" * 32))
        (vault / ".obsidian/workspace.json").write_text("{}")
        (vault / ".obsidian/workspace-mobile.json").write_text("{}")
        (vault / ".obsidian/cache").write_text("x")
        self.assertEqual(self.git("status", "--porcelain"), "")
        (vault / ".obsidian/app.json").write_text("{}")
        self.assertIn("app.json", self.git("status", "--porcelain"))
        self.assertNotIn("git", (self.root / "CLAUDE.md").read_text().lower().replace("gitignore", ""))

    def test_tools_data_folders_and_secrets_stay_out(self):
        workspace.init(self.root, "Ana")
        data = self.root / "Tools" / "lamp" / "data"
        data.mkdir(parents=True)
        (data / "secrets.txt").write_text("key")
        (data / "log.json").write_text("{}")
        (self.root / "Tools" / "lamp" / "index.html").write_text("hi")
        (self.root / "Tools" / "lamp" / "secrets.txt").write_text("key")
        (self.root / "Tools" / "lamp" / "deploy.pem").write_text("key")
        (self.root / "Tools" / "lamp" / ".env").write_text("KEY=1")
        self.assertTrue(workspace.checkpoint(self.root, "Add the lamp"))
        tracked = self.git("ls-files").splitlines()
        self.assertEqual([t for t in tracked if t.startswith("Tools/")], ["Tools/lamp/index.html"])
        self.assertTrue(set(workspace.PROTECTED) <= set(workspace._template_ignore_lines()))

    def test_checkpoint_fixes_an_old_ignore_file_before_saving(self):
        workspace.init(self.root, "Ana")
        (self.root / ".gitignore").write_text("*/data/\n.DS_Store")
        self.git("commit", "-qam", "An older ignore file")
        data = self.root / "Tools" / "lamp" / "data"
        data.mkdir(parents=True)
        (data / "secrets.txt").write_text("key")
        (data / "log.json").write_text("{}")
        (self.root / "Tools" / "lamp" / "index.html").write_text("hi")
        self.assertTrue(workspace.checkpoint(self.root, "Add the lamp"))
        tracked = self.git("ls-files").splitlines()
        self.assertFalse(any("/data/" in t for t in tracked), tracked)
        lines = (self.root / ".gitignore").read_text().splitlines()
        self.assertEqual(lines[:2], ["*/data/", ".DS_Store"])
        for line in workspace.PROTECTED:
            self.assertIn(line, lines)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_rerun_adds_missing_template_lines_and_saves_them(self):
        workspace.init(self.root, "Ana")
        (self.root / ".gitignore").write_text("node_modules/\n")
        self.git("commit", "-qam", "An older ignore file")
        workspace.init(self.root, "Ana")
        lines = (self.root / ".gitignore").read_text().splitlines()
        self.assertEqual(lines, list(workspace._template_ignore_lines()))
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_checkpoint_refuses_a_linked_ignore_file(self):
        workspace.init(self.root, "Ana")
        outside = self.base / "outside-ignore"
        outside.write_text("theirs\n")
        (self.root / ".gitignore").unlink()
        (self.root / ".gitignore").symlink_to(outside)
        (self.root / "note.txt").write_text("hi")
        with self.assertRaises(workspace.UnsafeGitConfig):
            workspace.checkpoint(self.root, "Add a note")
        self.assertEqual(outside.read_text(), "theirs\n")
        self.assertEqual(self.log(), ["Set up your workspace"])

    def test_rerun_keeps_a_renamed_vault(self):
        workspace.init(self.root, "Ana")
        vault_id = workspace.read_vault_id(self.root / "My Astelier")
        (self.root / "My Astelier").rename(self.root / "Studio")
        (self.root / "Studio" / "Design guidelines.md").unlink()
        workspace.init(self.root, "Ana")
        self.assertFalse((self.root / "My Astelier").exists())
        self.assertTrue((self.root / "Studio" / "Design guidelines.md").is_file())
        self.assertEqual(workspace.read_vault_id(self.root / "Studio"), vault_id)

    def test_rerun_with_a_copied_vault_makes_no_new_vault(self):
        workspace.init(self.root, "Ana")
        vault = self.root / "My Astelier"
        shutil.copytree(vault, self.root / "Archive")
        vault.rename(self.root / "Studio")
        self.assertIsNone(workspace.find_vault(self.root))
        self.assertEqual(workspace.find_vault(self.root, None, "Studio"), self.root / "Studio")
        workspace.init(self.root, "Ana", "Studio")
        self.assertFalse((self.root / "My Astelier").exists())
        self.assertEqual(sorted(p.name for p in workspace.vaults(self.root)), ["Archive", "Studio"])
        for bad in ("..", "Studio/../Archive", ""):
            self.assertIsNone(workspace.find_vault(self.root, None, bad), bad)

    def test_a_linked_or_unreadable_vault_id_is_not_a_vault(self):
        workspace.init(self.root, "Ana")
        vault = self.root / "My Astelier"
        id_file = vault / ".obsidian" / "astelier-vault.json"
        real = id_file.read_text()
        elsewhere = self.base / "elsewhere"
        (elsewhere / ".obsidian").mkdir(parents=True)
        (elsewhere / ".obsidian" / "astelier-vault.json").write_text(real)
        (self.root / "Link").symlink_to(elsewhere, target_is_directory=True)
        self.assertEqual(workspace.vaults(self.root), [vault])
        for bad in ("not json", '{"id": "short"}', '["x"]', '{"id": 7}'):
            id_file.write_text(bad)
            self.assertIsNone(workspace.find_vault(self.root), bad)
        id_file.unlink()
        id_file.symlink_to(elsewhere / ".obsidian" / "astelier-vault.json")
        self.assertIsNone(workspace.read_vault_id(vault))

    def test_init_twice_keeps_history(self):
        workspace.init(self.root, "Ana")
        (self.root / "CLAUDE.md").write_text("mine\n")
        (self.root / "Home.html").unlink()
        before = (self.root / ".team/notes.md").read_text()
        workspace.init(self.root, "Ana")
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "mine\n")
        self.assertEqual((self.root / ".team/notes.md").read_text(), before)
        # Home.html was missing, so it comes back as a second checkpoint; rerun adds nothing more.
        workspace.init(self.root, "Ana")
        self.assertEqual(len(self.log()), 2)

    def test_init_twice_unchanged_has_one_checkpoint(self):
        workspace.init(self.root, "Ana")
        workspace.init(self.root, "Ana")
        self.assertEqual(self.log(), ["Set up your workspace"])

    def test_path_with_spaces_and_unicode(self):
        root = self.base / "Ana's Tools" / "Café"
        workspace.init(root, "Ana")
        self.assertEqual(self.log(root), ["Set up your workspace"])
        (root / "Lamp Finder").mkdir()
        (root / "Lamp Finder" / "index.html").write_text("hi")
        self.assertTrue(workspace.checkpoint(root, "Add Lamp Finder: it's here"))
        self.assertEqual(self.log(root)[0], "Add Lamp Finder: it's here")

    def test_data_folders_ignored(self):
        workspace.init(self.root, "Ana")
        data = self.root / "Lamp Finder" / "data"
        data.mkdir(parents=True)
        (data / "x.csv").write_text("a,b\n")
        (self.root / "Lamp Finder" / "index.html").write_text("hi")
        self.assertTrue(workspace.checkpoint(self.root, "Add lamp finder"))
        tracked = self.git("ls-files").splitlines()
        self.assertIn("Lamp Finder/index.html", tracked)
        self.assertFalse(any("x.csv" in t for t in tracked))

    def test_init_resumes_interrupted_run_without_checkpoint(self):
        workspace.init(self.root, "Ana")
        self.git("update-ref", "-d", "HEAD")
        self.git("reset", "-q")
        workspace.init(self.root, "Ana")
        self.assertEqual(self.log(), ["Set up your workspace"])

    def test_init_adopts_existing_tools_leaving_large_files_and_media_out(self):
        (self.root / "Lamp Finder").mkdir(parents=True)
        (self.root / "Lamp Finder" / "index.html").write_text("<h1>Lamps</h1>")
        (self.root / "Lamp Finder" / "photo.png").write_bytes(b"png")
        (self.root / "Footage").mkdir()
        (self.root / "Footage" / "walkthrough [final].MOV").write_bytes(b"m")
        (self.root / "Archive.zip").write_bytes(b"z")
        (self.root / "#render.psd").write_bytes(b"p")
        big = self.root / "Lamp Finder" / "big model.obj3"
        with open(big, "wb") as f:
            f.truncate(workspace.LARGE_BYTES + 1)
        left_out = workspace.init(self.root, "Ana")
        self.assertEqual(sorted(left_out), sorted([
            "#render.psd", "Archive.zip", "Footage/walkthrough [final].MOV",
            "Lamp Finder/big model.obj3"]))
        tracked = self.git("ls-files").splitlines()
        self.assertIn("Lamp Finder/index.html", tracked)
        self.assertIn("Lamp Finder/photo.png", tracked)
        for rel in left_out:
            self.assertNotIn(rel, tracked)
            self.assertTrue((self.root / rel).exists(), rel)
        self.assertEqual(self.log(), ["Set up your workspace"])
        self.assertEqual(self.git("status", "--porcelain"), "")
        # A rerun finds nothing new and writes the ignore list only once.
        ignore = (self.root / ".gitignore").read_text()
        self.assertEqual(workspace.init(self.root, "Ana"), [])
        self.assertEqual((self.root / ".gitignore").read_text(), ignore)

    def test_large_files_added_after_setup_are_saved_as_usual(self):
        workspace.init(self.root, "Ana")
        (self.root / "clip.mov").write_bytes(b"m")
        self.assertEqual(workspace.init(self.root, "Ana"), [])
        self.assertTrue(workspace.checkpoint(self.root, "Add a clip"))
        self.assertIn("clip.mov", self.git("ls-files").splitlines())

    def test_init_keeps_their_own_ignore_rules(self):
        self.root.mkdir()
        (self.root / ".gitignore").write_text("secret-notes/")
        (self.root / "clip.mov").write_bytes(b"m")
        workspace.init(self.root, "Ana")
        ignore = (self.root / ".gitignore").read_text()
        self.assertTrue(ignore.startswith("secret-notes/\n"))
        self.assertIn("/clip.mov", ignore)
        self.assertNotIn("clip.mov", self.git("ls-files").splitlines())

    def test_init_over_existing_repository_sets_missing_identity(self):
        self.root.mkdir()
        self.git("init", "-q")
        (self.root / "tool.html").write_text("hi")
        workspace.init(self.root, "Ana")
        self.assertEqual(self.git("config", "--local", "user.name").strip(), "Ana")
        self.assertEqual(self.git("config", "--local", "user.email").strip(), "workspace@localhost")
        self.assertEqual(self.log(), ["Set up your workspace"])

    def test_init_over_existing_repository_keeps_its_identity(self):
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Ana B")
        self.git("config", "user.email", "ana@example.com")
        workspace.init(self.root, "Ana")
        self.assertEqual(self.git("config", "--local", "user.name").strip(), "Ana B")
        self.assertEqual(self.git("config", "--local", "user.email").strip(), "ana@example.com")

    def test_init_refuses_existing_repository_with_unsafe_config(self):
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "--local", "core.sshCommand", "touch x")
        with self.assertRaises(workspace.UnsafeGitConfig):
            workspace.init(self.root, "Ana")
        self.assertFalse((self.root / "Home.html").exists())

    def test_init_refuses_a_linked_ignore_file(self):
        outside = self.base / "outside.txt"
        outside.write_text("theirs\n")
        self.root.mkdir()
        (self.root / "clip.mov").write_bytes(b"m")
        (self.root / ".gitignore").symlink_to(outside)
        with self.assertRaises(workspace.LinkedPath):
            workspace.init(self.root, "Ana")
        self.assertEqual(outside.read_text(), "theirs\n")
        self.assertFalse((self.root / ".git").exists())
        self.assertFalse((self.root / "Home.html").exists())

    def test_init_refuses_a_linked_team_folder(self):
        outside = self.base / "elsewhere"
        outside.mkdir()
        self.root.mkdir()
        (self.root / ".team").symlink_to(outside, target_is_directory=True)
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "workspace",
                            str(self.root)], capture_output=True, text=True, env=dict(os.environ))
        self.assertEqual((r.returncode, r.stdout), (2, "Something in that folder is a shortcut "
                                                       "to another place, so nothing was done.\n"))
        self.assertEqual(list(outside.iterdir()), [])

    def test_init_refuses_linked_vault_and_tools_folders(self):
        for rel in ("My Astelier", "My Astelier/Research", "My Astelier/.obsidian", "Tools"):
            with self.subTest(rel=rel):
                outside = self.base / "elsewhere"
                outside.mkdir()
                root = self.base / "Linked"
                link = root / rel
                link.parent.mkdir(parents=True)
                link.symlink_to(outside, target_is_directory=True)
                with self.assertRaises(workspace.LinkedPath):
                    workspace.init(root, "Ana")
                self.assertEqual(list(outside.iterdir()), [])
                self.assertFalse((root / ".git").exists())
                shutil.rmtree(root)
                outside.rmdir()

    def test_init_refuses_a_linked_vault_file(self):
        outside = self.base / "outside.md"
        outside.write_text("theirs\n")
        (self.root / "My Astelier").mkdir(parents=True)
        (self.root / "My Astelier" / "Design guidelines.md").symlink_to(outside)
        with self.assertRaises(workspace.LinkedPath):
            workspace.init(self.root, "Ana")
        self.assertEqual(outside.read_text(), "theirs\n")

    def test_init_adopts_their_folders_keeping_them_in_place(self):
        (self.root / "Research").mkdir(parents=True)
        (self.root / "Research" / "mine.md").write_text("mine")
        (self.root / "My Astelier" / "Research").mkdir(parents=True)
        (self.root / "My Astelier" / "Research" / "README.md").write_text("their readme")
        (self.root / "lamp").mkdir()
        (self.root / "lamp" / "index.html").write_text("lamp")
        workspace.init(self.root, "Ana")
        self.assertEqual((self.root / "Research" / "mine.md").read_text(), "mine")
        self.assertFalse((self.root / "Research" / "README.md").exists())
        self.assertEqual((self.root / "My Astelier" / "Research" / "README.md").read_text(),
                         "their readme")
        self.assertEqual((self.root / "lamp" / "index.html").read_text(), "lamp")
        self.assertFalse((self.root / "Tools" / "lamp").exists())
        self.assertIsNotNone(workspace.find_vault(self.root))

    def test_adopting_a_folder_that_is_already_a_vault_leaves_its_settings_alone(self):
        (self.root / ".obsidian").mkdir(parents=True)
        (self.root / ".obsidian" / "app.json").write_text('{"mine": true}')
        workspace.init(self.root, "Ana")
        self.assertEqual([p.name for p in (self.root / ".obsidian").iterdir()], ["app.json"])
        self.assertEqual((self.root / ".obsidian" / "app.json").read_text(), '{"mine": true}')
        self.assertTrue((self.root / "My Astelier" / ".obsidian" / "astelier-vault.json").is_file())

    def test_init_refuses_a_dangling_link(self):
        self.root.mkdir()
        (self.root / "Home.html").symlink_to(self.base / "nowhere.html")
        with self.assertRaises(workspace.LinkedPath):
            workspace.init(self.root, "Ana")
        self.assertFalse((self.base / "nowhere.html").exists())

    def test_rerun_keeps_the_ids_and_their_obsidian_settings(self):
        vault = self.root / "My Astelier"
        (vault / ".obsidian").mkdir(parents=True)
        (vault / ".obsidian" / "app.json").write_text('{"mine": true}')
        (self.root / ".gitignore").write_text("mine/\n")
        workspace.init(self.root, "Ana")
        first = workspace.read_id(self.root)
        first_vault = workspace.read_vault_id(vault)
        workspace.init(self.root, "Ana")
        self.assertEqual(workspace.read_id(self.root), first)
        self.assertEqual(workspace.read_vault_id(vault), first_vault)
        self.assertEqual((vault / ".obsidian" / "app.json").read_text(), '{"mine": true}')
        ignore = (self.root / ".gitignore").read_text().splitlines()
        template = [l for l in (workspace.TEMPLATES / "gitignore").read_text().splitlines() if l]
        self.assertEqual(ignore, ["mine/", *template])

    def test_adopting_a_repository_with_saves_leaves_bulk_files_out(self):
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Ana")
        self.git("config", "user.email", "ana@example.com")
        (self.root / "tool.html").write_text("hi")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "My own save")
        (self.root / "clip.mov").write_bytes(b"m")
        self.assertEqual(workspace.init(self.root, "Ana"), ["clip.mov"])
        self.assertNotIn("clip.mov", self.git("ls-files").splitlines())
        self.assertIn("/clip.mov", (self.root / ".gitignore").read_text().splitlines())
        self.assertEqual(self.log(), ["Set up your workspace", "My own save"])
        # Later saves of the pack's own don't re-run the first-setup steps.
        (self.root / "later.mov").write_bytes(b"m")
        self.assertEqual(workspace.init(self.root, "Ana"), [])

    def test_adopting_a_folder_keeps_secrets_out(self):
        self.root.mkdir()
        (self.root / ".gitignore").write_text("secret-notes/\n")
        (self.root / ".env").write_text("KEY=1")
        (self.root / "Lamp" / "data").mkdir(parents=True)
        (self.root / "Lamp" / "data" / "secrets.txt").write_text("key")
        (self.root / "Lamp" / "index.html").write_text("hi")
        workspace.init(self.root, "Ana")
        tracked = self.git("ls-files").splitlines()
        self.assertNotIn(".env", tracked)
        self.assertNotIn("Lamp/data/secrets.txt", tracked)
        self.assertIn("Lamp/index.html", tracked)
        ignore = (self.root / ".gitignore").read_text().splitlines()
        for line in ("node_modules/", "**/data/", "**/secrets.txt", "**/.env", "**/*.key",
                     "**/*.pem", ".DS_Store", ".claude/settings.local.json",
                     "**/.obsidian/workspace*.json", "**/.obsidian/cache"):
            self.assertIn(line, ignore)
        self.assertEqual(ignore[0], "secret-notes/")

    def test_checkpoint_noop_returns_false(self):
        workspace.init(self.root, "Ana")
        self.assertFalse(workspace.checkpoint(self.root, "Nothing"))
        self.assertEqual(len(self.log()), 1)

    def test_trash_moves_not_deletes(self):
        home = self.base / "home"
        f = self.base / "old.txt"
        f.write_text("keep me")
        workspace.trash([f], system_trash=None)
        self.assertFalse(f.exists())
        self.assertEqual((home / ".Trash" / "old.txt").read_text(), "keep me")

    def test_trash_name_clash_gets_unique_name(self):
        home = self.base / "home"
        for body in ("one", "two"):
            f = self.base / "old.txt"
            f.write_text(body)
            workspace.trash([f], system_trash=None)
        self.assertEqual(sorted(p.read_text() for p in (home / ".Trash").iterdir()), ["one", "two"])

    def test_trash_missing_path_raises_and_moves_nothing(self):
        f = self.base / "a.txt"
        f.write_text("x")
        with self.assertRaises(FileNotFoundError):
            workspace.trash([f, self.base / "nope"], system_trash=None)
        self.assertTrue(f.exists())

    def test_cli_workspace_checkpoint_and_trash(self):
        env = dict(os.environ)
        def run(script, *args):
            return subprocess.run([sys.executable, "-I", str(BIN / script), *args],
                                  capture_output=True, text=True, env=env)
        self.root.mkdir()
        # no workspace recorded yet
        r = run("astelier-checkpoint", "x")
        self.assertEqual((r.returncode, r.stdout), (2, "Your workspace isn't set up yet.\n"))
        r = run("astelier-setup", "workspace", str(self.root))
        self.assertEqual((r.returncode, r.stdout), (0, "Your workspace is ready.\n"))
        self.assertEqual(self.git("config", "user.name").strip(), "Me")
        # The profile is free text: pointing it at another repository changes nothing.
        decoy = self.base / "Decoy"
        workspace.init(decoy, "Ana")
        from astelier import profile
        profile.write(profile.Profile(name="Ana", workspace=str(decoy)), "20260101-000000")
        (decoy / "d.txt").write_text("d")
        (self.root / "a.txt").write_text("a")
        r = run("astelier-checkpoint", "Add a note")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertEqual(self.log()[0], "Add a note")
        self.assertNotIn("Add a note", self.log(root=decoy))
        r = run("astelier-checkpoint", "Again")
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertEqual(len(self.log()), 2)
        self.git("config", "--local", "gpg.program", "/bin/true")
        (self.root / "b.txt").write_text("b")
        r = run("astelier-checkpoint", "Add b")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "Saving a version was stopped because something in your "
                                   "workspace's history settings looks wrong. Ask for help "
                                   "before continuing.\n")
        self.assertEqual(len(self.log()), 2)

    def test_cli_workspace_reports_unsafe_config_plainly(self):
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "--local", "core.pager", "touch x")
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "workspace",
                            str(self.root)], capture_output=True, text=True, env=dict(os.environ))
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "Saving a version was stopped because something in your "
                                   "workspace's history settings looks wrong. Ask for help "
                                   "before continuing.\n")
        from astelier import state
        self.assertNotIn("workspace", state.read()["steps_done"])

    def test_cli_workspace_says_when_files_are_left_out(self):
        self.root.mkdir()
        (self.root / "clip.mov").write_bytes(b"m")
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "workspace",
                            str(self.root)], capture_output=True, text=True, env=dict(os.environ))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout, "Large files and media already in this folder stay out of "
                                   "saved versions.\nYour workspace is ready.\n")


if __name__ == "__main__":
    unittest.main()
