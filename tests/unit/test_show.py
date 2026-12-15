from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from astelier import show

BIN = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin"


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

    def test_text_documents_open_in_textedit_without_a_notes_app(self):
        # Xcode may own .md, which would open it in an editor for code.
        for rel in ("timer/README.md", "timer/notes.TXT"):
            page = self.file(rel)
            self.calls.clear()
            self.open_(rel)
            self.assertEqual(self.calls, [["-e", str(page.resolve())]], rel)

    def with_apps(self):
        apps = self.base / "Apps"
        patcher = mock.patch.object(show, "app_dirs", lambda: [apps])
        patcher.start()
        self.addCleanup(patcher.stop)
        return apps

    def test_notes_open_in_the_chosen_notes_app_and_text_in_textedit(self):
        bundle = self.with_apps() / "Obsidian.app"
        bundle.mkdir(parents=True)
        page = self.file("timer/README.md")
        text = self.file("timer/notes.txt")
        for rel in ("timer/README.md", "timer/notes.txt"):
            show.show(self.root, Path(rel), opener=self.calls.append, text_app="obsidian")
        self.assertEqual(self.calls, [["-a", str(bundle), str(page.resolve())],
                                      ["-e", str(text.resolve())]])

    def test_secrets_viewed_without_edit_still_textedit(self):
        (self.with_apps() / "Obsidian.app").mkdir(parents=True)
        secrets = self.file("timer/data/secrets.txt")
        show.show(self.root, Path("timer/data/secrets.txt"), opener=self.calls.append,
                  text_app="Obsidian")
        self.assertEqual(self.calls, [["-e", str(secrets.resolve())]])

    def test_an_unlisted_app_in_the_profile_is_never_used(self):
        (self.with_apps() / "Terminal.app").mkdir(parents=True)
        page = self.file("timer/README.md")
        show.show(self.root, Path("timer/README.md"), opener=self.calls.append,
                  text_app="Terminal")
        self.assertEqual(self.calls, [["-e", str(page.resolve())]])

    def test_falls_back_to_textedit_when_the_notes_app_is_gone(self):
        self.with_apps()
        page = self.file("timer/README.md")
        show.show(self.root, Path("timer/README.md"), opener=self.calls.append,
                  text_app="Obsidian")
        self.assertEqual(self.calls, [["-e", str(page.resolve())]])

    def test_pages_ignore_the_notes_app(self):
        (self.with_apps() / "Obsidian.app").mkdir(parents=True)
        page = self.file("timer/index.html")
        show.show(self.root, Path("timer/index.html"), opener=self.calls.append,
                  text_app="Obsidian")
        self.assertEqual(self.calls, [[str(page.resolve())]])

    def test_secrets_stay_in_textedit_with_a_notes_app(self):
        (self.with_apps() / "Obsidian.app").mkdir(parents=True)
        secrets = self.file("timer/data/secrets.txt")
        show.show(self.root, Path("timer/data/secrets.txt"), edit=True,
                  opener=self.calls.append, text_app="Obsidian")
        self.assertEqual(self.calls, [["-e", str(secrets.resolve())]])

    def test_find_app_only_finds_listed_editors(self):
        apps = self.with_apps()
        for name in ("Terminal", "Notely", "iA Writer"):
            (apps / f"{name}.app").mkdir(parents=True)
        self.assertEqual(show.find_app("IA WRITER"), apps / "iA Writer.app")
        for bad in ("Terminal", "Notely", "../Apps/iA Writer", "iA Writer.app", "", "Typora"):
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

    def test_rejects_flags_other_than_edit(self):
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-show"), "-a", "Terminal"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
