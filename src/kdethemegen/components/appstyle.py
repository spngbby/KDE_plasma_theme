"""Kvantum application-style package recoloured from the bundled template."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from ..build.context import BuildContext
from ..model import color as c
from ..model.options import (
    appstyle_bool_value,
    appstyle_toolbar_value,
    widget_style_name,
)
from ..model.palette import Palette
from .base import ComponentResult, ThemeComponent

HEX_RE = re.compile(r"#([0-9a-fA-F]{6})([0-9a-fA-F]{2})?")


def tonal_map(rgb: tuple[int, int, int], palette: Palette) -> tuple[int, int, int]:
    """Map a source colour onto the palette, keeping its luminance."""

    lum = c.luminance(rgb)
    if c.saturation(rgb) >= 0.22:
        return c.set_luminance(palette.accent, c.clamp(lum, 0.03, 0.94))
    tint = palette.background if lum < 0.5 else palette.text
    tinted = c.mix(rgb, tint, 0.18)
    return c.set_luminance(tinted, lum)


def remap_hex_colors(text: str, palette: Palette) -> str:
    def replace(match: re.Match[str]) -> str:
        rgb = c.parse_hex("#" + match.group(1))
        alpha = match.group(2) or ""
        return c.to_hex(tonal_map(rgb, palette)) + alpha

    return HEX_RE.sub(replace, text)


def _override_section(text: str, section: str,
                      overrides: dict[str, str]) -> str:
    lines = text.splitlines()
    output: list[str] = []
    current = None
    seen: set[str] = set()
    for line in lines:
        header = re.match(r"^\[(.+)\]$", line.strip())
        if header:
            current = header.group(1)
        if current == section and "=" in line:
            key = line.split("=", 1)[0].strip()
            if key in overrides:
                output.append(f"{key}={overrides[key]}")
                seen.add(key)
                continue
        output.append(line)
    missing = {k: v for k, v in overrides.items() if k not in seen}
    if missing:
        output.append(f"[{section}]")
        output.extend(f"{k}={v}" for k, v in missing.items())
    return "\n".join(output) + "\n"


def _general_colors(p: Palette) -> dict[str, str]:
    return {
        "window.color": c.to_hex(p.background),
        "base.color": c.to_hex(p.surface),
        "alt.base.color": c.to_hex(p.surface_alt),
        "button.color": c.to_hex(p.button),
        "light.color": c.to_hex(c.mix(p.text, p.background, 0.55)),
        "mid.light.color": c.to_hex(c.mix(p.text, p.background, 0.42)),
        "dark.color": c.to_hex(c.mix(p.surface, (0, 0, 0), 0.4)),
        "mid.color": c.to_hex(c.mix(p.background, p.surface, 0.5)),
        "highlight.color": c.to_hex(p.accent),
        "inactive.highlight.color": c.to_hex(c.mix(p.accent, (0, 0, 0), 0.2)),
        "text.color": c.to_hex(p.text),
        "window.text.color": c.to_hex(p.text),
        "button.text.color": c.to_hex(p.text),
        "disabled.text.color": c.to_hex(p.text_muted),
        "tooltip.text.color": c.to_hex(p.text),
        "highlight.text.color": c.to_hex(p.accent_text),
        "link.color": c.to_hex(p.link),
    }


def build_kvantum(templates: Path, target: Path, theme_id: str,
                  palette: Palette) -> Path:
    base = templates / "kvantum"
    if not (base / "KvDarkRed.kvconfig").is_file():
        raise FileNotFoundError(f"Kvantum template missing: {base}")
    target.mkdir(parents=True, exist_ok=True)

    config = (base / "KvDarkRed.kvconfig").read_text()
    config = remap_hex_colors(config, palette)
    config = _override_section(config, "GeneralColors", _general_colors(palette))
    config = re.sub(r"^comment=.*$", "comment=Image-derived Kvantum theme",
                    config, flags=re.MULTILINE)
    config = re.sub(r"^author=.*$", "author=kdethemegen", config, flags=re.MULTILINE)
    (target / f"{theme_id}.kvconfig").write_text(config)

    svg = (base / "KvDarkRed.svg").read_text()
    (target / f"{theme_id}.svg").write_text(remap_hex_colors(svg, palette))
    for extra in ("COPYING", "LICENSE"):
        source = base / extra
        if source.exists():
            shutil.copy2(source, target / extra)
    return target


class AppStyleComponent(ThemeComponent):
    id = "kvantum"
    kind = "kvantum"

    def build(self, ctx: BuildContext) -> ComponentResult:
        ctx.note("recolouring Kvantum application style")
        rel = f"kvantum/{ctx.theme_id}"
        build_kvantum(ctx.paths.templates, ctx.out / rel, ctx.theme_id,
                      ctx.palette)
        style_options = ctx.options.appstyle.normalized()
        style = widget_style_name(style_options.widget_style)
        defaults = [
            ("kdeglobals][KDE", {
                "widgetStyle": style,
                "ShowIconsOnPushButtons": appstyle_bool_value(
                    style_options.icons_on_buttons
                ),
                "ShowIconsInMenuItems": appstyle_bool_value(
                    style_options.icons_in_menus
                ),
            }),
            ("kdeglobals][Toolbar style", {
                "ToolButtonStyle": appstyle_toolbar_value(
                    style_options.main_toolbar_label
                ),
                "ToolButtonStyleOtherToolbars": appstyle_toolbar_value(
                    style_options.secondary_toolbar_label
                ),
            }),
        ]
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=ctx.theme_id,
            path=rel,
            defaults=defaults,
        )
