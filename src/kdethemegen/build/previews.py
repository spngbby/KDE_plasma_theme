"""Preview model shared by the GUI: CSS driven by the same options/palette."""

from __future__ import annotations

from pathlib import Path

from ..imaging.ffmpeg import ImageRenderer
from ..model import color as c
from ..model.options import DecorationOptions, PlasmaOptions, ThemeOptions
from ..model.palette import PALETTE_FIELDS, Palette

_CSS_TEMPLATE = """
.tg-wall { background-color: __background__; }
.tg-dim { background-color: __dim__; }
.tg-window { background-color: __surface__; border-style: solid; border-color: __surface_alt__; border-left-width: __border_left__px; border-right-width: __border_right__px; border-bottom-width: __border_bottom__px; border-top-width: 1px; border-radius: 10px; }
.tg-titlebar { background-color: __header__; border-radius: 10px 10px 0 0; padding: 6px 8px; min-height: __title_height__px; }
.tg-title { color: __text__; font-weight: 700; font-size: 11px; }
.tg-winbtn { min-width: __button_size__px; min-height: __button_size__px; border-radius: __button_radius__px; background-color: __button__; color: __text_muted__; font-size: 8px; }
.tg-close { background-color: __accent__; color: __accent_text__; }
.tg-sidebar { background-color: __surface_alt__; border-radius: 0 0 0 10px; padding: 8px; }
.tg-row { color: __text__; padding: 3px 6px; border-radius: 5px; font-size: 10px; }
.tg-row-active { background-color: __accent__; color: __accent_text__; }
.tg-view { background-color: __surface__; padding: 10px; }
.tg-heading { color: __text__; font-weight: 700; font-size: 13px; }
.tg-muted { color: __text_muted__; font-size: 10px; }
.tg-entry { background-color: __surface_alt__; color: __text_muted__; border: 1px solid __button__; border-radius: 6px; padding: 4px 8px; font-size: 10px; }
.tg-button { background-color: __button__; color: __text__; border: 1px solid __surface_alt__; border-radius: 6px; padding: 4px 10px; font-size: 10px; }
.tg-button-accent { background-color: __accent__; color: __accent_text__; border: 1px solid __accent__; border-radius: 6px; padding: 4px 10px; font-size: 10px; font-weight: 700; }
.tg-badge-negative { color: __negative__; font-size: 9px; }
.tg-badge-neutral { color: __neutral__; font-size: 9px; }
.tg-badge-positive { color: __positive__; font-size: 9px; }
.tg-link { color: __link__; font-size: 10px; }
.tg-panel { background-color: __panel__; border: 1px solid rgba(255, 255, 255, 0.24); border-radius: 10px; padding: 5px 8px; }
.tg-panel-disabled { background-color: __surface_alt__; border-color: __button__; }
.tg-panel-item { background-color: rgba(0, 0, 0, 0.16); color: __accent_text__; border-radius: 6px; padding: 4px 9px; font-size: 9px; }
.tg-panel-accent { background-color: __accent_text__; color: __accent__; border-radius: 6px; padding: 4px 9px; font-size: 9px; font-weight: 700; }
.tg-ring { border: 4px solid __accent__; border-radius: 9999px; background-color: transparent; }
.tg-splash-text { color: __text__; font-weight: 700; font-size: 14px; }
.tg-login-card { background-color: __surface__; border: 1px solid __surface_alt__; border-radius: 12px; padding: 16px; }
.tg-swatch { border-radius: 5px; border: 1px solid __surface_alt__; }
.tg-role { color: __text__; font-size: 9px; }
.tg-hex { color: __text_muted__; font-size: 9px; }
"""


def _rgb_no_alpha(rgb: tuple[int, int, int]) -> str:
    return f"{rgb[0]}, {rgb[1]}, {rgb[2]}"


def build_css(palette: Palette,
              decoration: DecorationOptions | None = None,
              plasma: PlasmaOptions | None = None,
              *, panel_alpha: float | None = None,
              panel_darken: float | None = None) -> str:
    hexes = palette.as_hex()
    deco = (decoration or DecorationOptions()).normalized()
    plasma = (plasma or PlasmaOptions()).normalized()
    alpha = plasma.panel_alpha if panel_alpha is None else panel_alpha
    darken = plasma.panel_darken if panel_darken is None else panel_darken
    alpha = max(0.0, min(1.0, float(alpha) / 100.0)) * 0.85
    panel_rgb = c.mix(palette.accent, (0, 0, 0), darken)
    css = _CSS_TEMPLATE
    for name in PALETTE_FIELDS:
        css = css.replace(f"__{name}__", hexes[name])
    css = css.replace("__dim__",
                      f"rgba({_rgb_no_alpha(palette.background)}, 0.35)")
    css = css.replace("__panel__",
                      f"rgba({_rgb_no_alpha(panel_rgb)}, {alpha:.2f})")
    css = css.replace("__border_left__", str(deco.border_left))
    css = css.replace("__border_right__", str(deco.border_right))
    css = css.replace("__border_bottom__", str(deco.border_bottom))
    css = css.replace("__button_size__", str(deco.button_size))
    css = css.replace("__button_radius__", str(max(2, deco.button_size // 2)))
    css = css.replace("__title_height__", str(deco.title_height))
    swatches = "\n".join(
        f".tg-swatch-{name} {{ background-color: {hexes[name]}; }}"
        for name in PALETTE_FIELDS
    )
    return css + "\n" + swatches + "\n"


def render_preview_assets(image: Path | str, options: ThemeOptions,
                          renderer: ImageRenderer,
                          cache_dir: Path | str) -> dict[str, Path]:
    """Render wallpaper/splash/login preview thumbnails."""

    image = Path(image)
    options = options.normalized()
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    assets: dict[str, Path] = {}
    assets["wallpaper"] = renderer.render(
        image, 640, 360, blur=options.wallpaper.blur,
        darken=options.wallpaper.darken,
    )
    assets["splash"] = renderer.render(
        image, 640, 360, blur=options.splash.blur,
        darken=options.splash.darken,
    )
    assets["login"] = renderer.render(image, 640, 360)
    return assets


def preview_cache_dir(default: Path | None = None) -> Path:
    import os

    override = os.environ.get("KDETHEMEGEN_CACHE")
    if override:
        return Path(override).expanduser()
    if default is not None:
        return default
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "kdethemegen" / "preview"
