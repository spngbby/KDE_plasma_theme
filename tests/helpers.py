"""Shared test fixtures: a tiny fake Plasma style tree keeps unit tests fast."""

from __future__ import annotations

from pathlib import Path

from kdethemegen.build.pipeline import build_theme
from kdethemegen.model.options import ThemeOptions
from kdethemegen.paths import SystemPaths

ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / "noi_goat.png"
TEMPLATES = ROOT / "src" / "kdethemegen" / "templates"

PANEL_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32">
  <defs><style>.ColorScheme-Background { color: #101010; }</style></defs>
  <rect class="ColorScheme-Background" width="32" height="32" style="fill:currentColor"/>
</svg>
"""


def make_fake_paths(tmp: Path) -> SystemPaths:
    tmp = Path(tmp)
    plasma = tmp / "plasma-default"
    for variant in ("", "opaque", "solid", "translucent"):
        folder = plasma / variant / "widgets" if variant else plasma / "widgets"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "panel-background.svg").write_text(PANEL_SVG)
    (plasma / "plasmarc").write_text(
        "[Wallpaper]\ndefaultWallpaperTheme=Next\n"
    )
    return SystemPaths(
        templates=TEMPLATES,
        plasma_base=plasma,
    )


def build_fixture_theme(tmp: Path, name: str = "TestTheme", **updates):
    options = ThemeOptions(resolutions=[(320, 180)]).normalized()
    if updates:
        from kdethemegen.model.options import apply_updates

        options = apply_updates(options, updates)
        data = options.to_dict()
        data["resolutions"] = [[320, 180]]
        options = ThemeOptions.from_dict(data)
    paths = make_fake_paths(tmp / "fixtures")
    theme = build_theme(
        IMAGE, name, tmp / "library", options=options, paths=paths
    )
    return theme, paths
