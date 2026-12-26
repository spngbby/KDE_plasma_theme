import tempfile
import unittest
from pathlib import Path

from kdethemegen.build.previews import (
    build_css,
    preview_cache_dir,
    render_preview_assets,
)
from kdethemegen.imaging.ffmpeg import ImageRenderer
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
            "decoration.border_bottom": 7,
            "decoration.button_size": 30,
            "decoration.title_height": 20,
            "plasma.panel_alpha": 40,
            "plasma.panel_darken": 0.75,
        }).normalized()
        css = build_css(PALETTE, options.decoration, options.plasma)
        self.assertIn("#c8283c", css)
        self.assertIn("border-bottom-width: 7px", css)
        self.assertIn("min-width: 30px", css)
        self.assertIn("min-height: 20px", css)
        self.assertIn("rgba(", css)
        self.assertIn(".tg-swatch-accent", css)
        darker = build_css(PALETTE, options.decoration, options.plasma,
                           panel_darken=0.9)
        self.assertNotEqual(css, darker)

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
