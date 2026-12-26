"""Aurorae window decoration generator."""

from __future__ import annotations

import shutil
from pathlib import Path

from ..build.context import BuildContext
from ..model import color as c
from ..model.options import DecorationOptions
from ..model.palette import Palette
from .base import ComponentResult, ThemeComponent

RC_TEMPLATE = """[General]
ActiveTextColor={active}
InactiveTextColor={inactive}
UseTextShadow={UseTextShadow}
Shadow={Shadow}
Animation={Animation}
TitleAlignment={TitleAlignment}
TitleVerticalAlignment={TitleVerticalAlignment}
DecorationPosition={DecorationPosition}
LeftButtons={LeftButtons}
RightButtons={RightButtons}

[Layout]
BorderBottom={BorderBottom}
BorderLeft={BorderLeft}
BorderRight={BorderRight}
ButtonHeight={ButtonHeight}
ButtonMarginTop={ButtonMarginTop}
ButtonSpacing={ButtonSpacing}
ButtonWidth={ButtonWidth}
ExplicitButtonSpacer={ExplicitButtonSpacer}
PaddingBottom={PaddingBottom}
PaddingLeft={PaddingLeft}
PaddingRight={PaddingRight}
PaddingTop={PaddingTop}
TitleBorderLeft={TitleBorderLeft}
TitleBorderRight={TitleBorderRight}
TitleEdgeBottom={TitleEdgeBottom}
TitleEdgeBottomMaximized={TitleEdgeBottomMaximized}
TitleEdgeLeft={TitleEdgeLeft}
TitleEdgeLeftMaximized={TitleEdgeLeftMaximized}
TitleEdgeRight={TitleEdgeRight}
TitleEdgeRightMaximized={TitleEdgeRightMaximized}
TitleEdgeTop={TitleEdgeTop}
TitleEdgeTopMaximized={TitleEdgeTopMaximized}
TitleHeight={TitleHeight}
"""

METADATA_TEMPLATE = """[Desktop Entry]
Name={name}
Comment=Image-derived Aurorae window decoration
X-KDE-PluginInfo-Name={name}
X-KDE-PluginInfo-Version=1.0
X-KDE-PluginInfo-Author=kdethemegen
X-KDE-PluginInfo-Email=
X-KDE-PluginInfo-Website=
X-KDE-PluginInfo-License=GPL-3.0-or-later
Type=Application
X-KDE-PluginInfo-EnabledByDefault=true
"""


def build_decoration(templates: Path, target: Path, theme_id: str,
                     palette: Palette,
                     options: DecorationOptions | None = None) -> Path:
    source = templates / "aurorae"
    if not source.is_dir():
        raise FileNotFoundError(f"Aurorae template missing: {source}")
    target.mkdir(parents=True, exist_ok=True)
    for svg in sorted(source.glob("*.svg")):
        shutil.copy2(svg, target / svg.name)
    license_file = source / "LICENSE"
    if license_file.exists():
        shutil.copy2(license_file, target / "LICENSE")
    (target / "metadata.desktop").write_text(
        METADATA_TEMPLATE.format(name=theme_id)
    )
    settings = (options or DecorationOptions()).normalized()
    (target / f"{theme_id}rc").write_text(
        RC_TEMPLATE.format(
            active=c.to_kde(palette.text),
            inactive=c.to_kde(palette.text_muted),
            **settings.rc_values(),
        )
    )
    return target


class DecorationComponent(ThemeComponent):
    id = "decoration"
    kind = "aurorae"

    def build(self, ctx: BuildContext) -> ComponentResult:
        ctx.note("building window decoration")
        rel = f"aurorae/{ctx.theme_id}"
        build_decoration(ctx.paths.templates, ctx.out / rel, ctx.theme_id,
                         ctx.palette, ctx.options.decoration)
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=ctx.theme_id,
            path=rel,
            defaults=[(
                "kwinrc][org.kde.kdecoration2",
                {
                    "library": "org.kde.kwin.aurorae",
                    "theme": ctx.theme_id,
                },
            )],
        )
