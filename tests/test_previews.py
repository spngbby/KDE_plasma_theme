import tempfile
import unittest
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")

from gi.repository import Gtk

from kdethemegen.build.previews import (
    appstyle_class,
    appstyle_label,
    aurorae_preview_css,
    build_css,
    decoration_class,
    decoration_display_name,
    preview_cache_dir,
    render_preview_assets,
    toolbar_layout,
)
from kdethemegen.imaging.ffmpeg import ImageRenderer
from kdethemegen.model.decorations import (
    AuroraePreviewSpec,
    discover_decorations,
)
from kdethemegen.model.options import ThemeOptions, apply_updates
from kdethemegen.model.palette import Palette

from helpers import IMAGE

PALETTE = Palette(
    background=(10, 10, 10), surface=(20, 20, 20), surface_alt=(30, 30, 30),
    button=(25, 25, 25), header=(11, 11, 11), text=(240, 240, 240),
    text_muted=(140, 140, 140), accent=(200, 40, 60),
    accent_text=(255, 255, 255), link=(230, 90, 110),
    visited=(210, 120, 200), negative=(220, 80, 90),
    neutral=(230, 110, 0), positive=(50, 180, 100),
)


class PreviewTests(unittest.TestCase):
    def test_css_follows_palette_decoration_and_panel(self):
        options = apply_updates(ThemeOptions(), {
            "plasma.panel_alpha": 40,
            "plasma.panel_darken": 0.75,
        }).normalized()
        css = build_css(PALETTE, options.plasma)
        self.assertIn("#c8283c", css)
        self.assertIn("border-bottom-width: 4px", css)
        self.assertIn("min-width: 22px", css)
        self.assertIn("min-height: 16px", css)
        self.assertIn("rgba(", css)
        self.assertIn(".tg-swatch-accent", css)
        for selector in (
            ".tg-app-fusion", ".tg-app-breeze", ".tg-app-kvantum",
            ".tg-deco-breeze", ".tg-deco-plastik", ".tg-deco-aurorae",
            ".tg-caption",
        ):
            self.assertIn(selector, css)
        darker = build_css(PALETTE, options.plasma, panel_darken=0.9)
        self.assertNotEqual(css, darker)

    def test_preview_helpers_cover_all_choices(self):
        for style, label in (
            ("fusion", "Fusion"), ("breeze", "Breeze"),
            ("kvantum", "Kvantum"), ("unknown", "Fusion"),
        ):
            self.assertEqual(appstyle_label(style), label)
            self.assertTrue(appstyle_class(style).startswith("tg-app-"))
        for style, expected in (
            ("breeze", "tg-deco-breeze"),
            ("plastik", "tg-deco-plastik"),
            ("__aurorae__svg__Custom", "tg-deco-aurorae"),
        ):
            self.assertEqual(decoration_class(style), expected)
        self.assertEqual(decoration_display_name("breeze"), "Breeze")
        self.assertEqual(decoration_display_name("plastik"), "Plastik")
        self.assertEqual(
            decoration_display_name("__aurorae__svg__MyTheme"), "MyTheme"
        )
        for choice in discover_decorations():
            self.assertIn(decoration_class(choice.id),
                          {"tg-deco-breeze", "tg-deco-plastik",
                           "tg-deco-aurorae"})
            self.assertTrue(decoration_display_name(choice.id))
        self.assertEqual(toolbar_layout("none"), (True, False, False))
        self.assertEqual(toolbar_layout("text-only"), (False, True, False))
        self.assertEqual(toolbar_layout("beside-icons"),
                         (True, True, False))
        self.assertEqual(toolbar_layout("below-icon"), (True, True, True))
        self.assertEqual(toolbar_layout("unknown"), (True, True, False))

    def test_aurorae_preview_css_uses_theme_layout_and_colors(self):
        spec = AuroraePreviewSpec(
            left_buttons="XIA",
            right_buttons="",
            title_alignment="left",
            title_height=18,
            button_width=13,
            button_height=14,
            button_spacing=8,
            border_bottom=3,
            border_left=2,
            border_right=4,
            active_text_color=(202, 203, 209),
            background_color=(12, 14, 20),
            accent_color=(52, 152, 219),
        )
        css = aurorae_preview_css(spec, PALETTE)
        self.assertIn("border-left-width: 2px", css)
        self.assertIn("border-right-width: 4px", css)
        self.assertIn("border-bottom-width: 3px", css)
        self.assertIn("min-width: 13px", css)
        self.assertIn("min-height: 14px", css)
        self.assertIn("background-color: #0c0e14", css)
        self.assertIn("border-color: #3498db", css)
        self.assertIn("color: #cacbd1", css)
        provider = Gtk.CssProvider()
        provider.load_from_string(css)
        self.assertEqual(spec.left_buttons, "XIA")

    def test_render_preview_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            renderer = ImageRenderer(temp / "render-cache")
            assets = render_preview_assets(
                IMAGE, ThemeOptions(resolutions=[(320, 180)]), renderer,
                temp / "cache",
            )
            self.assertEqual(set(assets), {"wallpaper", "splash", "login"})
            for kind, path in assets.items():
                self.assertTrue(path.is_file(), kind)
                self.assertGreater(path.stat().st_size, 0)

    def test_preview_cache_dir_env_override(self):
        import os
        from unittest import mock

        with mock.patch.dict(os.environ, {"KDETHEMEGEN_CACHE": "/tmp/x-cache"}):
            self.assertEqual(preview_cache_dir(), Path("/tmp/x-cache"))


if __name__ == "__main__":
    unittest.main()
