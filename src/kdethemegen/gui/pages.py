"""Option controls generated from the shared option registry."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gtk

from ..model.options import OptionSpec


@dataclass
class OptionControl:
    spec: OptionSpec
    row: Gtk.Widget
    widget: Any

    def get_value(self) -> Any:
        spec = self.spec
        if spec.kind == "bool":
            return bool(self.widget.get_active())
        if spec.kind == "choice":
            index = max(0, min(len(spec.choices) - 1,
                               self.widget.get_selected()))
            return spec.choices[index]
        if spec.kind in ("int", "float"):
            value = self.widget.get_value()
            return int(round(value)) if spec.kind == "int" else float(value)
        return self.widget.get_text()

    def set_value(self, value: Any) -> None:
        spec = self.spec
        if spec.kind == "bool":
            self.widget.set_active(bool(value))
        elif spec.kind == "choice":
            try:
                self.widget.set_selected(spec.choices.index(str(value).lower()))
            except ValueError:
                pass
        elif spec.kind in ("int", "float"):
            self.widget.set_value(float(value))
        else:
            self.widget.set_text(str(value))


def _choice_label(choice: str) -> str:
    return choice.replace("-", " ").replace("_", " ").title()


def build_option_control(spec: OptionSpec,
                         on_changed: Callable[[], None]) -> OptionControl:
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
        items = grouped[title]
        if title == "Window decoration":
            expander = Adw.ExpanderRow(
                title="Window decoration",
                subtitle="Click to expand titlebar and button settings",
            )
            group.add(expander)
            target = expander
        else:
            target = group
        for spec in items:
            control = build_option_control(spec, on_changed)
            controls[spec.path] = control
            if isinstance(target, Adw.ExpanderRow):
                target.add_row(control.row)
            else:
                target.add(control.row)
        groups.append((title, group))
    return groups, controls
