"""Turn a theme manifest into a dry-runnable install/apply plan."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from ..model.decorations import decoration_config
from ..model.manifest import read_manifest
from ..model.options import (
    appstyle_bool_value,
    appstyle_toolbar_value,
    cursor_theme_name,
    icon_theme_name,
    widget_style_name,
)
from .login import LoginPlan, build_login_plan


def panel_opacity_value(name: str) -> int | None:
    return {
        "adaptive": 0,
        "opaque": 1,
        "translucent": 2,
    }.get(name)


@dataclass(frozen=True)
class InstallCopy:
    component: str
    source: Path
    target: Path
    is_dir: bool


@dataclass(frozen=True)
class ConfigWrite:
    path: Path
    content: str
    description: str


@dataclass(frozen=True)
class PlanCommand:
    argv: tuple[str, ...]
    alternates: tuple[tuple[str, ...], ...] = ()


@dataclass
class InstallPlan:
    theme_dir: Path
    name: str
    look_and_feel_id: str
    copies: list[InstallCopy] = field(default_factory=list)
    config_writes: list[ConfigWrite] = field(default_factory=list)
    commands: list[PlanCommand] = field(default_factory=list)
    panel_config: Path | None = None
    panel_opacity: int | None = None
    config_backups: list[Path] = field(default_factory=list)
    login: LoginPlan | None = None

    def targets(self) -> dict[str, str]:
        return {copy.component: str(copy.target) for copy in self.copies}


def _destination(home: Path, kind: str, name: str) -> Path | None:
    if kind == "colors":
        return home / ".local" / "share" / "color-schemes" / f"{name}.colors"
    if kind == "aurorae":
        return home / ".local" / "share" / "aurorae" / "themes" / name
    if kind == "wallpaper":
        return home / ".local" / "share" / "wallpapers" / name
    if kind == "plasma_style":
        return home / ".local" / "share" / "plasma" / "desktoptheme" / name
    if kind == "lookandfeel":
        return home / ".local" / "share" / "plasma" / "look-and-feel" / name
    if kind == "kvantum":
        return home / ".config" / "Kvantum" / name
    if kind in ("embedded", "decoration"):
        return None
    raise ValueError(f"unknown component kind: {kind}")


def build_plan(theme_dir: Path | str, *, home: Path | str | None = None,
               login: bool = False) -> InstallPlan:
    theme_dir = Path(theme_dir)
    manifest = read_manifest(theme_dir)
    name = manifest["name"]
    lfid = manifest["look_and_feel_id"]
    home = Path(home) if home is not None else Path.home()
    components = manifest.get("components") or {}
    plan = InstallPlan(theme_dir=theme_dir, name=name, look_and_feel_id=lfid)

    targets: dict[str, Path] = {}
    for component_id, entry in components.items():
        kind = entry["kind"]
        component_name = entry["name"]
        target = _destination(home, kind, component_name)
        if target is None:
            continue
        source = theme_dir / entry["path"]
        if not source.exists():
            raise FileNotFoundError(f"component file missing: {source}")
        plan.copies.append(InstallCopy(
            component=component_id,
            source=source,
            target=target,
            is_dir=source.is_dir(),
        ))
        targets[component_id] = target

    options = manifest.get("options") or {}
    appstyle = options.get("appstyle") or {}
    if appstyle.get("widget_style") == "kvantum":
        plan.config_writes.append(ConfigWrite(
            path=home / ".config" / "Kvantum" / "kvantum.kvconfig",
            content=f"[General]\ntheme={name}\n",
            description=f"select Kvantum theme {name}",
        ))

    plasma_options = options.get("plasma") or {}
    opacity = panel_opacity_value(str(plasma_options.get("panel_opacity", "")))
    if opacity is not None and "plasma" in targets:
        plan.panel_config = home / ".config" / "plasmashellrc"
        plan.panel_opacity = opacity

    if login:
        package = theme_dir / components.get("wallpaper", {}).get(
            "path", f"wallpaper/{name}"
        )
        if not package.is_dir():
            raise FileNotFoundError(f"login wallpaper package missing: {package}")
        plan.login = build_login_plan(package, name)

    # Apply order: Global Theme first, then explicit per-component commands so
    # every setting is applied even if lookandfeeltool skips one.
    plan.commands.append(PlanCommand(("lookandfeeltool", "-a", lfid)))
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kdeglobals", "--group", "KDE",
        "--key", "widgetStyle", widget_style_name(appstyle.get("widget_style")),
    )))
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kdeglobals", "--group", "KDE",
        "--key", "ShowIconsOnPushButtons",
        appstyle_bool_value(appstyle.get("icons_on_buttons")),
    )))
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kdeglobals", "--group", "KDE",
        "--key", "ShowIconsInMenuItems",
        appstyle_bool_value(appstyle.get("icons_in_menus")),
    )))
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kdeglobals", "--group", "Toolbar style",
        "--key", "ToolButtonStyle",
        appstyle_toolbar_value(appstyle.get("main_toolbar_label")),
    )))
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kdeglobals", "--group", "Toolbar style",
        "--key", "ToolButtonStyleOtherToolbars",
        appstyle_toolbar_value(appstyle.get("secondary_toolbar_label")),
    )))
    decoration = options.get("decoration") or {}
    decoration_library, decoration_theme = decoration_config(
        decoration.get("style")
    )
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kwinrc",
        "--group", "org.kde.kdecoration2", "--key", "library",
        decoration_library,
    )))
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kwinrc",
        "--group", "org.kde.kdecoration2", "--key", "theme",
        decoration_theme,
    )))
    if "colors" in targets:
        plan.commands.append(PlanCommand((
            "plasma-apply-colorscheme", str(targets["colors"]),
        )))
    if "plasma" in targets:
        plan.commands.append(PlanCommand((
            "plasma-apply-desktoptheme", name,
        )))
    if "wallpaper" in targets:
        resolutions = manifest.get("resolutions") or [[1920, 1080]]
        width, height = resolutions[0][0], resolutions[0][1]
        png = Path(targets["wallpaper"]) / "contents" / "images" / (
            f"{width}x{height}.png"
        )
        plan.commands.append(PlanCommand((
            "plasma-apply-wallpaperimage", str(png),
        )))
        # Plasma's lock screen (kscreenlocker) keeps its wallpaper separately
        # from the desktop wallpaper.
        image_uri = Path(png).absolute().as_uri()
        plan.commands.append(PlanCommand((
            "kwriteconfig6", "--file", "kscreenlockerrc",
            "--group", "Greeter", "--key", "WallpaperPlugin",
            "org.kde.image",
        )))
        lock_group = (
            "--group", "Greeter", "--group", "Wallpaper",
            "--group", "org.kde.image", "--group", "General",
        )
        plan.commands.append(PlanCommand((
            "kwriteconfig6", "--file", "kscreenlockerrc", *lock_group,
            "--key", "Image", image_uri,
        )))
        plan.commands.append(PlanCommand((
            "kwriteconfig6", "--file", "kscreenlockerrc", *lock_group,
            "--key", "PreviewImage", image_uri,
        )))
        plan.config_backups.append(home / ".config" / "kscreenlockerrc")
    if "splash" in components:
        plan.commands.append(PlanCommand((
            "kwriteconfig6", "--file", "ksplashrc", "--group", "KSplash",
            "--key", "Theme", lfid,
        )))
    cursor_color = (options.get("cursors") or {}).get("color", "white")
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kcminputrc", "--group", "Mouse",
        "--key", "cursorTheme", cursor_theme_name(cursor_color),
    )))
    icon_choice = (options.get("icons") or {}).get("theme", "breeze-dark")
    plan.commands.append(PlanCommand((
        "kwriteconfig6", "--file", "kdeglobals", "--group", "Icons",
        "--key", "Theme", icon_theme_name(icon_choice),
    )))
    plan.commands.append(PlanCommand(
        ("qdbus6", "org.kde.KWin", "/KWin", "reconfigure"),
        alternates=(("qdbus", "org.kde.KWin", "/KWin", "reconfigure"),),
    ))
    plan.config_backups.extend([
        home / ".config" / "kdeglobals",
        home / ".config" / "kwinrc",
    ])
    return plan
