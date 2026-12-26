"""Declarative theme options: the single source of truth for CLI, GUI and build."""

from __future__ import annotations

from dataclasses import dataclass, field, fields, replace
from typing import Any

from . import color as c
from .palette import PALETTE_FIELDS


def _infer_kind(default: Any) -> str:
    if isinstance(default, bool):
        return "bool"
    if isinstance(default, int):
        return "int"
    if isinstance(default, float):
        return "float"
    return "text"


def opt(default: Any, *, label: str, kind: str | None = None,
        minimum: float | None = None, maximum: float | None = None,
        step: float | None = None, choices: tuple[str, ...] = (),
        flag: str | None = None, cli: bool = True, help: str = ""):
    """Declare one tunable option together with all of its metadata."""

    return field(
        default=default,
        metadata={
            "label": label,
            "kind": kind or _infer_kind(default),
            "default": default,
            "minimum": minimum,
            "maximum": maximum,
            "step": step,
            "choices": tuple(choices),
            "flag": flag,
            "cli": cli,
            "help": help,
        },
    )


@dataclass(frozen=True)
class Fixed:
    """Assets the generated theme inherits from rather than replaces."""

    plasma_fallback: str = "default"


DEFAULT_FIXED = Fixed()


@dataclass
class WallpaperOptions:
    enabled: bool = opt(True, label="Include wallpaper", flag="--wallpaper",
                        help="generate the wallpaper package and set it")
    blur: int = opt(0, label="Blur", minimum=0, maximum=60, step=1,
                    help="wallpaper blur radius")
    darken: float = opt(0.0, label="Darken", minimum=0.0, maximum=1.0,
                        step=0.05, help="darken the wallpaper (0 = none)")

    def normalized(self) -> "WallpaperOptions":
        return _normalize_dataclass(self)


@dataclass
class SplashOptions:
    enabled: bool = opt(True, label="Include splash screen", flag="--splash")
    blur: int = opt(7, label="Blur", minimum=0, maximum=60, step=1)
    darken: float = opt(0.28, label="Darken", minimum=0.0, maximum=1.0,
                        step=0.05)
    message: str = opt("Starting {name}", label="Message",
                       help="splash text; {name} is replaced by the theme name")

    def normalized(self) -> "SplashOptions":
        settings = _normalize_dataclass(self)
        if not settings.message.strip():
            settings.message = "Starting {name}"
        return settings


@dataclass
class LoginOptions:
    enabled: bool = opt(True, label="Set login screen wallpaper", cli=False,
                        help="install the wallpaper for plasmalogin (pkexec)")

    def normalized(self) -> "LoginOptions":
        return _normalize_dataclass(self)


@dataclass
class PlasmaOptions:
    enabled: bool = opt(True, label="Generate Plasma style",
                        flag="--plasma-style")
    panel_opacity: str = opt(
        "opaque", label="Panel background mode", kind="choice",
        choices=("keep", "adaptive", "opaque", "translucent"),
        help="panel background mode applied to every Plasma panel",
    )
    panel_alpha: int = opt(100, label="Panel background opacity (%)",
                           minimum=0, maximum=100, step=5)
    panel_darken: float = opt(0.5, label="Panel darken", minimum=0.0,
                              maximum=1.0, step=0.05)

    def normalized(self) -> "PlasmaOptions":
        return _normalize_dataclass(self)


ICON_THEMES = ("breeze-dark", "breeze")


def icon_theme_name(name: str) -> str:
    """Map the icon choice to an installed Breeze icon theme."""

    cleaned = str(name or "").strip().lower()
    return cleaned if cleaned in ICON_THEMES else ICON_THEMES[0]


@dataclass
class IconsOptions:
    theme: str = opt(
        "breeze-dark", label="Icon theme", kind="choice",
        choices=ICON_THEMES, flag="--icons-theme",
        help="Breeze Dark (default) or Breeze (light) icon theme",
    )

    def normalized(self) -> "IconsOptions":
        return _normalize_dataclass(self)


CURSOR_THEMES = {
    "white": "Breeze_Light",
    "black": "breeze_cursors",
}


def cursor_theme_name(color: str) -> str:
    """Map the white/black pointer choice to an installed Breeze cursor theme."""

    return CURSOR_THEMES.get(str(color).lower(), CURSOR_THEMES["white"])


@dataclass
class CursorsOptions:
    color: str = opt(
        "white", label="Pointer colour", kind="choice",
        choices=("white", "black"), flag="--cursor-color",
        help="white = Breeze Light cursors, black = Breeze Dark cursors",
    )

    def normalized(self) -> "CursorsOptions":
        return _normalize_dataclass(self)


@dataclass
class AppStyleOptions:
    widget_style: str = opt(
        "fusion", label="Application style", kind="choice",
        choices=("fusion", "breeze", "kvantum"), flag="--appstyle",
        help="widget style recorded in the Global Theme",
    )

    def normalized(self) -> "AppStyleOptions":
        return _normalize_dataclass(self)


ALIGNMENTS = ("left", "center", "right")
VERTICAL_ALIGNMENTS = ("top", "center", "bottom")
POSITIONS = ("top", "bottom", "left", "right")


@dataclass
class DecorationOptions:
    title_alignment: str = opt(
        "center", label="Title alignment", kind="choice",
        choices=ALIGNMENTS,
    )
    title_vertical_alignment: str = opt(
        "center", label="Title vertical alignment", kind="choice",
        choices=VERTICAL_ALIGNMENTS,
    )
    position: str = opt(
        "top", label="Decoration position", kind="choice", choices=POSITIONS,
    )
    left_buttons: str = opt("MS", label="Left buttons")
    right_buttons: str = opt("HIAX", label="Right buttons")
    button_size: int = opt(22, label="Button size", minimum=4, maximum=64)
    button_spacing: int = opt(2, label="Button spacing", minimum=0, maximum=32)
    button_margin_top: int = opt(0, label="Button margin top", minimum=0,
                                 maximum=64)
    explicit_button_spacer: int = opt(10, label="Explicit button spacer",
                                      minimum=0, maximum=64)
    title_height: int = opt(16, label="Title height", minimum=0, maximum=64)
    border_bottom: int = opt(4, label="Bottom border", minimum=0, maximum=32)
    border_left: int = opt(1, label="Left border", minimum=0, maximum=32)
    border_right: int = opt(1, label="Right border", minimum=0, maximum=32)
    padding_bottom: int = opt(67, label="Padding bottom", minimum=0,
                              maximum=999)
    padding_left: int = opt(54, label="Padding left", minimum=0, maximum=999)
    padding_right: int = opt(54, label="Padding right", minimum=0, maximum=999)
    padding_top: int = opt(44, label="Padding top", minimum=0, maximum=999)
    title_border_left: int = opt(1, label="Title border left", minimum=0,
                                 maximum=64)
    title_border_right: int = opt(1, label="Title border right", minimum=0,
                                  maximum=64)
    title_edge_bottom: int = opt(2, label="Title edge bottom", minimum=0,
                                 maximum=64)
    title_edge_bottom_maximized: int = opt(
        2, label="Title edge bottom (maximized)", minimum=0, maximum=64)
    title_edge_left: int = opt(3, label="Title edge left", minimum=0,
                               maximum=64)
    title_edge_left_maximized: int = opt(
        3, label="Title edge left (maximized)", minimum=0, maximum=64)
    title_edge_right: int = opt(3, label="Title edge right", minimum=0,
                                maximum=64)
    title_edge_right_maximized: int = opt(
        3, label="Title edge right (maximized)", minimum=0, maximum=64)
    title_edge_top: int = opt(3, label="Title edge top", minimum=0,
                              maximum=64)
    title_edge_top_maximized: int = opt(
        3, label="Title edge top (maximized)", minimum=0, maximum=64)
    shadow: bool = opt(True, label="Window shadow")
    animation: bool = opt(False, label="Animate buttons")
    use_text_shadow: bool = opt(False, label="Text shadow")

    def normalized(self) -> "DecorationOptions":
        settings = _normalize_dataclass(self)
        settings.left_buttons = settings.left_buttons.upper()
        settings.right_buttons = settings.right_buttons.upper()
        return settings

    def rc_values(self) -> dict[str, str]:
        d = self.normalized()
        return {
            "TitleAlignment": d.title_alignment.title(),
            "TitleVerticalAlignment": d.title_vertical_alignment.title(),
            "DecorationPosition": str(POSITIONS.index(d.position)),
            "LeftButtons": d.left_buttons,
            "RightButtons": d.right_buttons,
            "ButtonWidth": str(d.button_size),
            "ButtonHeight": str(d.button_size),
            "ButtonSpacing": str(d.button_spacing),
            "ButtonMarginTop": str(d.button_margin_top),
            "ExplicitButtonSpacer": str(d.explicit_button_spacer),
            "TitleHeight": str(d.title_height),
            "BorderBottom": str(d.border_bottom),
            "BorderLeft": str(d.border_left),
            "BorderRight": str(d.border_right),
            "PaddingBottom": str(d.padding_bottom),
            "PaddingLeft": str(d.padding_left),
            "PaddingRight": str(d.padding_right),
            "PaddingTop": str(d.padding_top),
            "TitleBorderLeft": str(d.title_border_left),
            "TitleBorderRight": str(d.title_border_right),
            "TitleEdgeBottom": str(d.title_edge_bottom),
            "TitleEdgeBottomMaximized": str(d.title_edge_bottom_maximized),
            "TitleEdgeLeft": str(d.title_edge_left),
            "TitleEdgeLeftMaximized": str(d.title_edge_left_maximized),
            "TitleEdgeRight": str(d.title_edge_right),
            "TitleEdgeRightMaximized": str(d.title_edge_right_maximized),
            "TitleEdgeTop": str(d.title_edge_top),
            "TitleEdgeTopMaximized": str(d.title_edge_top_maximized),
            "Shadow": "true" if d.shadow else "false",
            "Animation": "1" if d.animation else "0",
            "UseTextShadow": "true" if d.use_text_shadow else "false",
        }


# Nested option groups: path prefix, GUI group title, dataclass.
SECTION_GROUPS = (
    ("appstyle", "Application style", AppStyleOptions),
    ("wallpaper", "Wallpaper", WallpaperOptions),
    ("plasma", "Plasma style", PlasmaOptions),
    ("icons", "Icons", IconsOptions),
    ("cursors", "Cursors", CursorsOptions),
    ("splash", "Splash screen", SplashOptions),
    ("login", "Login screen", LoginOptions),
    ("decoration", "Window decoration", DecorationOptions),
)


@dataclass(frozen=True)
class OptionSpec:
    path: str
    group: str
    label: str
    kind: str
    default: Any
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None
    choices: tuple[str, ...] = ()
    flag: str | None = None
    cli: bool = True
    help: str = ""

    @property
    def dest(self) -> str:
        return self.path.replace(".", "__")


def _make_flag(path: str) -> str:
    return "--" + path.replace(".", "-").replace("_", "-")


def option_specs() -> tuple[OptionSpec, ...]:
    specs: list[OptionSpec] = []
    for prefix, group_title, cls in SECTION_GROUPS:
        for f in fields(cls):
            md = f.metadata
            path = f"{prefix}.{f.name}"
            specs.append(
                OptionSpec(
                    path=path,
                    group=group_title,
                    label=md.get("label", f.name),
                    kind=md.get("kind", _infer_kind(f.default)),
                    default=md.get("default", f.default),
                    minimum=md.get("minimum"),
                    maximum=md.get("maximum"),
                    step=md.get("step"),
                    choices=tuple(md.get("choices", ())),
                    flag=md.get("flag") or _make_flag(path),
                    cli=bool(md.get("cli", True)),
                    help=md.get("help", ""),
                )
            )
    return tuple(specs)


def _to_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() not in ("", "0", "false", "no", "off")
    return bool(value)


def normalize_value(spec: OptionSpec, value: Any) -> Any:
    kind = spec.kind
    try:
        if kind == "bool":
            return _to_bool(value)
        if kind == "int":
            if value is None or value == "":
                number = int(spec.default)
            else:
                number = int(float(value))
            if spec.minimum is not None:
                number = max(int(spec.minimum), number)
            if spec.maximum is not None:
                number = min(int(spec.maximum), number)
            return number
        if kind == "float":
            if value is None or value == "":
                number = float(spec.default)
            else:
                number = float(value)
            if spec.minimum is not None:
                number = max(float(spec.minimum), number)
            if spec.maximum is not None:
                number = min(float(spec.maximum), number)
            return number
        if kind == "choice":
            cleaned = str(value or spec.default).strip().lower()
            return cleaned if cleaned in spec.choices else spec.default
        text = str(spec.default if value is None else value)
        if spec.minimum is not None or spec.maximum is not None:
            # text options without numeric metadata are passed through
            return text
        return text
    except (TypeError, ValueError):
        return spec.default


def _normalize_dataclass(instance):
    updates: dict[str, Any] = {}
    specs = {spec.path: spec for spec in option_specs()}
    # Determine the prefix from the dataclass type.
    prefix = next(
        (p for p, _title, cls in SECTION_GROUPS if isinstance(instance, cls)),
        None,
    )
    for f in fields(instance):
        value = getattr(instance, f.name)
        if prefix is not None and f"{prefix}.{f.name}" in specs:
            updates[f.name] = normalize_value(
                specs[f"{prefix}.{f.name}"], value
            )
        else:
            updates[f.name] = value
    return replace(instance, **updates)


@dataclass
class ThemeOptions:
    resolutions: list[tuple[int, int]] = field(
        default_factory=lambda: [(1920, 1080)]
    )
    palette: dict[str, str] = field(default_factory=dict)
    fixed: Fixed = field(default_factory=lambda: DEFAULT_FIXED)
    wallpaper: WallpaperOptions = field(default_factory=WallpaperOptions)
    splash: SplashOptions = field(default_factory=SplashOptions)
    login: LoginOptions = field(default_factory=LoginOptions)
    plasma: PlasmaOptions = field(default_factory=PlasmaOptions)
    icons: IconsOptions = field(default_factory=IconsOptions)
    cursors: CursorsOptions = field(default_factory=CursorsOptions)
    appstyle: AppStyleOptions = field(default_factory=AppStyleOptions)
    decoration: DecorationOptions = field(default_factory=DecorationOptions)

    def normalized(self) -> "ThemeOptions":
        resolutions: list[tuple[int, int]] = []
        for resolution in self.resolutions or []:
            try:
                width, height = int(resolution[0]), int(resolution[1])
            except (TypeError, ValueError, IndexError):
                continue
            if width > 0 and height > 0:
                resolutions.append((width, height))
        if not resolutions:
            resolutions = [(1920, 1080)]

        palette: dict[str, str] = {}
        for name, value in (self.palette or {}).items():
            if name not in PALETTE_FIELDS:
                raise ValueError(f"unknown palette role: {name!r}")
            palette[name] = c.to_hex(c.parse_hex(str(value)))

        return ThemeOptions(
            resolutions=resolutions,
            palette=palette,
            fixed=self.fixed,
            wallpaper=self.wallpaper.normalized(),
            splash=self.splash.normalized(),
            login=self.login.normalized(),
            plasma=self.plasma.normalized(),
            icons=self.icons.normalized(),
            cursors=self.cursors.normalized(),
            appstyle=self.appstyle.normalized(),
            decoration=self.decoration.normalized(),
        )

    def to_dict(self) -> dict[str, Any]:
        from dataclasses import asdict

        options = self.normalized()
        return {
            "resolutions": [list(r) for r in options.resolutions],
            "palette": dict(options.palette),
            "appstyle": asdict(options.appstyle),
            "wallpaper": asdict(options.wallpaper),
            "plasma": asdict(options.plasma),
            "icons": asdict(options.icons),
            "cursors": asdict(options.cursors),
            "splash": asdict(options.splash),
            "login": asdict(options.login),
            "decoration": asdict(options.decoration),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "ThemeOptions":
        data = data or {}

        def section(key: str, klass):
            raw = data.get(key) or {}
            allowed = {f.name for f in fields(klass)}
            return klass(**{k: v for k, v in raw.items() if k in allowed})

        resolutions = []
        for item in data.get("resolutions") or []:
            try:
                resolutions.append((int(item[0]), int(item[1])))
            except (TypeError, ValueError, IndexError):
                continue
        return cls(
            resolutions=resolutions or [(1920, 1080)],
            palette=dict(data.get("palette") or {}),
            fixed=DEFAULT_FIXED,
            appstyle=section("appstyle", AppStyleOptions),
            wallpaper=section("wallpaper", WallpaperOptions),
            plasma=section("plasma", PlasmaOptions),
            icons=section("icons", IconsOptions),
            cursors=section("cursors", CursorsOptions),
            splash=section("splash", SplashOptions),
            login=section("login", LoginOptions),
            decoration=section("decoration", DecorationOptions),
        ).normalized()


# Compatibility alias while callers migrate to the clearer name.
PanelOptions = PlasmaOptions


def apply_updates(options: ThemeOptions,
                  updates: dict[str, Any]) -> ThemeOptions:
    """Return a copy of ``options`` with dotted-path updates applied."""

    specs = {spec.path: spec for spec in option_specs()}
    current = dict(options.to_dict())
    for path, value in updates.items():
        if path not in specs:
            raise ValueError(f"unknown option: {path}")
        prefix, name = path.split(".", 1)
        current.setdefault(prefix, {})[name] = value
    return ThemeOptions.from_dict(current)


def get_option(options: ThemeOptions, path: str) -> Any:
    prefix, name = path.split(".", 1)
    return getattr(getattr(options, prefix), name)


def parse_resolutions(values: list[str] | None) -> list[tuple[int, int]]:
    if not values:
        return [(1920, 1080)]
    result: list[tuple[int, int]] = []
    for value in values:
        cleaned = value.lower().replace(",", "x")
        try:
            width, height = cleaned.split("x")
            result.append((int(width), int(height)))
        except ValueError as exc:
            raise ValueError(f"invalid resolution {value!r}, expected WxH") from exc
    return result


def parse_resolution_text(text: str) -> list[tuple[int, int]]:
    import re

    parts = [part for part in re.split(r"[,;\s]+", text.strip()) if part]
    return parse_resolutions(parts)
