import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from kdethemegen.cli.main import main
from kdethemegen.library.library import (
    delete_theme,
    find_theme,
    list_themes,
    source_image,
)
from kdethemegen.model.manifest import ManifestError, read_manifest

from helpers import IMAGE, TEMPLATES, build_fixture_theme


class LibraryTests(unittest.TestCase):
    def test_list_find_source_and_delete(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            theme, _paths = build_fixture_theme(temp, "Stored")
            root = temp / "library"
            themes = list_themes(root)
            self.assertEqual([entry.name for entry in themes], ["Stored"])
            self.assertEqual(themes[0].look_and_feel_id, "com.kdethemegen.stored")
            self.assertEqual(find_theme(root, "stored"), theme)
            self.assertIsNone(find_theme(root, "missing"))
            stored_source = source_image(theme)
            self.assertEqual(stored_source, theme / "source.png")
            self.assertEqual(stored_source.read_bytes(), IMAGE.read_bytes())

            outside = temp / "outside"
            outside.mkdir()
            (outside / "manifest.json").write_text("{}")
            self.assertFalse(delete_theme(outside, root))
            self.assertFalse(delete_theme(root, root))
            self.assertFalse(delete_theme(theme / "missing", root))
            self.assertTrue(delete_theme(theme, root))
            self.assertFalse(theme.exists())

    def test_read_manifest_rejects_old_or_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            (temp / "manifest.json").write_text('{"schema_version": 1}')
            with self.assertRaises(ManifestError):
                read_manifest(temp)
            with self.assertRaises(ManifestError):
                read_manifest(temp / "nope")


class CliTests(unittest.TestCase):
    def _env(self, temp: Path) -> dict[str, str]:
        temp = Path(temp)
        from helpers import make_fake_paths

        fake = make_fake_paths(temp / "fixtures")
        return {
            "KDETHEMEGEN_TEMPLATES": str(TEMPLATES),
            "KDETHEMEGEN_PLASMA_BASE": str(fake.plasma_base),
            "KDETHEMEGEN_LIBRARY": str(temp / "library"),
        }

    def _run(self, argv: list[str]) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(argv)
        return code, out.getvalue()

    def test_build_list_apply_regenerate(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            with mock.patch.dict(os.environ, self._env(temp), clear=False):
                code, out = self._run([
                    "build", str(IMAGE), "--name", "CliTheme",
                    "--resolution", "320x180", "--appstyle", "breeze",
                    "--appstyle-icons-on-buttons", "hide",
                    "--appstyle-icons-in-menus", "hide",
                    "--appstyle-main-toolbar-label", "text-only",
                    "--appstyle-secondary-toolbar-label", "below-icon",
                    "--decoration", "plastik",
                    "--no-splash", "--splash-message", "Hi {name}",
                    "--cursor-color", "black", "--icons-theme", "breeze",
                    "--quiet",
                ])
                self.assertEqual(code, 0)
                theme_dir = temp / "library" / "CliTheme"
                self.assertEqual(out.strip(), str(theme_dir))
                manifest = read_manifest(theme_dir)
                self.assertEqual(manifest["resolutions"], [[320, 180]])
                self.assertEqual(manifest["options"]["appstyle"], {
                    "widget_style": "breeze",
                    "icons_on_buttons": "hide",
                    "icons_in_menus": "hide",
                    "main_toolbar_label": "text-only",
                    "secondary_toolbar_label": "below-icon",
                })
                self.assertEqual(manifest["options"]["decoration"],
                                 {"style": "plastik"})
                self.assertEqual(manifest["options"]["cursors"]["color"],
                                 "black")
                self.assertEqual(manifest["options"]["icons"]["theme"],
                                 "breeze")
                defaults = (theme_dir / "look-and-feel" /
                            "com.kdethemegen.clitheme/contents/defaults").read_text()
                self.assertIn("cursorTheme=breeze_cursors", defaults)
                self.assertIn("[kdeglobals][Icons]\nTheme=breeze", defaults)
                self.assertIn("widgetStyle=Breeze", defaults)
                self.assertIn("ShowIconsOnPushButtons=false", defaults)
                self.assertIn("ShowIconsInMenuItems=false", defaults)
                self.assertIn("ToolButtonStyle=TextOnly", defaults)
                self.assertIn("ToolButtonStyleOtherToolbars=TextUnderIcon",
                              defaults)
                self.assertIn(
                    "[kwinrc][org.kde.kdecoration2]\n"
                    "library=org.kde.kwin.aurorae\n"
                    "theme=kwin4_decoration_qml_plastik",
                    defaults,
                )
                self.assertNotIn("splash", manifest["components"])
                self.assertEqual(manifest["options"]["decoration"]["style"],
                                 "plastik")

                code, out = self._run(["list"])
                self.assertEqual(code, 0)
                self.assertIn("CliTheme", out)
                self.assertIn("com.kdethemegen.clitheme", out)

                code, out = self._run(["apply", "CliTheme", "--dry-run"])
                self.assertEqual(code, 0)
                code, out = self._run(["apply", "missing", "--dry-run"])
                self.assertEqual(code, 1)

                code, out = self._run(["regenerate", "CliTheme", "--quiet"])
                self.assertEqual(code, 0)
                regenerated = read_manifest(theme_dir)
                self.assertEqual(
                    regenerated["options"]["decoration"]["style"], "plastik"
                )
                self.assertEqual(
                    regenerated["options"]["splash"]["message"], "Hi {name}"
                )

                code, out = self._run(["install", str(theme_dir),
                                       "--dry-run"])
                self.assertEqual(code, 0)

    def test_options_json_and_flag_override(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            spec = temp / "spec.json"
            spec.write_text(json.dumps({
                "appstyle": {"widget_style": "kvantum"},
                "wallpaper": {"blur": 5},
                "resolutions": [[320, 180]],
            }))
            with mock.patch.dict(os.environ, self._env(temp), clear=False):
                code, _out = self._run([
                    "build", str(IMAGE), "--name", "SpecTheme",
                    "--options", str(spec), "--wallpaper-blur", "9", "--quiet",
                ])
                self.assertEqual(code, 0)
                manifest = read_manifest(temp / "library" / "SpecTheme")
                self.assertEqual(
                    manifest["options"]["appstyle"]["widget_style"], "kvantum"
                )
                self.assertEqual(manifest["options"]["wallpaper"]["blur"], 9)
                self.assertEqual(manifest["resolutions"], [[320, 180]])

    def test_palette_command(self):
        code, out = self._run(["palette", str(IMAGE)])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(len(data), 14)
        self.assertTrue(data["accent"].startswith("#"))

    def test_app_command_does_not_forward_subcommand(self):
        captured: list[list[str] | None] = []
        fake = types.ModuleType("kdethemegen.gui.app")

        def fake_main(argv=None):
            captured.append(argv)
            return 0

        fake.main = fake_main
        with mock.patch.dict(sys.modules, {"kdethemegen.gui.app": fake}):
            code, _out = self._run(["app"])
        self.assertEqual(code, 0)
        self.assertEqual(captured, [[sys.argv[0]]])


if __name__ == "__main__":
    unittest.main()
