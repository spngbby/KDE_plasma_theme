"""Assemble the complete Global Theme (Look-and-Feel) package."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..build.context import BuildContext
from ..model.options import cursor_theme_name, icon_theme_name
from .base import ComponentResult, ThemeComponent


def merge_defaults(
    entries: list[tuple[str, dict[str, str]]],
) -> list[tuple[str, dict[str, str]]]:
    merged: dict[str, dict[str, str]] = {}
    for section, values in entries:
        target = merged.setdefault(section, {})
        target.update(values)
    return list(merged.items())


def render_defaults(entries: list[tuple[str, dict[str, str]]]) -> str:
    blocks: list[str] = []
    for section, values in merge_defaults(entries):
        lines = [f"[{section}]"]
        lines.extend(f"{key}={value}" for key, value in values.items())
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def fallback_defaults(ctx: BuildContext) -> list[tuple[str, dict[str, str]]]:
    entries: list[tuple[str, dict[str, str]]] = []
    sections = {section for section, _values in ctx.defaults}
    fixed = ctx.options.fixed
    # Icons and cursors are not generated: the Global Theme selects installed
    # Breeze icon and cursor themes.
    entries.append(("kdeglobals][Icons",
                    {"Theme": icon_theme_name(ctx.options.icons.theme)}))
    entries.append(("kcminputrc][Mouse",
                    {"cursorTheme": cursor_theme_name(ctx.options.cursors.color)}))
    if "plasmarc][Theme" not in sections:
        entries.append(("plasmarc][Theme",
                        {"name": fixed.plasma_fallback}))
    return entries


def lookfeel_metadata(theme_id: str, lfid: str) -> dict:
    return {
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [{"Name": "kdethemegen"}],
            "Category": "",
            "Description": f"Image-derived dark theme {theme_id}",
            "Id": lfid,
            "License": "GPL-3.0-or-later",
            "Name": theme_id,
            "Version": "1.0",
            "Website": "",
        },
        "X-Plasma-APIVersion": "2",
    }


def build_lookandfeel(ctx: BuildContext) -> Path:
    target = ctx.lookfeel_dir
    contents = target / "contents"
    contents.mkdir(parents=True, exist_ok=True)
    (target / "metadata.json").write_text(
        json.dumps(lookfeel_metadata(ctx.theme_id, ctx.look_and_feel_id),
                   indent=4) + "\n"
    )
    entries = list(ctx.defaults) + fallback_defaults(ctx)
    (contents / "defaults").write_text(render_defaults(entries))

    previews = contents / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    shutil.copy2(
        ctx.renderer.render(ctx.image, 640, 360),
        previews / "preview.png",
    )
    shutil.copy2(
        ctx.renderer.render(ctx.image, 1920, 1080, suffix=".jpg"),
        previews / "fullscreenpreview.jpg",
    )
    return target


class LookAndFeelComponent(ThemeComponent):
    id = "lookandfeel"
    kind = "lookandfeel"

    def build(self, ctx: BuildContext) -> ComponentResult:
        ctx.note("assembling Global Theme")
        build_lookandfeel(ctx)
        rel = f"look-and-feel/{ctx.look_and_feel_id}"
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=ctx.look_and_feel_id,
            path=rel,
        )
