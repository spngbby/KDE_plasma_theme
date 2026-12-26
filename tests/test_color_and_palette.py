import unittest

from kdethemegen.model import color as c
from kdethemegen.model.options import ThemeOptions
from kdethemegen.model.palette import PALETTE_FIELDS, Palette
from kdethemegen.imaging.ffmpeg import extract_palette

from helpers import IMAGE


class ColorTests(unittest.TestCase):
    def test_hex_roundtrip(self):
        self.assertEqual(c.parse_hex("#3daee9"), (61, 174, 233))
        self.assertEqual(c.parse_hex("fff"), (255, 255, 255))
        self.assertEqual(c.to_hex((61, 174, 233)), "#3daee9")
        self.assertEqual(c.to_kde((1, 2, 3)), "1,2,3")
        with self.assertRaises(ValueError):
            c.parse_hex("nope")

    def test_contrast_and_luminance(self):
        self.assertAlmostEqual(c.luminance((255, 255, 255)), 1.0, places=3)
        self.assertAlmostEqual(c.luminance((0, 0, 0)), 0.0, places=3)
        self.assertGreater(c.contrast((255, 255, 255), (0, 0, 0)), 20)
        tuned = c.set_luminance((200, 20, 20), 0.1)
        self.assertAlmostEqual(c.luminance(tuned), 0.1, places=2)
        self.assertGreaterEqual(c.contrast(c.ensure_contrast((80, 80, 80), (0, 0, 0), 4.5), (0, 0, 0)), 4.5)

    def test_hsv_and_vivid(self):
        hue, sat, value = c.to_hsv((255, 0, 0))
        self.assertAlmostEqual(hue, 0.0)
        self.assertAlmostEqual(sat, 1.0)
        self.assertAlmostEqual(value, 1.0)
        self.assertEqual(c.from_hsv(120, 1, 1), (0, 255, 0))
        colourful = c.vivid((120, 120, 120))
        self.assertGreaterEqual(c.saturation(colourful), 0.7)

    def test_palette_overrides(self):
        palette = extract_palette(IMAGE)
        self.assertEqual(len(palette.as_hex()), len(PALETTE_FIELDS))
        overridden = palette.with_overrides({"accent": "#123456"})
        self.assertEqual(overridden.accent, (0x12, 0x34, 0x56))
        with self.assertRaises(ValueError):
            palette.with_overrides({"bogus": "#ffffff"})

    def test_extracted_palette_has_contrast(self):
        palette = extract_palette(IMAGE)
        self.assertGreaterEqual(c.contrast(palette.text, palette.background), 9.0)
        self.assertGreaterEqual(c.contrast(palette.text_muted, palette.background), 3.0)
        self.assertGreaterEqual(c.contrast(palette.accent_text, palette.accent), 4.5)

    def test_theme_options_palette_validation(self):
        options = ThemeOptions(palette={"accent": "#ABC"}).normalized()
        self.assertEqual(options.palette, {"accent": "#aabbcc"})
        with self.assertRaises(ValueError):
            ThemeOptions(palette={"bad": "#fff"}).normalized()


if __name__ == "__main__":
    unittest.main()
