"""Uniform contract implemented by every theme component."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..build.context import BuildContext

# Section name -> key/value pairs written into the Global Theme's `defaults`.
DefaultsEntry = tuple[str, dict[str, str]]


@dataclass
class ComponentResult:
    id: str
    kind: str
    name: str
    path: str
    defaults: list[DefaultsEntry] = field(default_factory=list)

    def manifest_entry(self) -> dict[str, str]:
        return {"kind": self.kind, "name": self.name, "path": self.path}


class ThemeComponent:
    id: str = ""
    kind: str = ""

    def build(self, ctx: "BuildContext") -> ComponentResult | None:
        raise NotImplementedError
