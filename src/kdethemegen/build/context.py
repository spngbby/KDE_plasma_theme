"""Shared state passed to every theme component."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from ..imaging.ffmpeg import ImageRenderer
from ..model.options import ThemeOptions
from ..model.palette import Palette
from ..paths import SystemPaths


@dataclass
class BuildContext:
    image: Path
    theme_id: str
    look_and_feel_id: str
    options: ThemeOptions
    palette: Palette
    paths: SystemPaths
    out: Path
    renderer: ImageRenderer
    log: Callable[[str], None] | None = None
    results: list = field(default_factory=list)
    defaults: list[tuple[str, dict[str, str]]] = field(default_factory=list)

    @property
    def lookfeel_dir(self) -> Path:
        return self.out / "look-and-feel" / self.look_and_feel_id

    def note(self, message: str) -> None:
        if self.log:
            self.log(message)
