"""Small, dependency-free colour helpers."""

from __future__ import annotations

import re

RGB = tuple[int, int, int]

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _channel(value: float) -> int:
    return max(0, min(255, int(round(value))))


def parse_hex(value: str) -> RGB:
    match = _HEX_RE.match(value.strip())
    if not match:
        raise ValueError(f"not a hex colour: {value!r}")
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16))


def to_hex(rgb: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(_channel(c) for c in rgb))


def to_kde(rgb: RGB) -> str:
    return "{},{},{}".format(*(_channel(c) for c in rgb))


def from_kde(value: str) -> RGB:
    parts = [part.strip() for part in value.split(",")]
    if len(parts) < 3:
        raise ValueError(f"not a KDE colour: {value!r}")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def mix(a: RGB, b: RGB, t: float) -> RGB:
    t = clamp(t)
    return tuple(_channel(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


def _linearize(value: int) -> float:
    channel = value / 255.0
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def luminance(rgb: RGB) -> float:
    r, g, b = (_linearize(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: RGB, b: RGB) -> float:
    la, lb = luminance(a), luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def saturation(rgb: RGB) -> float:
    high, low = max(rgb), min(rgb)
    return 0.0 if high == 0 else (high - low) / high


def set_luminance(rgb: RGB, target: float) -> RGB:
    """Return a version of ``rgb`` with the requested WCAG luminance."""

    target = clamp(target)
    current = luminance(rgb)
    if abs(current - target) < 1e-3:
        return rgb
    anchor: RGB = (0, 0, 0) if current > target else (255, 255, 255)
    increasing = current < target
    low, high = 0.0, 1.0
    for _ in range(30):
        mid = (low + high) / 2.0
        probe = mix(rgb, anchor, mid)
        if (luminance(probe) < target) == increasing:
            low = mid
        else:
            high = mid
    return mix(rgb, anchor, (low + high) / 2.0)


def ensure_contrast(fg: RGB, bg: RGB, target: float) -> RGB:
    """Push ``fg`` towards white/black until it reaches ``target`` contrast."""

    if contrast(fg, bg) >= target:
        return fg
    anchor: RGB = (255, 255, 255) if luminance(bg) < 0.5 else (0, 0, 0)
    best = fg
    for step in range(1, 101):
        candidate = mix(fg, anchor, step / 100.0)
        best = candidate
        if contrast(candidate, bg) >= target:
            return candidate
    return best


def to_hsv(rgb: RGB) -> tuple[float, float, float]:
    r, g, b = (channel / 255.0 for channel in rgb)
    high, low = max(r, g, b), min(r, g, b)
    delta = high - low
    if delta == 0:
        hue = 0.0
    elif high == r:
        hue = (60 * ((g - b) / delta)) % 360
    elif high == g:
        hue = 60 * ((b - r) / delta) + 120
    else:
        hue = 60 * ((r - g) / delta) + 240
    sat = 0.0 if high == 0 else delta / high
    return hue, sat, high


def from_hsv(hue: float, sat: float, value: float) -> RGB:
    hue = hue % 360
    chroma = value * sat
    x = chroma * (1 - abs((hue / 60) % 2 - 1))
    m = value - chroma
    if hue < 60:
        r, g, b = chroma, x, 0.0
    elif hue < 120:
        r, g, b = x, chroma, 0.0
    elif hue < 180:
        r, g, b = 0.0, chroma, x
    elif hue < 240:
        r, g, b = 0.0, x, chroma
    elif hue < 300:
        r, g, b = x, 0.0, chroma
    else:
        r, g, b = chroma, 0.0, x
    return (
        _channel((r + m) * 255),
        _channel((g + m) * 255),
        _channel((b + m) * 255),
    )


def vivid(rgb: RGB, min_sat: float = 0.72, target_lum: float = 0.14) -> RGB:
    hue, sat, _ = to_hsv(rgb)
    sat = max(sat, min_sat)
    low, high = 0.0, 1.0
    for _ in range(26):
        mid = (low + high) / 2.0
        if luminance(from_hsv(hue, sat, mid)) < target_lum:
            low = mid
        else:
            high = mid
    return from_hsv(hue, sat, (low + high) / 2.0)
