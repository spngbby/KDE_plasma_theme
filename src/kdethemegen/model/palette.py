"""The 14 semantic palette roles shared by every generator."""

from __future__ import annotations

from dataclasses import dataclass, fields

from . import color as c

RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Palette:
    background: RGB
    surface: RGB
    surface_alt: RGB
    button: RGB
    header: RGB
    text: RGB
    text_muted: RGB
    accent: RGB
    accent_text: RGB
    link: RGB
    visited: RGB
    negative: RGB
    neutral: RGB
    positive: RGB

    def as_hex(self) -> dict[str, str]:
        return {f.name: c.to_hex(getattr(self, f.name)) for f in fields(self)}

    def as_kde(self) -> dict[str, str]:
        return {f.name: c.to_kde(getattr(self, f.name)) for f in fields(self)}

    def with_overrides(self, overrides: dict[str, str] | None) -> "Palette":
        if not overrides:
            return self
        data: dict[str, RGB] = {
            f.name: getattr(self, f.name) for f in fields(self)
        }
        for name, value in overrides.items():
            if name not in data:
                raise ValueError(f"unknown palette role: {name!r}")
            data[name] = c.parse_hex(value)
        return Palette(**data)


PALETTE_FIELDS = tuple(f.name for f in fields(Palette))

PALETTE_LABELS = {
    "background": "Background",
    "surface": "Surface",
    "surface_alt": "Alternate surface",
    "button": "Button",
    "header": "Header",
    "text": "Text",
    "text_muted": "Muted text",
    "accent": "Accent",
    "accent_text": "Accent text",
    "link": "Link",
    "visited": "Visited link",
    "negative": "Negative",
    "neutral": "Neutral",
    "positive": "Positive",
}
