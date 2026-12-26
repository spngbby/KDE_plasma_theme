import json
import tempfile
import unittest
from pathlib import Path

from kdethemegen.build.pipeline import build_theme
from kdethemegen.model.options import ThemeOptions

from helpers import IMAGE, build_fixture_theme


class BuildPipelineTests(unittest.TestCase):
    def test_complete_fixture_build(self):
        with tempfile.TemporaryDirectory() as temp:
            theme, paths = build_fixture_theme(Path(temp), "My Theme!")
            self.assertEqual(theme.name, "MyTheme")
            manifest = json.loads((theme / "manifest.json").read_text())
            self.assertEqual(manifest["schema_version"], 2)
            self.assertEqual(manifest["look_and_feel_id"],
                             "com.kdethemegen.mytheme")
            self.assertEqual(manifest["name"], "MyTheme")
            expected = {"colors", "kvantum", "decoration", "plasma",
                        "wallpaper", "splash", "lookandfeel"}
            self.assertEqual(set(manifest["components"]), expected)
            self.assertEqual(manifest["resolutions"], [[320, 180]])
            self.assertEqual(manifest["options"]["icons"], {"theme": "breeze-dark"})
            self.assertTrue((theme / "source.png").is_file())
            self.assertFalse((theme / "cursors").exists())
            self.assertFalse((theme / "icons").exists())

            lf = theme / "look-and-feel" / "com.kdethemegen.mytheme"
            defaults = (lf / "contents" / "defaults").read_text()
            for line in (
                "ColorScheme=MyTheme", "widgetStyle=Fusion",
                "ShowIconsOnPushButtons=true", "ShowIconsInMenuItems=true",
                "ToolButtonStyle=TextBesideIcon",
                "ToolButtonStyleOtherToolbars=TextBesideIcon",
                "[kwinrc][org.kde.kdecoration2]\n"
                "library=org.kde.breeze\ntheme=Breeze",
                "name=MyTheme",
                "Theme=breeze-dark",
                "cursorTheme=Breeze_Light", "Image=MyTheme",
                "Theme=com.kdethemegen.mytheme",
            ):
                self.assertIn(line, defaults)
            self.assertFalse((theme / "aurorae").exists())
            metadata = json.loads((lf / "metadata.json").read_text())
            self.assertEqual(metadata["KPackageStructure"], "Plasma/LookAndFeel")
            self.assertEqual(metadata["KPlugin"]["Id"], "com.kdethemegen.mytheme")
            self.assertTrue((lf / "contents/previews/preview.png").is_file())
            self.assertTrue((lf / "contents/previews/fullscreenpreview.jpg").is_file())
            self.assertTrue((lf / "contents/splash/Splash.qml").is_file())
            self.assertTrue((lf / "contents/splash/images/background.png").is_file())
            self.assertTrue((theme / "wallpaper/MyTheme/contents/images/"
                             "320x180.png").is_file())
            self.assertEqual({p.name for p in theme.iterdir() if p.name.startswith(".")}, set())

    def test_options_and_palette_overrides_affect_components(self):
        with tempfile.TemporaryDirectory() as temp:
            theme, paths = build_fixture_theme(
                Path(temp), "Custom",
                **{
                    "appstyle.widget_style": "breeze",
                    "appstyle.icons_on_buttons": "hide",
                    "appstyle.icons_in_menus": "hide",
                    "appstyle.main_toolbar_label": "text-only",
                    "appstyle.secondary_toolbar_label": "below-icon",
                    "splash.message": "Hello {name}",
                    "decoration.style": "plastik",
                    "plasma.panel_alpha": 50,
                    "plasma.panel_darken": 0.2,
                },
            )
            lf = theme / "look-and-feel/com.kdethemegen.custom"
            defaults = (lf / "contents/defaults").read_text()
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
            qml = (lf / "contents/splash/Splash.qml").read_text()
            self.assertIn('"Hello Custom"', qml)
            panel = (theme / "plasma/Custom/widgets/panel-background.svg").read_text()
            self.assertIn('opacity="0.50"', panel)
            manifest = json.loads((theme / "manifest.json").read_text())
            self.assertEqual(manifest["options"]["splash"]["message"],
                             "Hello {name}")
            self.assertEqual(manifest["options"]["decoration"]["style"],
                             "plastik")

    def test_disabled_components_are_skipped_with_fallbacks(self):
        with tempfile.TemporaryDirectory() as temp:
            theme, paths = build_fixture_theme(
                Path(temp), "Lean",
                **{
                    "plasma.enabled": False,
                    "splash.enabled": False,
                    "wallpaper.enabled": False,
                },
            )
            manifest = json.loads((theme / "manifest.json").read_text())
            self.assertEqual(set(manifest["components"]),
                             {"colors", "kvantum", "decoration", "lookandfeel"})
            defaults = (theme / "look-and-feel/com.kdethemegen.lean/contents/"
                        "defaults").read_text()
            self.assertIn("Theme=breeze-dark", defaults)
            self.assertIn("cursorTheme=Breeze_Light", defaults)
            self.assertIn("name=default", defaults)
            self.assertNotIn("[ksplashrc][KSplash]", defaults)
            self.assertNotIn("[Wallpaper]", defaults)
            self.assertFalse((theme / "look-and-feel/com.kdethemegen.lean/"
                              "contents/splash").exists())
            self.assertFalse((theme / "plasma").exists())

    def test_cursor_colour_selects_breeze_theme(self):
        with tempfile.TemporaryDirectory() as temp:
            theme, _paths = build_fixture_theme(
                Path(temp), "DarkPointer", **{"cursors.color": "black"}
            )
            defaults = (theme / "look-and-feel/com.kdethemegen.darkpointer/"
                        "contents/defaults").read_text()
            self.assertIn("cursorTheme=breeze_cursors", defaults)
            self.assertNotIn("Breeze_Light", defaults)
            manifest = json.loads((theme / "manifest.json").read_text())
            self.assertEqual(manifest["options"]["cursors"]["color"], "black")

    def test_icon_choice_selects_installed_breeze_theme(self):
        with tempfile.TemporaryDirectory() as temp:
            theme, _paths = build_fixture_theme(
                Path(temp), "LightIcons", **{"icons.theme": "breeze"}
            )
            defaults = (theme / "look-and-feel/com.kdethemegen.lighticons/"
                        "contents/defaults").read_text()
            self.assertIn("[kdeglobals][Icons]\nTheme=breeze\n", defaults)
            self.assertNotIn("Theme=breeze-dark", defaults)
            manifest = json.loads((theme / "manifest.json").read_text())
            self.assertEqual(manifest["options"]["icons"]["theme"], "breeze")

    def test_existing_theme_is_replaced_atomically(self):
        with tempfile.TemporaryDirectory() as temp:
            theme, paths = build_fixture_theme(Path(temp), "Again")
            (theme / "stale.txt").write_text("old")
            theme2 = build_theme(IMAGE, "Again", Path(temp) / "library",
                                 options=ThemeOptions(resolutions=[(320, 180)]),
                                 paths=paths)
            self.assertEqual(theme, theme2)
            self.assertFalse((theme / "stale.txt").exists())


if __name__ == "__main__":
    unittest.main()
