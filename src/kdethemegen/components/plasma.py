"""Plasma desktop style generator (panel backgrounds follow the palette)."""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path

from ..build.context import BuildContext
from ..model import color as c
from ..model.palette import Palette
from .base import ComponentResult, ThemeComponent
from .colors import build_scheme, render_scheme

PLASMARC = """[Wallpaper]
defaultWallpaperTheme=Next
defaultFileSuffix=.png
defaultWidth=1920
defaultHeight=1080

[AdaptiveTransparency]
enabled=true
"""

PANEL_VARIANTS = ("", "opaque", "solid", "translucent")
COLOR_CLASS = re.compile(r"(\.ColorScheme-([A-Za-z]+)\s*\{)(.*?)(\})", re.S)
BACKGROUND_ELEMENT = re.compile(
    r'<[^<>]*?\bclass="ColorScheme-Background"[^<>]*>', re.S
)


def _plasmarc(base: Path) -> str:
    try:
        return (base / "plasmarc").read_text()
    except OSError:
        return PLASMARC


def _recolor_svg(text: str, palette: Palette, darken: float = 0.0) -> str:
    colors = {
        "Background": c.to_hex(c.mix(palette.accent, (0, 0, 0), darken)),
        "Text": palette.as_hex()["accent_text"],
    }
    previous: dict[str, str] = {}
    for match in COLOR_CLASS.finditer(text):
        name = match.group(2)
        if name in colors:
            for value in re.findall(r"#[0-9a-fA-F]{6}", match.group(3)):
                previous[value.lower()] = colors[name]

    def replace_class(match: re.Match[str]) -> str:
        name = match.group(2)
        if name not in colors:
            return match.group(0)
        body = re.sub(r"#[0-9a-fA-F]{6}", colors[name], match.group(3))
        return match.group(1) + body + match.group(4)

    text = COLOR_CLASS.sub(replace_class, text)
    for old, new in previous.items():
        text = re.sub(re.escape(old), new, text, flags=re.I)
    return _pin_background(text, colors["Background"])


def _pin_background(text: str, color: str) -> str:
    def replace_element(match: re.Match[str]) -> str:
        tag = re.sub(r'\s+class="ColorScheme-Background"', "", match.group(0))
        return tag.replace("currentColor", color)

    return BACKGROUND_ELEMENT.sub(replace_element, text)


def _read_svg(source: Path) -> str:
    if source.suffix == ".svgz":
        return gzip.decompress(source.read_bytes()).decode()
    return source.read_text()


def _apply_alpha(text: str, alpha: int) -> str:
    if alpha >= 100:
        return text
    return re.sub(
        r"(<svg\b[^>]*?)(>)",
        rf'\1 opacity="{alpha / 100:.2f}"\2',
        text, count=1,
    )


def _write_panel_backgrounds(target: Path, base: Path, palette: Palette,
                             panel_alpha: int, panel_darken: float) -> int:
    written = 0
    for variant in PANEL_VARIANTS:
        folder = Path(variant) / "widgets" if variant else Path("widgets")
        source = base / folder / "panel-background.svgz"
        if not source.exists():
            source = source.with_suffix(".svg")
        if not source.exists():
            continue
        output = target / folder / "panel-background.svg"
        output.parent.mkdir(parents=True, exist_ok=True)
        text = _recolor_svg(_read_svg(source), palette, panel_darken)
        output.write_text(_apply_alpha(text, panel_alpha))
        compressed = output.with_suffix(".svgz")
        if compressed.exists():
            compressed.unlink()
        written += 1
    return written


def build_plasma_style(target: Path | str, theme_id: str, palette: Palette,
                       *, base: Path | str, panel_alpha: int = 100,
                       panel_darken: float = 0.0) -> Path:
    target = Path(target)
    base = Path(base)
    if not base.is_dir():
        raise FileNotFoundError(f"Plasma base style not found: {base}")
    target.mkdir(parents=True, exist_ok=True)
    metadata = {
        "KPlugin": {
            "Authors": [{"Name": "kdethemegen"}],
            "Category": "",
            "Description": f"Image-derived Plasma style {theme_id}",
            "Id": theme_id,
            "License": "GPL-3.0-or-later",
            "Name": theme_id,
            "Version": "1.0",
        },
        "X-Plasma-API": "5.0",
    }
    (target / "metadata.json").write_text(json.dumps(metadata, indent=4) + "\n")
    scheme = build_scheme(palette, theme_id, theme_id)
    (target / "colors").write_text(render_scheme(scheme))
    (target / "plasmarc").write_text(_plasmarc(base))
    if not _write_panel_backgrounds(
        target, base, palette, panel_alpha, panel_darken
    ):
        raise FileNotFoundError(
            f"no panel-background.svg(.svgz) found under {base}"
        )
    return target


class PlasmaStyleComponent(ThemeComponent):
    id = "plasma"
    kind = "plasma_style"

    def build(self, ctx: BuildContext) -> ComponentResult | None:
        if not ctx.options.plasma.enabled:
            return None
        ctx.note("building Plasma style")
        rel = f"plasma/{ctx.theme_id}"
        build_plasma_style(
            ctx.out / rel, ctx.theme_id, ctx.palette,
            base=ctx.paths.plasma_base,
            panel_alpha=ctx.options.plasma.panel_alpha,
            panel_darken=ctx.options.plasma.panel_darken,
        )
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=ctx.theme_id,
            path=rel,
            defaults=[("plasmarc][Theme", {"name": ctx.theme_id})],
        )
