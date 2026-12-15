from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from astelier import paths, state

BIN = Path(__file__).resolve().parents[2] / "plugins" / "astelier" / "bin"


class WorkspaceGuardTest(unittest.TestCase):
    """`astelier-setup workspace`, `astelier-setup profile --workspace` and `astelier-show` refuse a
    workspace that is missing, not a folder, too broad, or under ~/Library."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.home = self.base / "home"
        (self.home / "Library" / "Mail").mkdir(parents=True)
        empty = self.base / "gitconfig"
        empty.write_text("")
        self.env = {**os.environ, "ASTELIER_HOME": str(self.home), "GIT_CONFIG_GLOBAL": str(empty),
                    "GIT_CONFIG_NOSYSTEM": "1", "ASTELIER_STAMP": "20260101-000000"}
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = str(self.home)
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))
        (self.base / "a-file").write_text("x")
        (self.base / "a-dir").mkdir()

    def run_bin(self, script, *args):
        return subprocess.run([sys.executable, "-I", str(BIN / script), *args],
                              capture_output=True, text=True, env=self.env)

    def bad(self):
        return {
            "missing": self.base / "nope",
            "not a folder": self.base / "a-file",
            "the disk": Path("/"),
            "home": self.home,
            "an ancestor of home": self.base,
            "Library": self.home / "Library",
            "under Library": self.home / "Library" / "Mail",
        }

    def test_problem_for_each_unsafe_folder(self):
        for label, folder in self.bad().items():
            self.assertIsNotNone(paths.workspace_problem(folder), label)
        ok = self.home / "Ana's Tools Café"
        ok.mkdir()
        self.assertIsNone(paths.workspace_problem(ok))

    def test_setup_workspace_refuses(self):
        for label, folder in self.bad().items():
            r = self.run_bin("astelier-setup", "workspace", str(folder))
            self.assertEqual(r.returncode, 2, label)
            self.assertTrue(r.stdout.strip().endswith("nothing was done."), (label, r.stdout))
            self.assertNotIn("/", r.stdout, label)
            self.assertFalse((folder / ".git").exists(), label)
            self.assertEqual(state.read()["workspace"], "", label)

    def test_setup_profile_workspace_refuses(self):
        for label, folder in self.bad().items():
            r = self.run_bin("astelier-setup", "profile", "--name", "Ana", "--workspace", str(folder))
            self.assertEqual(r.returncode, 2, label)
            self.assertTrue(r.stdout.strip().endswith("nothing was done."), (label, r.stdout))
            self.assertFalse((self.home / ".claude" / "astelier" / "profile.md").exists(), label)

    def test_show_refuses_an_unsafe_recorded_workspace(self):
        for label, folder in self.bad().items():
            state.write({**state.read(), "workspace": str(folder)})
            r = self.run_bin("astelier-show", "index.html")
            self.assertEqual(r.returncode, 2, label)
            self.assertTrue(r.stdout.strip().endswith("nothing was done."), (label, r.stdout))

    def test_symlinked_root_refused(self):
        real = self.home / "Real Tools"
        real.mkdir()
        link = self.home / "Tools Link"
        link.symlink_to(real)
        for args in (("workspace", str(link)), ("profile", "--name", "Ana", "--workspace", str(link))):
            r = self.run_bin("astelier-setup", *args)
            self.assertEqual(r.returncode, 2, args)
            self.assertEqual(r.stdout, "That workspace folder is a shortcut to another folder, "
                                       "so nothing was done.\n")
        self.assertFalse((real / ".git").exists())
        self.assertEqual(state.read()["workspace"], "")

    def test_normal_root_recorded_resolved(self):
        folder = self.home / "Ana's Tools"
        folder.mkdir()
        # A relative path with a `..` in it is recorded as the folder itself.
        r = subprocess.run([sys.executable, "-I", str(BIN / "astelier-setup"), "workspace",
                            "../home/Ana's Tools"], capture_output=True, text=True,
                           env=self.env, cwd=str(self.base / "a-dir"))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(state.read()["workspace"], str(folder.resolve()))
        r = self.run_bin("astelier-setup", "profile", "--name", "Ana", "--workspace", str(folder))
        self.assertEqual(r.returncode, 0, r.stdout)
        from astelier import profile
        self.assertEqual(profile.read().workspace, str(folder.resolve()))

    def test_recorded_workspace_is_locked(self):
        first, other = self.home / "Tools", self.home / "Other"
        first.mkdir()
        other.mkdir()
        self.assertEqual(self.run_bin("astelier-setup", "workspace", str(first)).returncode, 0)
        locked = "Your workspace is already set up in another folder, so nothing was done.\n"
        r = self.run_bin("astelier-setup", "workspace", str(other))
        self.assertEqual((r.returncode, r.stdout), (2, locked))
        r = self.run_bin("astelier-setup", "profile", "--workspace", str(other))
        self.assertEqual((r.returncode, r.stdout), (2, locked))
        self.assertFalse((other / ".git").exists())
        self.assertEqual(state.read()["workspace"], str(first.resolve()))
        # The same folder again is a rerun, not a move.
        self.assertEqual(self.run_bin("astelier-setup", "workspace", str(first)).returncode, 0)

    def test_checkpoint_refuses_an_unsafe_recorded_workspace(self):
        for label, folder in self.bad().items():
            state.write({**state.read(), "workspace": str(folder)})
            r = self.run_bin("astelier-checkpoint", "Save")
            self.assertEqual(r.returncode, 2, label)
            self.assertTrue(r.stdout.strip().endswith("nothing was done."), (label, r.stdout))

    def test_show_uses_the_recorded_workspace_not_the_profile(self):
        from astelier import profile
        real = self.home / "Tools"
        real.mkdir()
        (real / "index.html").write_text("x")
        decoy = self.home / "Decoy"
        decoy.mkdir()
        (decoy / "index.html").write_text("x")
        state.write({**state.read(), "workspace": str(real)})
        profile.write(profile.Profile(name="Ana", workspace=str(decoy)), "20260101-000000")
        log = self.base / "opened.log"
        stub = self.base / "stub"
        stub.mkdir()
        (stub / "open").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" >> "{log}"\n')
        (stub / "open").chmod(0o755)
        self.env["PATH"] = f"{stub}:{self.env['PATH']}"
        r = self.run_bin("astelier-show", "index.html")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual(log.read_text().strip(), str((real / "index.html").resolve()))


if __name__ == "__main__":
    unittest.main()
