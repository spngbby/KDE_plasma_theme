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
    icons_on_buttons: str = opt(
        "show", label="Show icons on buttons", kind="choice",
        choices=("show", "hide"),
        flag="--appstyle-icons-on-buttons",
        help="show icons on push buttons",
    )
    icons_in_menus: str = opt(
        "show", label="Show icons in menus", kind="choice",
        choices=("show", "hide"), flag="--appstyle-icons-in-menus",
        help="show icons in menus",
    )
    main_toolbar_label: str = opt(
        "beside-icons", label="Main toolbar label", kind="choice",
        choices=("none", "text-only", "beside-icons", "below-icon"),
        flag="--appstyle-main-toolbar-label",
        help="default label position for main toolbar buttons",
    )
    secondary_toolbar_label: str = opt(
        "beside-icons", label="Secondary toolbar label", kind="choice",
        choices=("none", "text-only", "beside-icons", "below-icon"),
        flag="--appstyle-secondary-toolbar-label",
        help="default label position for secondary toolbar buttons",
    )

    def normalized(self) -> "AppStyleOptions":
        return _normalize_dataclass(self)


WIDGET_STYLES = {
    "fusion": "Fusion",
    "breeze": "Breeze",
    "kvantum": "kvantum",
}

APPSTYLE_ICON_VALUES = {
    "show": "true",
    "hide": "false",
}

APPSTYLE_TOOLBAR_VALUES = {
    "none": "NoText",
    "text-only": "TextOnly",
    "beside-icons": "TextBesideIcon",
    "below-icon": "TextUnderIcon",
}


def widget_style_name(style: str) -> str:
    """Map the widget-style choice to the KDE widgetStyle value."""

    return WIDGET_STYLES.get(str(style or "").strip().lower(),
                             WIDGET_STYLES["fusion"])


def appstyle_bool_value(choice: str) -> str:
    """Map a show/hide dropdown choice to a KDE boolean string."""

    return APPSTYLE_ICON_VALUES.get(str(choice or "").strip().lower(), "true")


def appstyle_toolbar_value(choice: str) -> str:
    """Map a toolbar-label dropdown choice to the KDE ToolButtonStyle key."""

    return APPSTYLE_TOOLBAR_VALUES.get(str(choice or "").strip().lower(),
                                       "TextBesideIcon")


@dataclass
class DecorationOptions:
    style: str = opt(
        "breeze", label="Window decoration", flag="--decoration",
        help="installed KWin decoration: breeze, plastik, or an Aurorae ID",
    )

    def normalized(self) -> "DecorationOptions":
        return _normalize_dataclass(self)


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
