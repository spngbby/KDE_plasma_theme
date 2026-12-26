"""ffmpeg image helpers, palette extraction and cached rendering."""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ..model import color as c
from ..model.palette import Palette

RGB = tuple[int, int, int]
FALLBACK_ACCENT = (61, 174, 233)


def require_tool(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise RuntimeError(f"required tool not found: {tool}")
    return path


def read_pixels(image: Path, size: int = 72) -> list[RGB]:
    """Decode any ffmpeg-supported image to a small list of RGB pixels."""

    ffmpeg = require_tool("ffmpeg")
    command = [
        ffmpeg, "-v", "error", "-i", str(image),
        "-vf", f"scale={size}:{size}:flags=area",
        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    result = subprocess.run(command, capture_output=True, check=True)
    raw = result.stdout
    if not raw:
        raise RuntimeError(f"could not decode image: {image}")
    return [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw) - 2, 3)]


def _distance(a: RGB, b: RGB) -> float:
    return sum((a[i] - b[i]) ** 2 for i in range(3)) ** 0.5


def _clusters(pixels: list[RGB], limit: int = 28) -> list[tuple[RGB, int]]:
    buckets: dict[tuple[int, int, int], list[int]] = {}
    for r, g, b in pixels:
        key = (r >> 4, g >> 4, b >> 4)
        bucket = buckets.setdefault(key, [0, 0, 0, 0])
        bucket[0] += r
        bucket[1] += g
        bucket[2] += b
        bucket[3] += 1
    reps: list[tuple[RGB, int]] = []
    for total_r, total_g, total_b, count in buckets.values():
        reps.append(((total_r // count, total_g // count, total_b // count), count))
    reps.sort(key=lambda item: item[1], reverse=True)
    merged: list[list] = []
    for colour, count in reps:
        for entry in merged:
            if _distance(colour, entry[0]) < 42:
                other, other_count = entry
                total = other_count + count
                entry[0] = (
                    (other[0] * other_count + colour[0] * count) // total,
                    (other[1] * other_count + colour[1] * count) // total,
                    (other[2] * other_count + colour[2] * count) // total,
                )
                entry[1] = total
                break
        else:
            merged.append([colour, count])
        if len(merged) >= limit:
            break
    merged.sort(key=lambda item: item[1], reverse=True)
    return [(entry[0], entry[1]) for entry in merged]


def _weighted_neutral(clusters: list[tuple[RGB, int]]) -> RGB:
    neutrals = [(col, count) for col, count in clusters
                if c.saturation(col) < 0.18]
    if not neutrals:
        return (128, 128, 128)
    usable = [(col, count) for col, count in neutrals
              if c.luminance(col) < 0.82]
    pool = usable or neutrals
    total = sum(count for _, count in pool)
    return (
        sum(col[0] * count for col, count in pool) // total,
        sum(col[1] * count for col, count in pool) // total,
        sum(col[2] * count for col, count in pool) // total,
    )


def _pick_accent(clusters: list[tuple[RGB, int]]) -> RGB:
    best: tuple[float, RGB] | None = None
    for colour, count in clusters:
        sat = c.saturation(colour)
        lum = c.luminance(colour)
        if sat < 0.22 or lum < 0.03 or lum > 0.93:
            continue
        score = sat * (count ** 0.35)
        if best is None or score > best[0]:
            best = (score, colour)
    if best is None:
        return FALLBACK_ACCENT
    return c.vivid(best[1], min_sat=0.72, target_lum=0.14)


def _semantic(base: RGB, background: RGB, target_lum: float) -> RGB:
    tuned = c.set_luminance(base, target_lum)
    return c.ensure_contrast(tuned, background, 3.0)


def extract_palette(image: Path | str) -> Palette:
    image = Path(image)
    if not image.exists():
        raise FileNotFoundError(image)
    pixels = read_pixels(image)
    clusters = _clusters(pixels)
    neutral = _weighted_neutral(clusters)
    accent = _pick_accent(clusters)

    background = c.set_luminance(neutral, 0.032)
    surface = c.set_luminance(neutral, 0.016)
    surface_alt = c.mix(surface, (255, 255, 255), 0.06)
    button = c.mix(background, surface, 0.45)
    header = background

    text = c.set_luminance(c.mix((255, 255, 255), neutral, 0.04), 0.92)
    text = c.ensure_contrast(text, background, 9.0)
    text_muted = c.ensure_contrast(c.mix(text, background, 0.48), background, 3.2)

    accent_text = (255, 255, 255)
    if c.contrast(accent_text, accent) < 4.5:
        accent_text = (16, 16, 16)
    accent_text = c.ensure_contrast(accent_text, accent, 4.5)

    link = c.ensure_contrast(accent, background, 4.5)
    visited = c.ensure_contrast(
        c.mix(accent, (190, 120, 210), 0.5), background, 4.5
    )
    return Palette(
        background=background,
        surface=surface,
        surface_alt=surface_alt,
        button=button,
        header=header,
        text=text,
        text_muted=text_muted,
        accent=accent,
        accent_text=accent_text,
        link=link,
        visited=visited,
        negative=_semantic((218, 68, 83), background, 0.22),
        neutral=_semantic((246, 116, 0), background, 0.28),
        positive=_semantic((39, 174, 96), background, 0.24),
    )


def _render_command(source: Path, target: Path, width: int, height: int,
                    blur: int = 0, darken: float = 0.0) -> list[str]:
    filters = [
        f"scale={width}:{height}:force_original_aspect_ratio=increase",
        f"crop={width}:{height}",
    ]
    if blur:
        filters.append(f"boxblur={blur}:2")
    if darken:
        filters.append(f"eq=brightness=-{darken}")
    return [
        require_tool("ffmpeg"), "-y", "-v", "error", "-i", str(source),
        "-vf", ",".join(filters), "-frames:v", "1", str(target),
    ]


def render_image(source: Path, target: Path, width: int, height: int,
                 *, blur: int = 0, darken: float = 0.0) -> Path:
    """Scale/crop ``source`` to exactly ``width``x``height`` using ffmpeg."""

    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    command = _render_command(Path(source), target, width, height, blur, darken)
    subprocess.run(command, capture_output=True, check=True)
    return target


@dataclass
class ImageRenderer:
    """Caches rendered image variants so each variant is produced once."""

    cache_dir: Path

    def __post_init__(self) -> None:
        self.cache_dir = Path(self.cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._rendered: dict[tuple, Path] = {}

    def render(self, source: Path, width: int, height: int, *,
               blur: int = 0, darken: float = 0.0,
               suffix: str = ".png") -> Path:
        source = Path(source).resolve()
        stat = source.stat()
        key = (
            str(source), stat.st_mtime_ns, stat.st_size, width, height,
            int(blur), round(float(darken), 4), suffix,
        )
        cached = self._rendered.get(key)
        if cached and cached.exists():
            return cached
        digest = hashlib.sha1(repr(key).encode()).hexdigest()[:16]
        target = self.cache_dir / f"{digest}{suffix}"
        if not target.exists():
            render_image(source, target, width, height, blur=blur,
                         darken=darken)
        self._rendered[key] = target
        return target

    def render_palette(self, source: Path) -> Palette:
        return extract_palette(source)


def temporary_cache() -> tuple[ImageRenderer, tempfile.TemporaryDirectory]:
    temp = tempfile.TemporaryDirectory(prefix="kdethemegen-")
    return ImageRenderer(Path(temp.name) / "images"), temp
