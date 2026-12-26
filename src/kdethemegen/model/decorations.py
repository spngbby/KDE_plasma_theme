"""Discover installed KWin window decorations and map them to config values."""

from __future__ import annotations

import configparser
import json
import os
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from . import color as c

AURORAE_LIBRARY = "org.kde.kwin.aurorae.v2"
AURORAE_THEME_PREFIX = "__aurorae__svg__"
BREEZE_LIBRARY = "org.kde.breeze"
PLASTIK_LIBRARY = "org.kde.kwin.aurorae"
PLASTIK_THEME = "kwin4_decoration_qml_plastik"


@dataclass(frozen=True)
class DecorationChoice:
    id: str
    label: str
    library: str
    theme: str


@dataclass(frozen=True)
class AuroraePreviewSpec:
    left_buttons: str = "MS"
    right_buttons: str = "HIAX"
    title_alignment: str = "center"
    title_height: int = 16
    button_width: int = 20
    button_height: int = 20
    button_spacing: int = 4
    border_bottom: int = 4
    border_left: int = 1
    border_right: int = 1
    active_text_color: tuple[int, int, int] | None = None
    background_color: tuple[int, int, int] | None = None
    accent_color: tuple[int, int, int] | None = None


BREEZE_CHOICE = DecorationChoice(
    "breeze", "Breeze", BREEZE_LIBRARY, "Breeze"
)
PLASTIK_CHOICE = DecorationChoice(
    "plastik", "Plastik", PLASTIK_LIBRARY, PLASTIK_THEME
)


def _data_dirs(data_dirs: list[Path] | None = None) -> list[Path]:
    if data_dirs is not None:
        raw_dirs = [Path(path) for path in data_dirs]
    else:
        home = Path.home()
        xdg_home = os.environ.get("XDG_DATA_HOME")
        user_data = (
            Path(xdg_home).expanduser()
            if xdg_home else home / ".local" / "share"
        )
        raw_dirs = [user_data]
        env_dirs = os.environ.get(
            "XDG_DATA_DIRS", "/usr/local/share:/usr/share"
        )
        raw_dirs.extend(
            Path(part).expanduser()
            for part in env_dirs.split(":")
            if part
        )
    unique: list[Path] = []
    seen: set[str] = set()
    for path in raw_dirs:
        key = str(path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _desktop_name(path: Path, fallback: str) -> str:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read(path, encoding="utf-8")
    except (OSError, configparser.Error):
        return fallback
    try:
        value = parser.get("Desktop Entry", "Name").strip()
    except (configparser.Error, KeyError):
        return fallback
    return value or fallback


def _breeze_installed() -> bool:
    candidates = [
        Path("/usr/lib/qt6/plugins/org.kde.kdecoration3/org.kde.breeze.so"),
        Path("/usr/lib64/qt6/plugins/org.kde.kdecoration3/org.kde.breeze.so"),
    ]
    for base in (Path("/usr"), Path.home() / ".local"):
        candidates.extend(base.glob(
            "lib*/qt6/plugins/org.kde.kdecoration3/org.kde.breeze.so"
        ))
    return any(path.is_file() for path in candidates)


def _qml_choices(root: Path) -> list[DecorationChoice]:
    base = root / "kwin" / "decorations"
    if not base.is_dir():
        return []
    choices: list[DecorationChoice] = []
    for package in sorted(base.iterdir()):
        metadata_path = package / "metadata.json"
        if not package.is_dir() or not metadata_path.is_file():
            continue
        try:
            metadata = json.loads(metadata_path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if metadata.get("KPackageStructure") not in (None,
                                                       "KWin/Decoration"):
            continue
        plugin = metadata.get("KPlugin") or {}
        package_id = str(plugin.get("Id") or package.name)
        label = str(plugin.get("Name") or package_id)
        if package_id == PLASTIK_THEME:
            choices.append(PLASTIK_CHOICE)
        else:
            choices.append(DecorationChoice(
                f"qml:{package_id}", label, PLASTIK_LIBRARY, package_id
            ))
    return choices


def _aurorae_choices(root: Path) -> list[DecorationChoice]:
    base = root / "aurorae" / "themes"
    if not base.is_dir():
        return []
    choices: list[DecorationChoice] = []
    for theme_dir in sorted(base.iterdir()):
        metadata = theme_dir / "metadata.desktop"
        if not theme_dir.is_dir() or not metadata.is_file():
            continue
        name = _desktop_name(metadata, theme_dir.name)
        theme = f"{AURORAE_THEME_PREFIX}{theme_dir.name}"
        choices.append(DecorationChoice(
            theme, name, AURORAE_LIBRARY, theme
        ))
    return choices


def discover_decorations(
    *, data_dirs: list[Path] | None = None, include_builtin: bool = True,
) -> list[DecorationChoice]:
    """Return installed KWin decorations, user themes before system themes."""
    choices: list[DecorationChoice] = []
    seen: set[str] = set()

    def add(choice: DecorationChoice) -> None:
        if choice.id in seen:
            return
        seen.add(choice.id)
        choices.append(choice)

    roots = _data_dirs(data_dirs)
    if include_builtin and _breeze_installed():
        add(BREEZE_CHOICE)
    for root in roots:
        for choice in _qml_choices(root):
            add(choice)
    for root in roots:
        for choice in _aurorae_choices(root):
            add(choice)

    builtin_order = {"breeze": 0, "plastik": 1}
    return sorted(
        choices,
        key=lambda choice: (
            builtin_order.get(choice.id, 2),
            choice.label.casefold(),
            choice.id,
        ),
    )


def decoration_label(style: str | None) -> str:
    """Return the display name for a stored decoration choice."""
    text = str(style or "").strip()
    low = text.lower()
    if not text or low in ("breeze", BREEZE_LIBRARY):
        return BREEZE_CHOICE.label
    if low in ("plastik", PLASTIK_THEME):
        return PLASTIK_CHOICE.label
    for choice in discover_decorations():
        if low in (
            choice.id.lower(), choice.label.lower(), choice.theme.lower()
        ):
            return choice.label
    if text.startswith(AURORAE_THEME_PREFIX):
        return text[len(AURORAE_THEME_PREFIX):]
    if low.startswith("qml:"):
        return text[4:]
    return text


def _parse_color(value: str | None) -> tuple[int, int, int] | None:
    if not value:
        return None
    try:
        parts = [part.strip() for part in value.split(",")]
        red, green, blue = (int(parts[0]), int(parts[1]), int(parts[2]))
    except (ValueError, IndexError):
        return None
    return (
        max(0, min(255, red)),
        max(0, min(255, green)),
        max(0, min(255, blue)),
    )


def _parse_int(parser: configparser.ConfigParser, section: str,
               key: str, default: int) -> int:
    if not parser.has_option(section, key):
        return default
    try:
        return int(float(parser.get(section, key).strip()))
    except (ValueError, configparser.Error):
        return default


def _svg_color_roles(
    svg_path: Path,
) -> tuple[tuple[int, int, int] | None, tuple[int, int, int] | None]:
    try:
        text = svg_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None, None
    counts = Counter(
        match.lower() for match in re.findall(r"#[0-9a-fA-F]{6}", text)
    )
    colors: list[tuple[int, tuple[int, int, int]]] = []
    for token, count in counts.items():
        if token in ("#000000", "#ffffff", "#ff00ff", "#00ff29"):
            continue
        if count < 2:
            continue
        colors.append((count, c.parse_hex(token)))
    colors.sort(key=lambda item: item[0], reverse=True)
    background = None
    accent = None
    for _count, rgb in colors:
        lum = c.luminance(rgb)
        sat = c.saturation(rgb)
        if background is None and lum <= 0.45 and sat <= 0.5:
            background = rgb
        elif accent is None and sat >= 0.35 and 0.2 <= lum <= 0.92:
            accent = rgb
        if background is not None and accent is not None:
            break
    return background, accent


def aurorae_theme_dir(style: str | None,
                      data_dirs: list[Path] | None = None) -> Path | None:
    text = str(style or "").strip()
    if not text.startswith(AURORAE_THEME_PREFIX):
        return None
    name = text[len(AURORAE_THEME_PREFIX):]
    if not name or Path(name).name != name or name in (".", ".."):
        return None
    for root in _data_dirs(data_dirs):
        candidate = root / "aurorae" / "themes" / name
        if candidate.is_dir() and (candidate / "metadata.desktop").is_file():
            return candidate
    return None


def aurorae_preview_spec(
    style: str | None, data_dirs: list[Path] | None = None,
) -> AuroraePreviewSpec | None:
    theme_dir = aurorae_theme_dir(style, data_dirs)
    if theme_dir is None:
        return None
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    rc_path = theme_dir / f"{theme_dir.name}rc"
    try:
        parser.read(rc_path, encoding="utf-8")
    except (OSError, configparser.Error):
        pass

    def text_value(section: str, key: str, default: str) -> str:
        if not parser.has_option(section, key):
            return default
        return parser.get(section, key).strip()

    alignment = text_value("General", "TitleAlignment", "Center").lower()
    if alignment not in ("left", "center", "right"):
        alignment = "center"
    button_width = _parse_int(parser, "Layout", "ButtonWidth", 20)
    button_height = _parse_int(parser, "Layout", "ButtonHeight", 20)
    background, accent = _svg_color_roles(theme_dir / "decoration.svg")
    return AuroraePreviewSpec(
        left_buttons=text_value("General", "LeftButtons", "MS"),
        right_buttons=text_value("General", "RightButtons", "HIAX"),
        title_alignment=alignment,
        title_height=max(0, _parse_int(
            parser, "Layout", "TitleHeight", 16
        )),
        button_width=max(2, button_width),
        button_height=max(2, button_height),
        button_spacing=max(0, _parse_int(
            parser, "Layout", "ButtonSpacing", 4
        )),
        border_bottom=max(0, _parse_int(
            parser, "Layout", "BorderBottom", 4
        )),
        border_left=max(0, _parse_int(
            parser, "Layout", "BorderLeft", 1
        )),
        border_right=max(0, _parse_int(
            parser, "Layout", "BorderRight", 1
        )),
        active_text_color=_parse_color(
            text_value("General", "ActiveTextColor", "")
        ),
        background_color=background,
        accent_color=accent,
    )


def decoration_config(style: str | None) -> tuple[str, str]:
    """Map a stored decoration choice to KWin's (library, theme) pair."""
    text = str(style or "").strip()
    low = text.lower()
    if not text or low in ("breeze", BREEZE_LIBRARY):
        return BREEZE_LIBRARY, "Breeze"
    if low in ("plastik", PLASTIK_THEME):
        return PLASTIK_LIBRARY, PLASTIK_THEME
    if text.startswith(AURORAE_THEME_PREFIX):
        return AURORAE_LIBRARY, text
    if low.startswith("qml:"):
        return PLASTIK_LIBRARY, text[4:]
    for choice in discover_decorations():
        if low in (
            choice.id.lower(), choice.label.lower(), choice.theme.lower()
        ):
            return choice.library, choice.theme
    return BREEZE_LIBRARY, "Breeze"
