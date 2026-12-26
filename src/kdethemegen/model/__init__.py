"""Data model: colour helpers, palette, options, and manifest helpers."""

from .palette import PALETTE_FIELDS, Palette
from .options import (
    DecorationOptions,
    Fixed,
    IconsOptions,
    CursorsOptions,
    LoginOptions,
    OptionSpec,
    PanelOptions,
    PlasmaOptions,
    SplashOptions,
    ThemeOptions,
    WallpaperOptions,
    option_specs,
)

__all__ = [
    "PALETTE_FIELDS",
    "Palette",
    "DecorationOptions",
    "Fixed",
    "IconsOptions",
    "CursorsOptions",
    "LoginOptions",
    "OptionSpec",
    "PanelOptions",
    "PlasmaOptions",
    "SplashOptions",
    "ThemeOptions",
    "WallpaperOptions",
    "option_specs",
]
