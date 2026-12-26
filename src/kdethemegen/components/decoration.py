"""Built-in KWin window-decoration selection component."""

from __future__ import annotations

from ..build.context import BuildContext
from ..model.decorations import decoration_config
from .base import ComponentResult, ThemeComponent


class DecorationComponent(ThemeComponent):
    id = "decoration"
    kind = "decoration"

    def build(self, ctx: BuildContext) -> ComponentResult:
        ctx.note("selecting window decoration")
        style = ctx.options.decoration.style
        library, theme = decoration_config(style)
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=style,
            path="",
            defaults=[(
                "kwinrc][org.kde.kdecoration2",
                {
                    "library": library,
                    "theme": theme,
                },
            )],
        )
