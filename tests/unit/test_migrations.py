from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from astelier import migrations, state


class MigrationsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        saved = os.environ.get("ASTELIER_HOME")
        os.environ["ASTELIER_HOME"] = self.tmp.name
        self.addCleanup(lambda: os.environ.pop("ASTELIER_HOME") if saved is None
                        else os.environ.__setitem__("ASTELIER_HOME", saved))

    def test_current_is_last_migration(self):
        self.assertEqual(migrations.CURRENT, migrations.MIGRATIONS[-1][0])

    def test_migrations_apply_in_order_once(self):
        ran = []
        fakes = [(2, lambda: ran.append(2)), (1, lambda: ran.append(1))]
        self.assertEqual(migrations.apply_pending(fakes), [1, 2])
        self.assertEqual(ran, [1, 2])
        self.assertEqual(state.read()["setup_version"], 2)
        self.assertEqual(migrations.apply_pending(fakes), [])
        self.assertEqual(ran, [1, 2])

    def test_failed_migration_resumes_at_the_failure(self):
        ran = []
        def boom():
            raise RuntimeError("x")
        with self.assertRaises(RuntimeError):
            migrations.apply_pending([(1, lambda: ran.append(1)), (2, boom)])
        self.assertEqual(state.read()["setup_version"], 1)
        self.assertEqual(migrations.apply_pending([(1, lambda: ran.append(1)), (2, lambda: ran.append(2))]), [2])
        self.assertEqual(ran, [1, 2])

    def test_record_step_dedupes_and_stamps_version_once(self):
        state.record_step("settings", 5)
        state.record_step("settings", 9)
        state.record_step("workspace", 9, "/w")
        s = state.read()
        self.assertEqual(s["steps_done"], ["settings", "workspace"])
        self.assertEqual((s["setup_version"], s["workspace"]), (5, "/w"))


if __name__ == "__main__":
    unittest.main()
