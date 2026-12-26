"""Build a complete, self-contained theme package from one image."""

from __future__ import annotations

import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from ..components.appstyle import AppStyleComponent
from ..components.base import ComponentResult
from ..components.colors import ColorsComponent
from ..components.decoration import DecorationComponent
from ..components.lookandfeel import LookAndFeelComponent
from ..components.plasma import PlasmaStyleComponent
from ..components.splash import SplashComponent
from ..components.wallpaper import WallpaperComponent
from ..imaging.ffmpeg import temporary_cache
from ..library.library import default_library
from ..model.manifest import (
    SCHEMA_VERSION,
    look_and_feel_id,
    sanitize,
    write_manifest,
)
from ..model.options import ThemeOptions
from ..paths import SystemPaths
from .context import BuildContext

COMPONENTS = (
    ColorsComponent(),
    AppStyleComponent(),
    DecorationComponent(),
    PlasmaStyleComponent(),
    WallpaperComponent(),
    SplashComponent(),
)


def build_theme(image: Path | str, name: str, out_root: Path | str | None = None,
                *, options: ThemeOptions | None = None,
                paths: SystemPaths | None = None,
                log: Callable[[str], None] | None = None) -> Path:
    """Build every enabled component into ``out_root/<ThemeId>`` atomically."""

    image = Path(image)
    if not image.is_file():
        raise FileNotFoundError(f"image not found: {image}")
    theme_id = sanitize(name)
    if not theme_id:
        raise ValueError("theme name is empty after sanitising")
    lfid = look_and_feel_id(theme_id)
    options = (options or ThemeOptions()).normalized()
    paths = paths or SystemPaths.detect()
    out_root = Path(out_root) if out_root is not None else default_library()
    out_root.mkdir(parents=True, exist_ok=True)

    staging = out_root / f".{theme_id}.staging-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    renderer, temp = temporary_cache()
    try:
        note = (lambda message: log(message)) if log else (lambda _m: None)
        staging.mkdir(parents=True)
        suffix = image.suffix.lower() or ".img"
        source_asset = f"source{suffix}"
        shutil.copy2(image, staging / source_asset)

        note("extracting palette")
        from ..imaging.ffmpeg import extract_palette

        palette = extract_palette(image).with_overrides(options.palette)

        ctx = BuildContext(
            image=image,
            theme_id=theme_id,
            look_and_feel_id=lfid,
            options=options,
            palette=palette,
            paths=paths,
            out=staging,
            renderer=renderer,
            log=log,
        )
        results: list[ComponentResult] = []
        for component in COMPONENTS:
            result = component.build(ctx)
            if result is not None:
                results.append(result)
                ctx.results.append(result)
                ctx.defaults.extend(result.defaults)

        result = LookAndFeelComponent().build(ctx)
        results.append(result)
        ctx.results.append(result)

        manifest = {
            "schema_version": SCHEMA_VERSION,
            "name": theme_id,
            "look_and_feel_id": lfid,
            "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source_image": str(image.resolve()),
            "source_asset": source_asset,
            "palette": palette.as_hex(),
            "resolutions": [list(r) for r in options.resolutions],
            "options": options.to_dict(),
            "components": {
                entry.id: entry.manifest_entry() for entry in results
            },
        }
        write_manifest(staging, manifest)

        target = out_root / theme_id
        if target.exists():
            shutil.rmtree(target)
        staging.replace(target)
        note(f"done: {target}")
        return target
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    finally:
        temp.cleanup()
