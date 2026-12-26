"""Plasma boot splash generator (embedded in the Global Theme package)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..build.context import BuildContext
from ..model.options import SplashOptions
from ..model.palette import Palette
from .base import ComponentResult, ThemeComponent

SPLASH_QML = """import QtQuick

Rectangle {{
    id: root
    color: "{background}"

    property int stage

    Image {{
        anchors.fill: parent
        source: "images/background.png"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        opacity: 0.85
    }}

    Rectangle {{
        anchors.fill: parent
        color: "{background}"
        opacity: 0.35
    }}

    Column {{
        anchors.centerIn: parent
        spacing: 22

        Item {{
            width: 64
            height: 64
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {{
                anchors.fill: parent
                radius: width / 2
                color: "transparent"
                border.width: 4
                border.color: "{accent}"
                opacity: 0.65

                RotationAnimator on rotation {{
                    from: 0
                    to: 360
                    duration: 1600
                    loops: Animation.Infinite
                    running: true
                }}
            }}

            Rectangle {{
                width: 10
                height: 10
                radius: 5
                color: "{accent}"
                anchors.horizontalCenter: parent.horizontalCenter
                y: -3
            }}
        }}

        Text {{
            anchors.horizontalCenter: parent.horizontalCenter
            color: "{text}"
            font.pixelSize: 15
            text: {message}
        }}
    }}

    Text {{
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 24
        color: "{muted}"
        font.pixelSize: 12
        text: "plasma"
    }}
}}
"""


def build_splash(renderer, target_lookfeel: Path, theme_id: str, image: Path,
                 palette: Palette, resolution: tuple[int, int],
                 options: SplashOptions | None = None) -> Path:
    splash = target_lookfeel / "contents" / "splash"
    images = splash / "images"
    images.mkdir(parents=True, exist_ok=True)
    settings = (options or SplashOptions()).normalized()
    width, height = resolution
    rendered = renderer.render(
        image, width, height, blur=settings.blur, darken=settings.darken
    )
    shutil.copy2(rendered, images / "background.png")
    message = settings.message.replace("{name}", theme_id)
    hexes = palette.as_hex()
    (splash / "Splash.qml").write_text(
        SPLASH_QML.format(
            background=hexes["background"],
            accent=hexes["accent"],
            text=hexes["text"],
            muted=hexes["text_muted"],
            message=json.dumps(message),
        )
    )
    return splash


class SplashComponent(ThemeComponent):
    id = "splash"
    kind = "embedded"

    def build(self, ctx: BuildContext) -> ComponentResult | None:
        if not ctx.options.splash.enabled:
            return None
        ctx.note("building splash screen")
        build_splash(
            ctx.renderer, ctx.lookfeel_dir, ctx.theme_id, ctx.image,
            ctx.palette, ctx.options.resolutions[0], ctx.options.splash,
        )
        rel = (
            f"look-and-feel/{ctx.look_and_feel_id}/contents/splash"
        )
        return ComponentResult(
            id=self.id,
            kind=self.kind,
            name=ctx.look_and_feel_id,
            path=rel,
            defaults=[(
                "ksplashrc][KSplash", {"Theme": ctx.look_and_feel_id}
            )],
        )
