"""Locations of bundled templates and system Breeze/Plasma assets."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def migrate_legacy_paths() -> list[tuple[Path, Path]]:
    """Move data/cache/state from the old ``kdathemegen`` name once."""
    home = Path.home()
    bases = (
        os.environ.get("XDG_DATA_HOME") or str(home / ".local" / "share"),
        os.environ.get("XDG_CACHE_HOME") or str(home / ".cache"),
        os.environ.get("XDG_STATE_HOME") or str(home / ".local" / "state"),
    )
    moved: list[tuple[Path, Path]] = []
    for raw in bases:
        base = Path(raw)
        legacy = base / "kdathemegen"
        current = base / "kdethemegen"
        if not legacy.exists() or current.exists():
            continue
        try:
            legacy.rename(current)
        except OSError:
            continue
        moved.append((legacy, current))
    return moved


@dataclass(frozen=True)
class SystemPaths:
    templates: Path
    plasma_base: Path = Path("/usr/share/plasma/desktoptheme/default")

    @classmethod
    def detect(cls) -> "SystemPaths":
        package = Path(__file__).resolve().parent
        templates = Path(os.environ.get(
            "KDETHEMEGEN_TEMPLATES", package / "templates"
        ))
        return cls(
            templates=templates,
            plasma_base=Path(os.environ.get(
                "KDETHEMEGEN_PLASMA_BASE",
                "/usr/share/plasma/desktoptheme/default",
            )),
        )
