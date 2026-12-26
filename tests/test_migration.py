import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kdethemegen.paths import migrate_legacy_paths


class MigrationTests(unittest.TestCase):
    def _env(self, temp: Path) -> dict[str, str]:
        return {
            "HOME": str(temp / "home"),
            "XDG_DATA_HOME": str(temp / "data"),
            "XDG_CACHE_HOME": str(temp / "cache"),
            "XDG_STATE_HOME": str(temp / "state"),
        }

    def test_moves_legacy_directories(self):
        with tempfile.TemporaryDirectory() as raw:
            temp = Path(raw)
            env = self._env(temp)
            for key, folder, marker in (
                ("XDG_DATA_HOME", "data", "library"),
                ("XDG_CACHE_HOME", "cache", "preview"),
                ("XDG_STATE_HOME", "state", "backups"),
            ):
                legacy = Path(env[key]) / "kdathemegen"
                legacy.mkdir(parents=True)
                (legacy / marker).write_text("old")

            with mock.patch.dict(os.environ, env, clear=False):
                moved = migrate_legacy_paths()

            self.assertEqual(len(moved), 3)
            for key, marker in (
                ("XDG_DATA_HOME", "library"),
                ("XDG_CACHE_HOME", "preview"),
                ("XDG_STATE_HOME", "backups"),
            ):
                base = Path(env[key])
                self.assertFalse((base / "kdathemegen").exists())
                self.assertEqual(
                    (base / "kdethemegen" / marker).read_text(), "old"
                )

    def test_does_not_overwrite_existing_new_directory(self):
        with tempfile.TemporaryDirectory() as raw:
            temp = Path(raw)
            env = self._env(temp)
            base = Path(env["XDG_DATA_HOME"])
            legacy = base / "kdathemegen"
            current = base / "kdethemegen"
            legacy.mkdir(parents=True)
            current.mkdir(parents=True)
            (legacy / "old").write_text("old")
            (current / "new").write_text("new")

            with mock.patch.dict(os.environ, env, clear=False):
                moved = migrate_legacy_paths()

            self.assertEqual(moved, [])
            self.assertEqual((legacy / "old").read_text(), "old")
            self.assertEqual((current / "new").read_text(), "new")


if __name__ == "__main__":
    unittest.main()
