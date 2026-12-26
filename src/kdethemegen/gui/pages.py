"""Option controls generated from the shared option registry."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, GLib, Gtk

from ..model.decorations import BREEZE_CHOICE, discover_decorations
from ..model.options import OptionSpec


@dataclass
class OptionControl:
    spec: OptionSpec
    row: Gtk.Widget
    widget: Any
    choices: tuple[str, ...] = ()

    def _values(self) -> tuple[str, ...]:
        return self.choices or self.spec.choices

    def get_value(self) -> Any:
        spec = self.spec
        if spec.kind == "bool":
            return bool(self.widget.get_active())
        if spec.kind == "choice" or self.choices:
            values = self._values()
            if not values:
                return ""
            index = max(0, min(len(values) - 1, self.widget.get_selected()))
            return values[index]
        if spec.kind in ("int", "float"):
            value = self.widget.get_value()
            return int(round(value)) if spec.kind == "int" else float(value)
        return self.widget.get_text()

    def set_value(self, value: Any) -> None:
        spec = self.spec
        if spec.kind == "bool":
            self.widget.set_active(bool(value))
        elif spec.kind == "choice" or self.choices:
            index = _choice_index(self._values(), value)
            if index is not None:
                self.widget.set_selected(index)
        elif spec.kind in ("int", "float"):
            self.widget.set_value(float(value))
        else:
            self.widget.set_text(str(value))


def _choice_index(values: tuple[str, ...], value: Any) -> int | None:
    text = str(value)
    try:
        return values.index(text)
    except ValueError:
        lowered = text.lower()
        for index, candidate in enumerate(values):
            if candidate.lower() == lowered:
                return index
    return None


def _choice_label(choice: str) -> str:
    return choice.replace("-", " ").replace("_", " ").title()


def _open_decoration_settings(refresh: Callable[[], None]) -> None:
    argv: list[str] | None = None
    knsrc = Path("/usr/share/knsrcfiles/aurorae.knsrc")
    kns_dialog = (
        shutil.which("knewstuff-dialog6") or shutil.which("knewstuff-dialog")
    )
    if kns_dialog and knsrc.is_file():
        argv = [kns_dialog, str(knsrc)]
    else:
        systemsettings = (
            shutil.which("systemsettings") or shutil.which("systemsettings6")
        )
        if systemsettings:
            argv = [systemsettings, "kcm_kwindecoration"]
        else:
            kcmshell = shutil.which("kcmshell6")
            if kcmshell:
                argv = [kcmshell, "kcm_kwindecoration"]
    if argv is None:
        return
    try:
        process = subprocess.Popen(argv, start_new_session=True)
    except OSError:
        return
    if process.poll() is not None:
        refresh()
        return

    def poll() -> bool:
        if process.poll() is None:
            return True
        refresh()
        return False

    GLib.timeout_add_seconds(1, poll)


def _build_decoration_control(
    spec: OptionSpec, on_changed: Callable[[], None],
) -> OptionControl:
    row = Adw.ActionRow(title=spec.label)
    choices = discover_decorations() or [BREEZE_CHOICE]
    values = tuple(choice.id for choice in choices)
    widget = Gtk.DropDown.new_from_strings(
        [choice.label for choice in choices]
    )
    default = str(spec.default or "breeze")
    index = _choice_index(values, default)
    widget.set_selected(0 if index is None else index)
    widget.connect("notify::selected", lambda *_args: on_changed())
    row.add_suffix(widget)
    row.set_activatable_widget(widget)
    if spec.help:
        row.set_tooltip_text(spec.help)
    control = OptionControl(spec, row, widget, choices=values)

    def refresh() -> None:
        updated = discover_decorations() or [BREEZE_CHOICE]
        current = control.get_value()
        control.choices = tuple(choice.id for choice in updated)
        widget.set_model(
            Gtk.StringList.new([choice.label for choice in updated])
        )
        selected = _choice_index(control.choices, current)
        widget.set_selected(0 if selected is None else selected)

    more_button = Gtk.Button(label="Get more…")
    more_button.set_tooltip_text(
        "Open KDE's window decoration downloader to install more themes"
    )
    more_button.connect(
        "clicked", lambda *_args: _open_decoration_settings(refresh)
    )
    row.add_suffix(more_button)
    return control


def build_option_control(spec: OptionSpec,
                         on_changed: Callable[[], None]) -> OptionControl:
    if spec.path == "decoration.style":
        return _build_decoration_control(spec, on_changed)

    if spec.kind == "bool":
        row = Adw.SwitchRow(title=spec.label)
        row.set_active(bool(spec.default))
        row.connect("notify::active", lambda *_args: on_changed())
        if spec.help:
            row.set_tooltip_text(spec.help)
        return OptionControl(spec, row, row)

    if spec.kind == "choice":
        row = Adw.ActionRow(title=spec.label)
        widget = Gtk.DropDown.new_from_strings(
            [_choice_label(choice) for choice in spec.choices]
        )
        if spec.default in spec.choices:
            widget.set_selected(spec.choices.index(spec.default))
        widget.connect("notify::selected", lambda *_args: on_changed())
        row.add_suffix(widget)
        row.set_activatable_widget(widget)
        if spec.help:
            row.set_tooltip_text(spec.help)
        return OptionControl(spec, row, widget)

    if spec.kind in ("int", "float"):
        low = 0 if spec.minimum is None else spec.minimum
        high = 100 if spec.maximum is None else spec.maximum
        step = spec.step if spec.step is not None else 1
        widget = Adw.SpinRow.new_with_range(low, high, step)
        widget.set_title(spec.label)
        if spec.kind == "float":
            widget.set_digits(2)
        widget.set_value(float(spec.default))
        widget.connect("notify::value", lambda *_args: on_changed())
        if spec.help:
            widget.set_tooltip_text(spec.help)
        return OptionControl(spec, widget, widget)

    widget = Adw.EntryRow(title=spec.label)
    widget.set_text(str(spec.default))
    widget.connect("notify::text", lambda *_args: on_changed())
    if spec.help:
        widget.set_tooltip_text(spec.help)
    return OptionControl(spec, widget, widget)


def build_option_groups(
    specs: tuple[OptionSpec, ...],
    on_changed: Callable[[], None],
) -> tuple[list[tuple[str, Adw.PreferencesGroup]], dict[str, OptionControl]]:
    order: list[str] = []
    grouped: dict[str, list[OptionSpec]] = {}
    for spec in specs:
        if spec.group not in grouped:
            grouped[spec.group] = []
            order.append(spec.group)
        grouped[spec.group].append(spec)

    groups: list[tuple[str, Adw.PreferencesGroup]] = []
    controls: dict[str, OptionControl] = {}
    for title in order:
        group = Adw.PreferencesGroup(title=title)
        for spec in grouped[title]:
            control = build_option_control(spec, on_changed)
            controls[spec.path] = control
            group.add(control.row)
        groups.append((title, group))
    return groups, controls
