"""Theme package manifest helpers (schema version 2)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 2


class ManifestError(ValueError):
    pass


def sanitize(name: str) -> str:
    cleaned = re.sub(r"[^0-9A-Za-z_-]+", "", name)
    return cleaned or "Theme"


def look_and_feel_id(theme_id: str) -> str:
    return f"com.kdethemegen.{theme_id.lower()}"


def write_manifest(theme_dir: Path, manifest: dict[str, Any]) -> Path:
    path = Path(theme_dir) / "manifest.json"
    path.write_text(json.dumps(manifest, indent=4) + "\n")
    return path


def read_manifest(theme_dir: Path | str) -> dict[str, Any]:
    theme_dir = Path(theme_dir)
    path = theme_dir / "manifest.json"
    try:
        manifest = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"not a theme directory: {theme_dir}") from exc
    version = manifest.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ManifestError(
            f"unsupported theme manifest version {version!r} "
            f"(expected {SCHEMA_VERSION})"
        )
    return manifest
