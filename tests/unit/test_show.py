from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from astelier import show

from . import fake_app

BIN = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin"
STUB_BIN = Path(__file__).resolve().parents[1] / "behavior" / "stub-bin"


class ShowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "Ana's Tools"
        (self.root / "timer" / "data").mkdir(parents=True)
        self.calls = []

    def file(self, rel: str, root: Path | None = None) -> Path:
        p = (root or self.root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x")
        return p

    def open_(self, rel, edit=False):
        return show.show(self.root, Path(rel), edit=edit, opener=self.calls.append)

    def refused(self, rel, edit=False):
        with self.assertRaises(show.Refused):
            self.open_(rel, edit)
        self.assertEqual(self.calls, [])

    def test_html_in_workspace_opens_without_flags(self):
        page = self.file("timer/index.html")
        self.open_("timer/index.html")
        self.assertEqual(self.calls, [[str(page.resolve())]])

    def test_absolute_path_inside_workspace_opens(self):
        page = self.file("timer/chart.PNG")
        self.open_(str(page))
        self.assertEqual(self.calls, [[str(page.resolve())]])

    def test_text_documents_open_in_the_default_app_without_a_notes_app(self):
        for rel in ("timer/README.md", "timer/notes.TXT"):
            page = self.file(rel)
            self.calls.clear()
            self.open_(rel)
            self.assertEqual(self.calls, [[str(page.resolve())]], rel)

    def with_apps(self):
        apps = self.base / "Apps"
        patcher = mock.patch.object(show, "app_dirs", lambda: [apps])
        patcher.start()
        self.addCleanup(patcher.stop)
        return apps

    def view(self, rel, app="Obsidian"):
        show.show(self.root, Path(rel), opener=self.calls.append, text_app=app)

    def test_notes_and_text_open_in_the_chosen_app(self):
        bundle = fake_app(self.with_apps(), "Obsidian")
        note, text = self.file("timer/README.md"), self.file("timer/notes.txt")
        self.view("timer/README.md")
        self.view("timer/notes.txt")
        self.assertEqual(self.calls, [["-a", str(bundle), str(note.resolve())],
                                      ["-a", str(bundle), str(text.resolve())]])

    def test_vault_notes_open_through_obsidians_link(self):
        bundle = fake_app(self.with_apps(), "Obsidian", "md.obsidian")
        vault = self.root / "My Astelier"
        note = self.file("My Astelier/Research/2026-12-16 pricing & costs?.md")
        text = self.file("My Astelier/Research/list.txt")
        outside = self.file("timer/README.md")
        secrets = self.file("My Astelier/secrets.txt")
        for rel in ("My Astelier/Research/2026-12-16 pricing & costs?.md",
                    "My Astelier/Research/list.txt", "timer/README.md", "My Astelier/secrets.txt"):
            show.show(self.root, Path(rel), opener=self.calls.append, text_app="Obsidian",
                      vault=vault)
        link = "obsidian://open?path=" + str(note.resolve()).replace("/", "%2F").replace(
            " ", "%20").replace("&", "%26").replace("?", "%3F").replace("'", "%27")
        self.assertEqual(self.calls, [[link],
                                      ["-a", str(bundle), str(text.resolve())],
                                      ["-a", str(bundle), str(outside.resolve())],
                                      ["-e", str(secrets.resolve())]])

    def test_obsidian_is_known_by_name_or_identifier(self):
        apps = self.with_apps()
        fake_app(apps, "Obsidian")
        fake_app(apps, "Vault Notes", "md.obsidian")
        other = fake_app(apps, "Typora")
        note = self.file("My Astelier/idea.md")
        for app in ("Obsidian", "Vault Notes", "Typora"):
            show.show(self.root, Path("My Astelier/idea.md"), opener=self.calls.append,
                      text_app=app, vault=self.root / "My Astelier")
        self.assertTrue(all(c[0].startswith("obsidian://open?path=") for c in self.calls[:2]))
        self.assertEqual(self.calls[2], ["-a", str(other), str(note.resolve())])

    def test_without_a_vault_obsidian_gets_the_file(self):
        bundle = fake_app(self.with_apps(), "Obsidian", "md.obsidian")
        note = self.file("My Astelier/idea.md")
        self.view("My Astelier/idea.md")
        self.assertEqual(self.calls, [["-a", str(bundle), str(note.resolve())]])

    def test_falls_back_to_the_default_app_when_the_notes_app_is_gone(self):
        self.with_apps()
        page = self.file("timer/README.md")
        self.view("timer/README.md")
        self.assertEqual(self.calls, [[str(page.resolve())]])

    def test_pages_ignore_the_notes_app(self):
        fake_app(self.with_apps(), "Obsidian")
        page = self.file("timer/index.html")
        self.view("timer/index.html")
        self.assertEqual(self.calls, [[str(page.resolve())]])

    def test_secrets_always_open_in_textedit(self):
        fake_app(self.with_apps(), "Obsidian")
        secrets = self.file("timer/data/secrets.txt")
        loose = self.file("timer/secrets.txt")
        self.view("timer/secrets.txt")
        self.view("timer/data/secrets.txt")
        self.open_("timer/data/secrets.txt", edit=True)
        self.assertEqual(self.calls, [["-e", str(loose.resolve())],
                                      ["-e", str(secrets.resolve())],
                                      ["-e", str(secrets.resolve())]])
        self.calls.clear()
        self.open_("timer/data/secrets.txt")
        self.assertEqual(self.calls, [["-e", str(secrets.resolve())]])

    def test_secrets_in_the_tools_folder_open_for_editing(self):
        secrets = self.file("Tools/lamp/data/secrets.txt")
        self.open_("Tools/lamp/data/secrets.txt", edit=True)
        # macOS's file system ignores case, so the folder names may come in any case.
        self.open_("tools/lamp/Data/secrets.txt", edit=True)
        self.assertEqual([[a.casefold() for a in c] for c in self.calls],
                         [["-e", str(secrets.resolve()).casefold()]] * 2)
        for rel in ("Other/lamp/data/secrets.txt", "Tools/a/lamp/data/secrets.txt"):
            self.file(rel)
            self.calls.clear()
            self.refused(rel, edit=True)

    def test_secrets_in_any_case_open_in_textedit(self):
        fake_app(self.with_apps(), "Obsidian")
        secrets = self.file("timer/Secrets.TXT")
        self.view("timer/Secrets.TXT")
        self.assertEqual(self.calls, [["-e", str(secrets.resolve())]])

    def test_apps_that_run_files_are_never_used(self):
        apps = self.with_apps()
        for name in ("Terminal", "iTerm", "Shortcuts"):
            fake_app(apps, f"{name}")
        page = self.file("timer/README.md")
        for name in ("Terminal", "TERMINAL.app", "iterm", "Shortcuts", " Script Editor "):
            self.assertTrue(show.runs_files(name), name)
            self.assertIsNone(show.find_app(name), name)
            self.view("timer/README.md", app=name)
        self.assertEqual(self.calls, [[str(page.resolve())]] * 5)
        self.assertFalse(show.runs_files("Obsidian"))

    def test_a_renamed_runner_is_caught_by_its_identifier(self):
        apps = self.with_apps()
        fake_app(apps, "Notes Plus", "com.apple.Terminal")
        fake_app(apps, "Fancy", "dev.warp.Warp-Stable")
        page = self.file("timer/README.md")
        for name in ("Notes Plus", "Fancy"):
            self.assertIsNone(show.find_app(name), name)
            self.view("timer/README.md", app=name)
        self.assertEqual(self.calls, [[str(page.resolve())]] * 2)

    def test_a_linked_or_unreadable_bundle_is_refused(self):
        apps = self.with_apps()
        real = fake_app(self.base / "elsewhere", "Typora")
        apps.mkdir()
        (apps / "Typora.app").symlink_to(real, target_is_directory=True)
        broken = apps / "Bear.app"
        (broken / "Contents").mkdir(parents=True)
        (broken / "Contents" / "Info.plist").write_text("not a plist")
        (apps / "Bare.app").mkdir()
        for name in ("Typora", "Bear", "Bare"):
            self.assertIsNone(show.find_app(name), name)

    def test_find_app_takes_a_name_not_a_path(self):
        apps = self.with_apps()
        fake_app(apps, "iA Writer")
        self.assertEqual(show.find_app(" iA Writer "), apps / "iA Writer.app")
        for bad in ("../Apps/iA Writer", "", "Nope", "iA Writer.app"):
            self.assertIsNone(show.find_app(bad), bad)

    def test_runnable_files_refused(self):
        for rel in ("timer/run.command", "timer/run.sh", "timer/Timer.app", "timer/x.terminal"):
            self.file(rel)
            self.refused(rel)

    def test_app_bundle_folder_refused(self):
        (self.root / "Timer.app" / "Contents").mkdir(parents=True)
        self.refused("Timer.app")

    def test_outside_workspace_refused(self):
        outside = self.file("elsewhere/page.html", root=self.base)
        self.refused(str(outside))
        self.refused("../elsewhere/page.html")

    def test_symlink_escaping_workspace_refused(self):
        outside = self.file("elsewhere/page.html", root=self.base)
        (self.root / "timer" / "link.html").symlink_to(outside)
        self.refused("timer/link.html")

    def swapped_after_check(self, rel, swap, edit=False):
        """Runs show with `swap` applied between the check and the open."""
        check = show.secrets_file if edit else show.viewable

        def check_then_swap(root, target):
            checked = check(root, target)
            swap()
            return checked
        name = "secrets_file" if edit else "viewable"
        with mock.patch.object(show, name, side_effect=check_then_swap):
            self.refused(rel, edit)

    def test_swap_for_a_symlink_after_check_refused(self):
        page = self.file("timer/index.html")
        outside = self.file("elsewhere/evil.html", root=self.base)

        def swap():
            page.unlink()
            page.symlink_to(outside)
        self.swapped_after_check("timer/index.html", swap)

    def test_swap_for_another_file_after_check_refused(self):
        secrets = self.file("timer/data/secrets.txt")
        other = self.file("timer/data/other.txt")

        def swap():
            os.replace(other, secrets)
        self.swapped_after_check("timer/data/secrets.txt", swap, edit=True)

    def test_hard_linked_file_refused(self):
        outside = self.file("elsewhere/page.html", root=self.base)
        os.link(outside, self.root / "timer" / "page.html")
        self.refused("timer/page.html")

    def test_missing_file_refused(self):
        self.refused("timer/nothing.html")

    def test_edit_opens_only_a_tools_secrets_file(self):
        secrets = self.file("timer/data/secrets.txt")
        self.open_("timer/data/secrets.txt", edit=True)
        self.assertEqual(self.calls, [["-e", str(secrets.resolve())]])

    def test_edit_matches_secrets_in_any_case(self):
        secrets = self.file("timer/Data/Secrets.TXT")
        self.open_("timer/Data/Secrets.TXT", edit=True)
        self.assertEqual(self.calls, [["-e", str(secrets.resolve())]])

    def test_edit_refuses_anything_else(self):
        self.file("timer/notes.txt")
        self.file("timer/data/other.txt")
        self.file("timer/secrets.txt")
        self.file("timer/data/deeper/secrets.txt")
        for rel in ("timer/notes.txt", "timer/data/other.txt", "timer/secrets.txt",
                    "timer/data/deeper/secrets.txt"):
            self.refused(rel, edit=True)

    def test_edit_refuses_secrets_outside_workspace(self):
        outside = self.file("other/data/secrets.txt", root=self.base)
        self.refused(str(outside), edit=True)


class ShowCliTest(unittest.TestCase):
    def test_refuses_without_a_workspace_and_opens_nothing(self):
        with tempfile.TemporaryDirectory() as home:
            r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-show"), "x.html"],
                               capture_output=True, text=True,
                               env={**os.environ, "ASTELIER_HOME": home})
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout.strip(), "Your workspace isn't set up yet.")

    def test_a_vault_note_opens_in_obsidian_through_the_recorded_vault(self):
        from astelier import profile, state, workspace
        from . import fake_app
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            (home / "gitconfig").write_text("")
            env = {**os.environ, "ASTELIER_HOME": str(home), "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_GLOBAL": str(home / "gitconfig"),
                   "PATH": f"{STUB_BIN}:{os.environ['PATH']}"}
            fake_app(home / "Applications", "Obsidian", "md.obsidian")
            ws = home / "Tools Folder"
            ws.mkdir()
            setup = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "profile",
                                    "--name", "Ana", "--editor", "Obsidian"],
                                   capture_output=True, text=True, env=env)
            self.assertEqual(setup.returncode, 0, setup.stdout)
            setup = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "workspace",
                                    str(ws)], capture_output=True, text=True, env=env)
            self.assertEqual(setup.returncode, 0, setup.stdout)
            (ws / "My Astelier").rename(ws / "Notes")
            for rel in ("Notes/Design guidelines.md", "Home.html"):
                r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-show"), rel],
                                   capture_output=True, text=True, env=env)
                self.assertEqual(r.returncode, 0, r.stdout)
            opened = (home / "opened.log").read_text().splitlines()
        guidelines = str(ws / "Notes" / "Design guidelines.md").replace("/", "%2F").replace(" ", "%20")
        self.assertEqual(opened, ["obsidian://open?path=" + guidelines,
                                  str(ws / "Home.html")])

    def test_rejects_flags_other_than_edit(self):
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-show"), "-a", "Terminal"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
