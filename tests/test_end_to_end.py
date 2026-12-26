import json
import tempfile
import unittest
from pathlib import Path

from kdethemegen.build.pipeline import build_theme
from kdethemegen.install.plan import build_plan
from kdethemegen.model.options import ThemeOptions
from kdethemegen.paths import SystemPaths

from helpers import IMAGE


class RealPlasmaEndToEndTests(unittest.TestCase):
    """Build the full theme from noi_goat.png against system Plasma assets."""

    @classmethod
    def setUpClass(cls):
        cls._temp = tempfile.TemporaryDirectory(prefix="kdethemegen-e2e-")
        cls.root = Path(cls._temp.name)
        cls.paths = SystemPaths.detect()
        if not cls.paths.plasma_base.is_dir():
            cls._temp.cleanup()
            raise unittest.SkipTest("Plasma default style not installed")
        cls.logs: list[str] = []
        cls.theme = build_theme(
            IMAGE, "NoiGoat", cls.root / "library",
            options=ThemeOptions(resolutions=[(640, 360)]),
            paths=cls.paths, log=cls.logs.append,
        )

    @classmethod
    def tearDownClass(cls):
        cls._temp.cleanup()

    def test_manifest_has_every_component(self):
        manifest = json.loads((self.theme / "manifest.json").read_text())
        self.assertEqual(manifest["schema_version"], 2)
        self.assertEqual(manifest["name"], "NoiGoat")
        self.assertEqual(manifest["look_and_feel_id"],
                         "com.kdethemegen.noigoat")
        self.assertEqual(set(manifest["components"]), {
            "colors", "kvantum", "decoration", "plasma",
            "wallpaper", "splash", "lookandfeel",
        })
        self.assertEqual(manifest["options"]["cursors"], {"color": "white"})
        self.assertEqual(manifest["options"]["icons"], {"theme": "breeze-dark"})
        self.assertFalse((self.theme / "cursors").exists())
        self.assertFalse((self.theme / "icons").exists())
        self.assertEqual((self.theme / "source.png").read_bytes(),
                         IMAGE.read_bytes())
        self.assertTrue(any("done:" in line for line in self.logs))

    def test_global_theme_package(self):
        lf = self.theme / "look-and-feel" / "com.kdethemegen.noigoat"
        metadata = json.loads((lf / "metadata.json").read_text())
        self.assertEqual(metadata["KPlugin"]["Id"], "com.kdethemegen.noigoat")
        self.assertEqual(metadata["KPackageStructure"], "Plasma/LookAndFeel")
        defaults = (lf / "contents" / "defaults").read_text()
        for expected in (
            "[kdeglobals][General]\nColorScheme=NoiGoat",
            "[kdeglobals][KDE]\nwidgetStyle=Fusion",
            "ShowIconsOnPushButtons=true",
            "ShowIconsInMenuItems=true",
            "[kdeglobals][Toolbar style]\nToolButtonStyle=TextBesideIcon",
            "ToolButtonStyleOtherToolbars=TextBesideIcon",
            "[kdeglobals][Icons]\nTheme=breeze-dark",
            "[kcminputrc][Mouse]\ncursorTheme=Breeze_Light",
            "[plasmarc][Theme]\nname=NoiGoat",
            "[kwinrc][org.kde.kdecoration2]\nlibrary=org.kde.breeze\n"
            "theme=Breeze",
            "[Wallpaper]\nImage=NoiGoat",
            "[ksplashrc][KSplash]\nTheme=com.kdethemegen.noigoat",
        ):
            self.assertIn(expected, defaults)
        self.assertTrue((lf / "contents/splash/Splash.qml").is_file())
        self.assertTrue((lf / "contents/previews/preview.png").is_file())
        self.assertTrue((lf / "contents/previews/fullscreenpreview.jpg").is_file())

    def test_icon_and_cursor_choices_select_installed_breeze_themes(self):
        manifest = json.loads((self.theme / "manifest.json").read_text())
        self.assertEqual(manifest["options"]["icons"], {"theme": "breeze-dark"})
        self.assertEqual(manifest["options"]["cursors"], {"color": "white"})
        self.assertNotIn("icons", manifest["components"])
        self.assertNotIn("cursors", manifest["components"])
        defaults = (self.theme / "look-and-feel" / "com.kdethemegen.noigoat" /
                    "contents" / "defaults").read_text()
        self.assertIn("[kdeglobals][Icons]\nTheme=breeze-dark", defaults)
        self.assertIn("cursorTheme=Breeze_Light", defaults)

    def test_install_plan_targets_global_theme(self):
        home = self.root / "home"
        plan = build_plan(self.theme, home=home)
        targets = {copy.component: copy.target for copy in plan.copies}
        self.assertEqual(
            targets["lookandfeel"],
            home / ".local/share/plasma/look-and-feel/com.kdethemegen.noigoat",
        )
        commands = [command.argv for command in plan.commands]
        self.assertIn(
            ("lookandfeeltool", "-a", "com.kdethemegen.noigoat"), commands
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kcminputrc", "--group", "Mouse",
             "--key", "cursorTheme", "Breeze_Light"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kdeglobals", "--group", "Icons",
             "--key", "Theme", "breeze-dark"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kdeglobals", "--group", "KDE",
             "--key", "ShowIconsOnPushButtons", "true"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kdeglobals", "--group", "KDE",
             "--key", "ShowIconsInMenuItems", "true"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kdeglobals",
             "--group", "Toolbar style", "--key", "ToolButtonStyle",
             "TextBesideIcon"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kdeglobals",
             "--group", "Toolbar style", "--key",
             "ToolButtonStyleOtherToolbars", "TextBesideIcon"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kwinrc",
             "--group", "org.kde.kdecoration2", "--key", "library",
             "org.kde.breeze"),
            commands,
        )
        self.assertIn(
            ("kwriteconfig6", "--file", "kwinrc",
             "--group", "org.kde.kdecoration2", "--key", "theme",
             "Breeze"),
            commands,
        )
        self.assertNotIn("decoration", targets)
        self.assertIn("lookandfeel", targets)
        self.assertNotIn("icons", targets)
        self.assertNotIn("cursors", targets)


if __name__ == "__main__":
    unittest.main()
