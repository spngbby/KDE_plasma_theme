import contextlib
import io
import json
import os
import tarfile
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from kdethemegen.cli.main import main
from kdethemegen.layout.backup import (
    KSCREEN_NAME,
    MANAGED_FILES,
    MANIFEST_NAME,
    LayoutError,
    backup,
    list_backups,
    resolve_backup,
    restore,
)


def _populate(home: Path) -> None:
    config = home / ".config"
    config.mkdir(parents=True, exist_ok=True)
    for index, rel in enumerate(MANAGED_FILES):
        (home / rel).write_text(f"value-{index}\n")
    activity = home / ".local" / "share" / "kactivitymanagerd"
    activity.mkdir(parents=True, exist_ok=True)
    (activity / "state.db").write_text("activity-db")


def _tar_text(path: Path, member: str) -> str:
    with tarfile.open(path, "r:gz") as archive:
        handle = archive.extractfile(member)
        assert handle is not None
        return handle.read().decode("utf-8")


class LayoutBackupTests(unittest.TestCase):
    def test_backup_writes_managed_files_kscreen_and_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            home = temp / "home"
            _populate(home)
            (home / MANAGED_FILES[0]).unlink()
            root = temp / "layouts"
            stamp = datetime(2026, 12, 26, 12, 0, 0)

            path = backup(
                "Before theme switch",
                root=root,
                home=home,
                kscreen_output="Screen 1: 1920x1080\n",
                now=stamp,
            )

            self.assertEqual(path.name, "plasma-layout-20261226-120000.tar.gz")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with tarfile.open(path, "r:gz") as archive:
                names = archive.getnames()
            self.assertIn(MANIFEST_NAME, names)
            self.assertIn(KSCREEN_NAME, names)
            self.assertIn(MANAGED_FILES[1], names)
            self.assertIn(".local/share/kactivitymanagerd/state.db", names)
            self.assertNotIn(MANAGED_FILES[0], names)
            manifest = json.loads(_tar_text(path, MANIFEST_NAME))
            self.assertEqual(manifest["schema_version"], 1)
            self.assertEqual(manifest["label"], "Before theme switch")
            self.assertTrue(manifest["kscreen"])
            self.assertIn(
                "Screen 1: 1920x1080", _tar_text(path, KSCREEN_NAME)
            )

            entries = list_backups(root)
            self.assertEqual(len(entries), 1)
            self.assertEqual(entries[0].path, path)
            self.assertEqual(entries[0].label, "Before theme switch")
            self.assertEqual(
                entries[0].file_count, len(manifest["entries"])
            )
            self.assertIn("KiB", entries[0].subtitle())
            self.assertEqual(resolve_backup(root, "theme"), path)
            self.assertEqual(resolve_backup(root, path.name), path)

    def test_backup_without_plasma_files_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(LayoutError):
                backup(root=Path(temp) / "layouts", home=Path(temp) / "home",
                       kscreen_output="")

    def test_restore_roundtrip_and_safety_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            home = temp / "home"
            _populate(home)
            root = temp / "layouts"
            snapshot = backup(
                "Known good", root=root, home=home, kscreen_output="",
                now=datetime(2026, 12, 26, 10, 0, 0),
            )
            original = (home / MANAGED_FILES[1]).read_text()
            activity_text = (
                home / ".local/share/kactivitymanagerd/state.db"
            ).read_text()

            (home / MANAGED_FILES[1]).write_text("broken\n")
            (home / MANAGED_FILES[2]).unlink()
            (home / ".local/share/kactivitymanagerd/state.db").write_text(
                "changed"
            )

            result = restore(snapshot, root=root, home=home)

            self.assertEqual((home / MANAGED_FILES[1]).read_text(), original)
            self.assertTrue((home / MANAGED_FILES[2]).exists())
            self.assertEqual(
                (home / ".local/share/kactivitymanagerd/state.db").read_text(),
                activity_text,
            )
            self.assertIn(MANAGED_FILES[1], result.restored)
            self.assertIsNotNone(result.safety_backup)
            self.assertEqual(
                _tar_text(result.safety_backup, MANAGED_FILES[1]), "broken\n"
            )
            entries = list_backups(root)
            self.assertEqual(len(entries), 2)
            labels = {entry.label for entry in entries}
            self.assertEqual(labels, {"Known good", "Before restore"})

    def test_restore_rejects_unsafe_or_unexpected_members(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            home = temp / "home"
            _populate(home)
            root = temp / "layouts"
            root.mkdir()
            archive_path = root / "evil.tar.gz"
            manifest = json.dumps({
                "schema_version": 1,
                "created": "2026-12-26T12:00:00+00:00",
                "label": "",
                "entries": [".config/kwinrc"],
            }).encode()
            payload = b"malicious"
            with tarfile.open(archive_path, "w:gz") as archive:
                info = tarfile.TarInfo(MANIFEST_NAME)
                info.size = len(manifest)
                archive.addfile(info, io.BytesIO(manifest))
                for name in ("../evil.txt", ".config/other.conf"):
                    info = tarfile.TarInfo(name)
                    info.size = len(payload)
                    archive.addfile(info, io.BytesIO(payload))

            self.assertEqual(list_backups(root), [])
            with self.assertRaises(LayoutError):
                restore(archive_path, root=root, home=home)
            self.assertFalse((temp / "evil.txt").exists())
            self.assertFalse((home / ".config/other.conf").exists())
            self.assertEqual((home / ".config/kwinrc").read_text(), "value-2\n")
            self.assertEqual(list_backups(root), [])


class LayoutCliTests(unittest.TestCase):
    def test_backup_list_restore(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            home = temp / "home"
            _populate(home)
            root = temp / "layouts"

            def run(argv: list[str]) -> tuple[int, str]:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = main(argv)
                return code, out.getvalue()

            with mock.patch.dict(
                os.environ,
                {"HOME": str(home), "XDG_DATA_HOME": str(temp / "xdg")},
            ), mock.patch(
                "kdethemegen.layout.backup.dump_kscreen_layout", return_value=""
            ):
                code, out = run(["layout", "backup", "--name", "Cli",
                                 "--layouts", str(root)])
                self.assertEqual(code, 0, out)
                archive = Path(out.strip())
                self.assertTrue(archive.is_file())

                (home / MANAGED_FILES[0]).write_text("changed\n")
                code, out = run(["layout", "list", "--layouts", str(root)])
                self.assertEqual(code, 0)
                self.assertIn("Cli", out)
                self.assertIn(archive.name, out)

                code, out = run(["layout", "restore", "Cli", "--yes",
                                 "--layouts", str(root)])
                self.assertEqual(code, 0, out)
                self.assertIn("restored", out)
                self.assertIn("log out and back in", out)
                self.assertEqual(
                    (home / MANAGED_FILES[0]).read_text(), "value-0\n"
                )
                self.assertEqual(len(list_backups(root)), 2)
                self.assertTrue(home.is_relative_to(temp))

                code, out = run(["layout", "restore", "missing", "--yes",
                                 "--layouts", str(root)])
                self.assertEqual(code, 1)
                self.assertIn("not found", out)


if __name__ == "__main__":
    unittest.main()
