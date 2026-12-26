import unittest

from kdethemegen.model.options import (
    DecorationOptions,
    ThemeOptions,
    apply_updates,
    cursor_theme_name,
    get_option,
    icon_theme_name,
    option_specs,
    parse_resolution_text,
    parse_resolutions,
)


class OptionsTests(unittest.TestCase):
    def test_registry_paths_and_flags_are_unique(self):
        specs = option_specs()
        self.assertGreater(len(specs), 25)
        paths = [spec.path for spec in specs]
        self.assertEqual(len(paths), len(set(paths)))
        flags = [spec.flag for spec in specs if spec.cli]
        self.assertEqual(len(flags), len(set(flags)))
        by_path = {spec.path: spec for spec in specs}
        self.assertEqual(by_path["appstyle.widget_style"].flag, "--appstyle")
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
            "decoration.button_size": 1,
            "decoration.left_buttons": "ms",
            "decoration.title_alignment": "LEFT",
            "appstyle.widget_style": "KVANTUM",
            "cursors.color": "BLACK",
            "icons.theme": "BREEZE",
        }).normalized()
        self.assertEqual(options.wallpaper.blur, 60)
        self.assertEqual(options.wallpaper.darken, 0.0)
        self.assertEqual(options.plasma.panel_alpha, 100)
        self.assertEqual(options.plasma.panel_opacity, "opaque")
        self.assertEqual(options.splash.message, "Starting {name}")
        self.assertEqual(options.decoration.button_size, 4)
        self.assertEqual(options.decoration.left_buttons, "MS")
        self.assertEqual(options.decoration.title_alignment, "left")
        self.assertEqual(options.appstyle.widget_style, "kvantum")
        self.assertEqual(options.cursors.color, "black")
        self.assertEqual(options.icons.theme, "breeze")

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
            "decoration.title_height": 30,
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
        self.assertEqual(again.decoration.title_height, 30)
        self.assertEqual(again.plasma.panel_darken, 0.25)

    def test_from_dict_ignores_unknown_keys_and_bad_resolutions(self):
        options = ThemeOptions.from_dict({
            "wallpaper": {"blur": 4, "mystery": 1},
            "resolutions": [["bad"], [640, 480], [-1, 100]],
            "extra": True,
        })
        self.assertEqual(options.wallpaper.blur, 4)
        self.assertEqual(options.resolutions, [(640, 480)])

    def test_decoration_rc_values(self):
        values = DecorationOptions().normalized().rc_values()
        self.assertEqual(values["TitleAlignment"], "Center")
        self.assertEqual(values["DecorationPosition"], "0")
        self.assertEqual(values["LeftButtons"], "MS")
        self.assertEqual(values["RightButtons"], "HIAX")
        self.assertEqual(values["Shadow"], "true")
        moved = apply_updates(ThemeOptions(), {
            "decoration.position": "left",
            "decoration.shadow": False,
        }).normalized()
        self.assertEqual(moved.decoration.rc_values()["DecorationPosition"], "2")
        self.assertEqual(moved.decoration.rc_values()["Shadow"], "false")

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
