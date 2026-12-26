"""Preview model shared by the GUI: CSS driven by the same options/palette."""

from __future__ import annotations

from pathlib import Path

from ..imaging.ffmpeg import ImageRenderer
from ..model import color as c
from ..model.decorations import (
    BREEZE_LIBRARY,
    PLASTIK_LIBRARY,
    PLASTIK_THEME,
    AuroraePreviewSpec,
    decoration_config,
    decoration_label,
)
from ..model.options import PlasmaOptions, ThemeOptions
from ..model.palette import PALETTE_FIELDS, Palette

_CSS_TEMPLATE = """
.tg-wall { background-color: __background__; }
.tg-dim { background-color: __dim__; }
.tg-window { background-color: __surface__; border-style: solid; border-color: __surface_alt__; border-left-width: 1px; border-right-width: 1px; border-bottom-width: 4px; border-top-width: 1px; border-radius: 10px; }
.tg-titlebar { background-color: __header__; border-radius: 10px 10px 0 0; padding: 6px 8px; min-height: 16px; }
.tg-title { color: __text__; font-weight: 700; font-size: 11px; }
.tg-winbtn { min-width: 22px; min-height: 22px; border-radius: 11px; background-color: __button__; color: __text_muted__; font-size: 8px; }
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
.tg-caption { color: __text__; background-color: rgba(0, 0, 0, 0.5); border-radius: 8px; padding: 4px 10px; font-size: 10px; }
.tg-menu-row { padding: 2px 0; }
.tg-menu-item { color: __text__; font-size: 9px; }
.tg-toolbar-row { padding: 2px 0; }
.tg-toolbar-item { color: __text__; font-size: 9px; }
.tg-app-fusion .tg-view { background-color: __surface_alt__; }
.tg-app-fusion .tg-button, .tg-app-fusion .tg-button-accent, .tg-app-fusion .tg-entry, .tg-app-fusion .tg-row { border-radius: 2px; }
.tg-app-breeze .tg-view { background-color: __surface__; }
.tg-app-breeze .tg-button, .tg-app-breeze .tg-button-accent, .tg-app-breeze .tg-entry { border-radius: 7px; }
.tg-app-breeze .tg-row-active { border-radius: 6px; }
.tg-app-kvantum .tg-view { background-color: __background__; }
.tg-app-kvantum .tg-button { border-radius: 9px; border: 1px solid __accent__; background-color: __surface_alt__; }
.tg-app-kvantum .tg-button-accent { border-radius: 9px; border: 2px solid __text__; }
.tg-app-kvantum .tg-entry { border: 2px solid __accent__; border-radius: 8px; }
.tg-deco-breeze { border-radius: 12px; border-color: __surface_alt__; }
.tg-deco-breeze .tg-titlebar { border-radius: 12px 12px 0 0; background-color: __header__; }
.tg-deco-breeze .tg-winbtn { border-radius: 9999px; }
.tg-deco-breeze .tg-close { background-color: __accent__; }
.tg-deco-plastik { border-radius: 2px; border-left-width: 2px; border-right-width: 2px; border-bottom-width: 5px; border-top-width: 2px; border-color: __button__; }
.tg-deco-plastik .tg-titlebar { border-radius: 0; background-color: __button__; border-bottom: 1px solid __surface_alt__; }
.tg-deco-plastik .tg-winbtn { border-radius: 2px; background-color: __surface_alt__; color: __text__; }
.tg-deco-plastik .tg-close { background-color: __accent__; }
.tg-deco-aurorae { border-radius: 10px; border-color: __accent__; }
.tg-deco-aurorae .tg-titlebar { border-bottom: 2px solid __accent__; }
.tg-deco-aurorae .tg-winbtn { border-radius: 6px; }
"""

APPSTYLE_LABELS = {
    "fusion": "Fusion",
    "breeze": "Breeze",
    "kvantum": "Kvantum",
}

APPSTYLE_CLASSES = {
    "fusion": "tg-app-fusion",
    "breeze": "tg-app-breeze",
    "kvantum": "tg-app-kvantum",
}

TOOLBAR_LAYOUTS = {
    "none": (True, False, False),
    "text-only": (False, True, False),
    "beside-icons": (True, True, False),
    "below-icon": (True, True, True),
}


def appstyle_label(style: str) -> str:
    cleaned = str(style or "").strip().lower()
    return APPSTYLE_LABELS.get(cleaned, APPSTYLE_LABELS["fusion"])


def appstyle_class(style: str) -> str:
    cleaned = str(style or "").strip().lower()
    return APPSTYLE_CLASSES.get(cleaned, APPSTYLE_CLASSES["fusion"])


def decoration_class(style: str) -> str:
    library, theme = decoration_config(style)
    if library == BREEZE_LIBRARY:
        return "tg-deco-breeze"
    if library == PLASTIK_LIBRARY and theme == PLASTIK_THEME:
        return "tg-deco-plastik"
    return "tg-deco-aurorae"


def toolbar_layout(choice: str) -> tuple[bool, bool, bool]:
    """Return (show_icon, show_text, vertical) for a toolbar label choice."""

    cleaned = str(choice or "").strip().lower()
    return TOOLBAR_LAYOUTS.get(cleaned, TOOLBAR_LAYOUTS["beside-icons"])


def decoration_display_name(style: str) -> str:
    return decoration_label(style)


def aurorae_preview_css(spec: AuroraePreviewSpec, palette: Palette) -> str:
    hexes = palette.as_hex()
    accent = (
        c.to_hex(spec.accent_color) if spec.accent_color
        else hexes["accent"]
    )
    titlebar = (
        c.to_hex(spec.background_color) if spec.background_color
        else hexes["header"]
    )
    title_text = (
        c.to_hex(spec.active_text_color) if spec.active_text_color
        else hexes["text"]
    )
    if spec.background_color:
        button = c.to_hex(c.mix(spec.background_color, (255, 255, 255), 0.12))
    else:
        button = hexes["button"]
    radius = max(2, min(spec.button_width, spec.button_height) // 2)
    return f"""
.tg-deco-aurorae {{
    border-left-width: {spec.border_left}px;
    border-right-width: {spec.border_right}px;
    border-bottom-width: {spec.border_bottom}px;
    border-color: {accent};
}}
.tg-deco-aurorae .tg-titlebar {{
    background-color: {titlebar};
    border-bottom: 1px solid {accent};
}}
.tg-deco-aurorae .tg-title {{ color: {title_text}; }}
.tg-deco-aurorae .tg-winbtn {{
    min-width: {spec.button_width}px;
    min-height: {spec.button_height}px;
    border-radius: {radius}px;
    background-color: {button};
    color: {title_text};
}}
.tg-deco-aurorae .tg-close {{ background-color: {accent}; }}
"""


def _rgb_no_alpha(rgb: tuple[int, int, int]) -> str:
    return f"{rgb[0]}, {rgb[1]}, {rgb[2]}"


def build_css(palette: Palette,
              plasma: PlasmaOptions | None = None,
              *, panel_alpha: float | None = None,
              panel_darken: float | None = None) -> str:
    hexes = palette.as_hex()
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
