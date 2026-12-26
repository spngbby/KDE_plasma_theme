"""Back up and restore the KDE Plasma desktop and window layout.

A snapshot bundles the Plasma panel/widget layout, KWin rules and behaviour,
global shortcuts, activities and a text dump of the screen arrangement into
a timestamped ``.tar.gz`` archive.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath

SCHEMA_VERSION = 1
MANIFEST_NAME = "manifest.json"
KSCREEN_NAME = "kscreen-layout.txt"
ARCHIVE_PREFIX = "plasma-layout-"

MANAGED_FILES = (
    ".config/plasma-org.kde.plasma.desktop-appletsrc",
    ".config/plasmashellrc",
    ".config/kwinrc",
    ".config/kwinrulesrc",
    ".config/kglobalshortcutsrc",
    ".config/kactivitymanagerdrc",
)
MANAGED_DIRS = (".local/share/kactivitymanagerd",)
_KEEP_MEMBERS = (MANIFEST_NAME, KSCREEN_NAME)


class LayoutError(Exception):
    """A layout snapshot could not be created, read or restored."""


@dataclass(frozen=True)
class LayoutBackup:
    name: str
    path: Path
    created: str
    label: str
    size_bytes: int
    file_count: int

    def subtitle(self) -> str:
        parts = []
        stamp = self.created[:19].replace("T", " ") if self.created else ""
        if stamp:
            parts.append(stamp)
        size = self.size_bytes
        if size >= 1024 * 1024:
            parts.append(f"{size / (1024 * 1024):.1f} MiB")
        else:
            parts.append(f"{max(1, round(size / 1024))} KiB")
        parts.append(f"{self.file_count} item(s)")
        return "  ·  ".join(parts)


@dataclass(frozen=True)
class RestoreResult:
    source: Path
    safety_backup: Path | None
    restored: tuple[str, ...]


def default_layouts_root() -> Path:
    override = os.environ.get("KDETHEMEGEN_LAYOUTS")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_DATA_HOME") or str(
        Path.home() / ".local" / "share"
    )
    return Path(base) / "kdethemegen" / "layouts"


def dump_kscreen_layout() -> str:
    """Return the current monitor arrangement as text, or an empty string."""
    executable = shutil.which("kscreen-doctor")
    if executable is None:
        return ""
    try:
        result = subprocess.run(
            [executable, "-o"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if result.returncode != 0:
        return ""
    return result.stdout


def _managed_relpaths() -> tuple[str, ...]:
    return MANAGED_FILES + MANAGED_DIRS


def _is_allowed_member(name: str) -> bool:
    if name in _KEEP_MEMBERS:
        return True
    return any(
        name == rel or name.startswith(rel + "/")
        for rel in _managed_relpaths()
    )


def _normalize_member(name: str) -> str:
    if not name or name.startswith("/") or "\\" in name:
        raise LayoutError(f"invalid archive member: {name!r}")
    path = PurePosixPath(name)
    if any(part in ("", ".", "..") for part in path.parts):
        raise LayoutError(f"invalid archive member: {name!r}")
    normalized = str(path)
    if not _is_allowed_member(normalized):
        raise LayoutError(f"unexpected archive member: {name!r}")
    return normalized


def _create_backup(
    root: Path,
    home: Path,
    label: str | None,
    kscreen_output: str,
    now: datetime,
) -> Path:
    entries: list[tuple[Path, str]] = []
    for rel in MANAGED_FILES:
        path = home / rel
        if path.exists() or path.is_symlink():
            entries.append((path, rel))
    for rel in MANAGED_DIRS:
        path = home / rel
        if path.is_dir():
            entries.append((path, rel))
    if not entries:
        raise LayoutError(f"no Plasma layout files found under {home}")

    created = now.astimezone().isoformat(timespec="seconds")
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created": created,
        "label": label or "",
        "entries": [rel for _path, rel in entries],
        "kscreen": bool(kscreen_output.strip()),
    }

    root.mkdir(parents=True, exist_ok=True)
    stem = ARCHIVE_PREFIX + now.strftime("%Y%m%d-%H%M%S")
    target = root / f"{stem}.tar.gz"
    counter = 1
    while target.exists():
        target = root / f"{stem}-{counter}.tar.gz"
        counter += 1

    fd, temp_name = tempfile.mkstemp(
        prefix=".layout-", suffix=".tar.gz.tmp", dir=root
    )
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        with tarfile.open(temp_path, "w:gz") as archive:
            for path, rel in entries:
                archive.add(path, arcname=rel, recursive=True)
            if kscreen_output.strip():
                data = kscreen_output.encode("utf-8")
                info = tarfile.TarInfo(KSCREEN_NAME)
                info.size = len(data)
                info.mtime = int(now.timestamp())
                archive.addfile(info, io.BytesIO(data))
            data = json.dumps(manifest, indent=2).encode("utf-8")
            info = tarfile.TarInfo(MANIFEST_NAME)
            info.size = len(data)
            info.mtime = int(now.timestamp())
            archive.addfile(info, io.BytesIO(data))
        os.chmod(temp_path, 0o600)
        os.replace(temp_path, target)
    finally:
        if temp_path.exists():
            temp_path.unlink()
    return target


def backup(
    label: str | None = None,
    *,
    root: Path | None = None,
    home: Path | None = None,
    kscreen_output: str | None = None,
    now: datetime | None = None,
) -> Path:
    """Create a layout snapshot and return its archive path."""
    root = Path(root) if root is not None else default_layouts_root()
    home = Path(home) if home is not None else Path.home()
    output = (
        dump_kscreen_layout() if kscreen_output is None else kscreen_output
    )
    stamp = now.astimezone() if now is not None else datetime.now()
    clean_label = label.strip() if label else None
    return _create_backup(root, home, clean_label or None, output, stamp)


def _read_archive(path: Path) -> tuple[dict, list[tarfile.TarInfo]]:
    try:
        with tarfile.open(path, "r:gz") as archive:
            members = archive.getmembers()
            try:
                manifest_member = archive.getmember(MANIFEST_NAME)
            except KeyError as exc:
                raise LayoutError(
                    f"{path.name}: missing {MANIFEST_NAME}"
                ) from exc
            handle = archive.extractfile(manifest_member)
            if handle is None:
                raise LayoutError(f"{path.name}: missing {MANIFEST_NAME}")
            manifest = json.loads(handle.read().decode("utf-8"))
            if not isinstance(manifest, dict):
                raise LayoutError(f"{path.name}: invalid manifest")
            if manifest.get("schema_version") != SCHEMA_VERSION:
                raise LayoutError(f"{path.name}: unsupported snapshot version")
            for member in members:
                _normalize_member(member.name)
            return manifest, members
    except LayoutError:
        raise
    except (OSError, tarfile.TarError, json.JSONDecodeError,
            UnicodeDecodeError) as exc:
        raise LayoutError(f"{path.name}: unreadable snapshot ({exc})") from exc


def _describe(path: Path, manifest: dict) -> LayoutBackup:
    entries = manifest.get("entries") or []
    if not isinstance(entries, list):
        entries = []
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    return LayoutBackup(
        name=path.name,
        path=path,
        created=str(manifest.get("created") or ""),
        label=str(manifest.get("label") or ""),
        size_bytes=size,
        file_count=len(entries),
    )


def list_backups(root: Path | None = None) -> list[LayoutBackup]:
    """Return valid layout snapshots under *root*, newest first."""
    root = Path(root) if root is not None else default_layouts_root()
    if not root.is_dir():
        return []
    found: list[LayoutBackup] = []
    for child in root.glob("*.tar.gz"):
        if not child.is_file():
            continue
        try:
            manifest, _members = _read_archive(child)
        except LayoutError:
            continue
        found.append(_describe(child, manifest))
    found.sort(key=lambda item: (item.created, item.name), reverse=True)
    return found


def resolve_backup(root: Path | None, spec: str) -> Path:
    """Resolve a path, filename, stem or label to a snapshot archive."""
    root = Path(root) if root is not None else default_layouts_root()
    candidate = Path(spec).expanduser()
    if candidate.is_file():
        return candidate
    for option in (root / spec, root / f"{spec}.tar.gz"):
        if option.is_file():
            return option
    matches = []
    needle = spec.strip().lower()
    for entry in list_backups(root):
        if needle and needle in entry.label.lower():
            matches.append(entry.path)
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise LayoutError(f"snapshot name {spec!r} is ambiguous")
    raise LayoutError(f"layout snapshot not found: {spec}")


def _validate_archive(path: Path) -> list[tarfile.TarInfo]:
    manifest, members = _read_archive(path)
    del manifest
    if not any(member.name == MANIFEST_NAME for member in members):
        raise LayoutError(f"{path.name}: missing {MANIFEST_NAME}")
    return members


def _extract_members(
    path: Path, home: Path, members: list[tarfile.TarInfo]
) -> list[str]:
    restored: list[str] = []
    with tarfile.open(path, "r:gz") as archive:
        for member in members:
            name = _normalize_member(member.name)
            if name in _KEEP_MEMBERS:
                continue
            target = home / name
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if member.issym():
                link = PurePosixPath(member.linkname)
                if link.is_absolute() or ".." in link.parts:
                    raise LayoutError(f"unsafe symlink in snapshot: {name}")
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.is_symlink() or target.exists():
                    target.unlink()
                target.symlink_to(member.linkname)
                if name not in restored:
                    restored.append(name)
                continue
            if not member.isfile():
                continue
            handle = archive.extractfile(member)
            if handle is None:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_name = tempfile.mkstemp(
                prefix=".layout-restore-", dir=target.parent
            )
            try:
                with os.fdopen(fd, "wb") as out:
                    shutil.copyfileobj(handle, out)
                os.replace(temp_name, target)
            finally:
                if os.path.exists(temp_name):
                    os.unlink(temp_name)
            if name not in restored:
                restored.append(name)
    return restored


def restore(
    archive: Path,
    *,
    root: Path | None = None,
    home: Path | None = None,
    kscreen_output: str = "",
) -> RestoreResult:
    """Restore *archive* into *home* after saving a safety snapshot.

    Validates the archive before modifying any file. Returns the restored
    member paths and the safety snapshot path (if anything existed to save).
    """
    archive = Path(archive)
    root = Path(root) if root is not None else default_layouts_root()
    home = Path(home) if home is not None else Path.home()
    if not archive.is_file():
        raise LayoutError(f"layout snapshot not found: {archive}")
    members = _validate_archive(archive)

    has_existing = any(
        (home / rel).exists() or (home / rel).is_symlink()
        for rel in _managed_relpaths()
    )
    safety: Path | None = None
    if has_existing:
        safety = _create_backup(
            root, home, "Before restore", kscreen_output, datetime.now()
        )

    restored = _extract_members(archive, home, members)
    return RestoreResult(
        source=archive,
        safety_backup=safety,
        restored=tuple(restored),
    )
