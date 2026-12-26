import unittest

from kdethemegen.model.decorations import decoration_config
from kdethemegen.model.options import (
    DecorationOptions,
    ThemeOptions,
    appstyle_bool_value,
    appstyle_toolbar_value,
    apply_updates,
    cursor_theme_name,
    get_option,
    icon_theme_name,
    option_specs,
    parse_resolution_text,
    parse_resolutions,
    widget_style_name,
)


class OptionsTests(unittest.TestCase):
    def test_registry_paths_and_flags_are_unique(self):
        specs = option_specs()
        self.assertEqual(len(specs), 20)
        paths = [spec.path for spec in specs]
        self.assertEqual(len(paths), len(set(paths)))
        flags = [spec.flag for spec in specs if spec.cli]
        self.assertEqual(len(flags), len(set(flags)))
        by_path = {spec.path: spec for spec in specs}
        self.assertEqual(by_path["appstyle.widget_style"].flag, "--appstyle")
        appstyle = {
            path: spec for path, spec in by_path.items()
            if path.startswith("appstyle.")
        }
        self.assertEqual(set(appstyle), {
            "appstyle.widget_style",
            "appstyle.icons_on_buttons",
            "appstyle.icons_in_menus",
            "appstyle.main_toolbar_label",
            "appstyle.secondary_toolbar_label",
        })
        for spec in appstyle.values():
            self.assertEqual(spec.kind, "choice")
            self.assertEqual(
                by_path[spec.path].choices, spec.choices
            )
            self.assertGreater(len(spec.choices), 1)
        self.assertEqual(by_path["decoration.style"].flag, "--decoration")
        self.assertEqual(by_path["plasma.enabled"].flag, "--plasma-style")
        self.assertEqual(by_path["icons.theme"].flag, "--icons-theme")
        self.assertEqual(by_path["icons.theme"].choices, ("breeze-dark", "breeze"))
        self.assertFalse(by_path["login.enabled"].cli)

    def test_defaults_are_valid(self):
        options = ThemeOptions().normalized()
        for spec in option_specs():
            value = get_option(options, spec.path)
            if spec.kind == "choice":
                self.assertIn(value, spec.choices)
            elif spec.kind == "int":
                self.assertIsInstance(value, int)
            elif spec.kind == "float":
                self.assertIsInstance(value, float)
            elif spec.kind == "bool":
                self.assertIsInstance(value, bool)

    def test_normalization_clamps_and_falls_back(self):
        options = apply_updates(ThemeOptions(), {
            "wallpaper.blur": 999,
            "wallpaper.darken": -3,
            "plasma.panel_alpha": 200,
            "plasma.panel_opacity": "bogus",
            "splash.message": "",
            "decoration.style": "PLASTIK",
            "appstyle.widget_style": "KVANTUM",
            "appstyle.icons_on_buttons": "HIDE",
            "appstyle.icons_in_menus": "BOGUS",
            "appstyle.main_toolbar_label": "TEXT-ONLY",
            "appstyle.secondary_toolbar_label": "BOGUS",
            "cursors.color": "BLACK",
            "icons.theme": "BREEZE",
        }).normalized()
        self.assertEqual(options.wallpaper.blur, 60)
        self.assertEqual(options.wallpaper.darken, 0.0)
        self.assertEqual(options.plasma.panel_alpha, 100)
        self.assertEqual(options.plasma.panel_opacity, "opaque")
        self.assertEqual(options.splash.message, "Starting {name}")
        self.assertEqual(options.decoration.style, "PLASTIK")
        self.assertEqual(options.appstyle.widget_style, "kvantum")
        self.assertEqual(options.appstyle.icons_on_buttons, "hide")
        self.assertEqual(options.appstyle.icons_in_menus, "show")
        self.assertEqual(options.appstyle.main_toolbar_label, "text-only")
        self.assertEqual(options.appstyle.secondary_toolbar_label,
                         "beside-icons")
        self.assertEqual(options.cursors.color, "black")
        self.assertEqual(options.icons.theme, "breeze")

    def test_appstyle_value_mapping(self):
        self.assertEqual(widget_style_name("fusion"), "Fusion")
        self.assertEqual(widget_style_name("KVANTUM"), "kvantum")
        self.assertEqual(widget_style_name("unknown"), "Fusion")
        self.assertEqual(appstyle_bool_value("show"), "true")
        self.assertEqual(appstyle_bool_value("hide"), "false")
        self.assertEqual(appstyle_bool_value("bogus"), "true")
        self.assertEqual(appstyle_toolbar_value("none"), "NoText")
        self.assertEqual(appstyle_toolbar_value("text-only"), "TextOnly")
        self.assertEqual(appstyle_toolbar_value("beside-icons"),
                         "TextBesideIcon")
        self.assertEqual(appstyle_toolbar_value("below-icon"),
                         "TextUnderIcon")
        self.assertEqual(appstyle_toolbar_value("bogus"),
                         "TextBesideIcon")

    def test_cursor_choice_defaults_white_and_maps_to_breeze(self):
        options = ThemeOptions().normalized()
        self.assertEqual(options.cursors.color, "white")
        self.assertEqual(cursor_theme_name("white"), "Breeze_Light")
        self.assertEqual(cursor_theme_name("black"), "breeze_cursors")
        self.assertEqual(cursor_theme_name("unknown"), "Breeze_Light")

    def test_icon_choice_defaults_breeze_dark_and_maps_to_installed(self):
        options = ThemeOptions().normalized()
        self.assertEqual(options.icons.theme, "breeze-dark")
        self.assertEqual(icon_theme_name("breeze-dark"), "breeze-dark")
        self.assertEqual(icon_theme_name("breeze"), "breeze")
        self.assertEqual(icon_theme_name("unknown"), "breeze-dark")

    def test_dict_roundtrip(self):
        options = apply_updates(ThemeOptions(), {
            "appstyle.widget_style": "breeze",
            "icons.theme": "breeze",
            "decoration.style": "plastik",
            "plasma.panel_darken": 0.25,
        }).normalized()
        data = options.to_dict()
        data["resolutions"] = [[1280, 720], [320, 180]]
        data["palette"] = {"accent": "#112233"}
        again = ThemeOptions.from_dict(data)
        self.assertEqual(again.to_dict(), ThemeOptions.from_dict(
            data).to_dict())
        self.assertEqual(again.resolutions, [(1280, 720), (320, 180)])
        self.assertEqual(again.palette, {"accent": "#112233"})
        self.assertEqual(again.icons.theme, "breeze")
        self.assertEqual(again.decoration.style, "plastik")
        self.assertEqual(again.plasma.panel_darken, 0.25)

    def test_from_dict_ignores_unknown_keys_and_bad_resolutions(self):
        options = ThemeOptions.from_dict({
            "wallpaper": {"blur": 4, "mystery": 1},
            "resolutions": [["bad"], [640, 480], [-1, 100]],
            "extra": True,
        })
        self.assertEqual(options.wallpaper.blur, 4)
        self.assertEqual(options.resolutions, [(640, 480)])

    def test_decoration_choice_defaults_and_mapping(self):
        self.assertEqual(DecorationOptions().normalized().style, "breeze")
        options = apply_updates(ThemeOptions(), {
            "decoration.style": "plastik",
        }).normalized()
        self.assertEqual(options.decoration.style, "plastik")
        self.assertEqual(decoration_config("breeze"),
                         ("org.kde.breeze", "Breeze"))
        self.assertEqual(decoration_config("Plastik"),
                         ("org.kde.kwin.aurorae",
                          "kwin4_decoration_qml_plastik"))
        self.assertEqual(
            decoration_config("__aurorae__svg__Custom"),
            ("org.kde.kwin.aurorae.v2", "__aurorae__svg__Custom"),
        )
        self.assertEqual(decoration_config("unknown"),
                         ("org.kde.breeze", "Breeze"))

    def test_resolution_parsing(self):
        self.assertEqual(parse_resolutions(None), [(1920, 1080)])
        self.assertEqual(parse_resolutions(["1920x1080", "2560,1440"]),
                         [(1920, 1080), (2560, 1440)])
        with self.assertRaises(ValueError):
            parse_resolutions(["wat"])
        self.assertEqual(
            parse_resolution_text("1280x720; 320x180\n640x360"),
            [(1280, 720), (320, 180), (640, 360)],
        )

    def test_apply_updates_rejects_unknown(self):
        with self.assertRaises(ValueError):
            apply_updates(ThemeOptions(), {"bogus.option": 1})


if __name__ == "__main__":
    unittest.main()
