"""Persistent library of generated themes."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ..model.manifest import ManifestError, read_manifest


def default_library() -> Path:
    override = os.environ.get("KDETHEMEGEN_LIBRARY")
    if override:
        return Path(override).expanduser()
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").is_file():
            return parent / "dist"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "kdethemegen" / "library"


@dataclass(frozen=True)
class StoredTheme:
    name: str
    path: Path
    created: str
    accent: str | None = None
    source_image: str | None = None
    widget_style: str | None = None
    look_and_feel_id: str | None = None

    def subtitle(self) -> str:
        parts = []
        if self.accent:
            parts.append(self.accent)
        if self.widget_style:
            parts.append(self.widget_style)
        if self.created:
            parts.append(self.created[:19].replace("T", " "))
        return "  ·  ".join(parts)


def _read_theme(path: Path) -> StoredTheme | None:
    if not path.is_dir():
        return None
    try:
        manifest = read_manifest(path)
    except ManifestError:
        return None
    created = manifest.get("created")
    if not created:
        created = datetime.fromtimestamp(path.stat().st_mtime).isoformat()
    palette = manifest.get("palette") or {}
    options = manifest.get("options") or {}
    appstyle = options.get("appstyle") or {}
    return StoredTheme(
        name=manifest.get("name") or path.name,
        path=path,
        created=str(created),
        accent=palette.get("accent"),
        source_image=manifest.get("source_image"),
        widget_style=appstyle.get("widget_style"),
        look_and_feel_id=manifest.get("look_and_feel_id"),
    )


def list_themes(root: Path | None = None) -> list[StoredTheme]:
    root = Path(root) if root is not None else default_library()
    if not root.is_dir():
        return []
    themes = [theme for child in root.iterdir() if (theme := _read_theme(child))]
    themes.sort(key=lambda theme: (theme.created, theme.name), reverse=True)
    return themes


def find_theme(root: Path | str | None, name: str) -> Path | None:
    root = Path(root) if root is not None else default_library()
    wanted = name.strip().lower()
    for theme in list_themes(root):
        if theme.name.lower() == wanted:
            return theme.path
    return None


def source_image(theme_dir: Path | str) -> Path:
    """Return the theme's stored copy of its source image."""

    theme_dir = Path(theme_dir)
    manifest = read_manifest(theme_dir)
    asset = manifest.get("source_asset")
    candidates = []
    if asset:
        candidates.append(theme_dir / asset)
    stored = manifest.get("source_image")
    if stored:
        candidates.append(Path(stored))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"source image not found for theme {theme_dir}")


def delete_theme(path: Path | str, root: Path | str | None = None) -> bool:
    root_path = Path(root) if root is not None else default_library()
    theme_path = Path(path)
    try:
        root_resolved = root_path.resolve()
        theme_resolved = theme_path.resolve()
    except OSError:
        return False
    if theme_resolved == root_resolved:
        return False
    if not theme_resolved.is_relative_to(root_resolved):
        return False
    if not (theme_resolved / "manifest.json").is_file():
        return False
    shutil.rmtree(theme_resolved)
    return True
