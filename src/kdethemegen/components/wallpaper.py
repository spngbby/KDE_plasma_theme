"""Plasma wallpaper KPackage generator."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..build.context import BuildContext
from .base import ComponentResult, ThemeComponent


def build_wallpaper(renderer, image: Path, target: Path, theme_id: str,
                    resolutions: list[tuple[int, int]], *,
                    blur: int = 0, darken: float = 0.0) -> Path:
    target.mkdir(parents=True, exist_ok=True)
    images = target / "contents" / "images"
    images.mkdir(parents=True, exist_ok=True)
    for width, height in resolutions:
        rendered = renderer.render(image, width, height, blur=blur,
                                   darken=darken)
        shutil.copy2(rendered, images / f"{width}x{height}.png")
    metadata = {
        "KPlugin": {
            "Authors": [{"Name": "kdethemegen"}],
            "Id": theme_id,
            "Name": theme_id,
            "License": "GPL-3.0-or-later",
            "Description": f"Image-derived wallpaper for {theme_id}",
        },
        "X-KDE-PluginInfo-Name": theme_id,
    }
    (target / "metadata.json").write_text(json.dumps(metadata, indent=4) + "\n")
    return target


class WallpaperComponent(ThemeComponent):
    id = "wallpaper"
    kind = "wallpaper"

    def build(self, ctx: BuildContext) -> ComponentResult | None:
        if not ctx.options.wallpaper.enabled:
            return None
        ctx.note("rendering wallpaper")
        rel = f"wallpaper/{ctx.theme_id}"
        build_wallpaper(
            ctx.renderer, ctx.image, ctx.out / rel, ctx.theme_id,
            ctx.options.resolutions,
            blur=ctx.options.wallpaper.blur,
            darken=ctx.options.wallpaper.darken,
        )
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=ctx.theme_id,
            path=rel,
            defaults=[("Wallpaper", {"Image": ctx.theme_id})],
        )
