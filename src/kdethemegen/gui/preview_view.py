"""Preview pane showing the palette, desktop, splash, login and samples."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Gdk, Gtk

from ..model.options import DecorationOptions, PlasmaOptions
from ..model.palette import PALETTE_FIELDS, PALETTE_LABELS

DEFAULT_PALETTE_HEX = {
    "background": "#323231",
    "surface": "#232222",
    "surface_alt": "#302f2f",
    "button": "#2b2b2a",
    "header": "#323231",
    "text": "#f6f6f6",
    "text_muted": "#989897",
    "accent": "#be3835",
    "accent_text": "#ffffff",
    "link": "#d68280",
    "visited": "#cf83a4",
    "negative": "#dd515f",
    "neutral": "#e76d00",
    "positive": "#229955",
}


class PreviewView(Gtk.ScrolledWindow):
    def __init__(self) -> None:
        super().__init__()
        self.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.pictures: dict[str, Gtk.Picture] = {}
        self.swatch_labels: dict[str, Gtk.Label] = {}

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        outer.set_margin_top(12)
        outer.set_margin_bottom(12)
        outer.set_margin_start(12)
        outer.set_margin_end(12)
        self.preview_stack = Gtk.Stack()
        self.preview_stack.set_transition_type(
            Gtk.StackTransitionType.CROSSFADE
        )
        self.preview_stack.set_vexpand(True)
        switcher = Gtk.StackSwitcher(stack=self.preview_stack)
        switcher.set_halign(Gtk.Align.CENTER)
        outer.append(switcher)
        outer.append(self.preview_stack)
        self.preview_stack.add_titled(
            self._desktop_preview(), "desktop", "Desktop"
        )
        self.preview_stack.add_titled(
            self._splash_preview(), "splash", "Splash"
        )
        self.preview_stack.add_titled(
            self._login_preview(), "login", "Login"
        )
        self.preview_stack.add_titled(
            self._palette_preview(), "palette", "Palette"
        )
        self.set_child(outer)

    def _picture_entry(self, height: int = -1) -> tuple[Gtk.Picture, Gtk.Box]:
        picture = Gtk.Picture()
        picture.set_content_fit(Gtk.ContentFit.COVER)
        picture.set_can_shrink(True)
        picture.set_hexpand(True)
        picture.set_vexpand(True)
        if height > 0:
            picture.set_size_request(-1, height)
        return picture, Gtk.Box()

    def _wallpaper_box(self, kind: str) -> Gtk.Box:
        wall = Gtk.Box()
        wall.add_css_class("tg-wall")
        wall.set_size_request(-1, 270)
        picture = Gtk.Picture()
        picture.set_content_fit(Gtk.ContentFit.COVER)
        picture.set_can_shrink(True)
        picture.set_hexpand(True)
        picture.set_vexpand(True)
        self.pictures[kind] = picture
        wall.append(picture)
        return wall

    def _desktop_preview(self) -> Gtk.Overlay:
        overlay = Gtk.Overlay()
        overlay.set_child(self._wallpaper_box("wallpaper"))
        mock = self._window_mock()
        mock.set_halign(Gtk.Align.CENTER)
        mock.set_valign(Gtk.Align.CENTER)
        mock.set_margin_top(24)
        mock.set_margin_bottom(56)
        overlay.add_overlay(mock)
        self.preview_panel = self._panel_mock()
        overlay.add_overlay(self.preview_panel)
        return overlay

    def _panel_mock(self) -> Gtk.Widget:
        panel = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        panel.add_css_class("tg-panel")
        panel.set_valign(Gtk.Align.END)
        panel.set_margin_start(12)
        panel.set_margin_end(12)
        panel.set_margin_bottom(10)
        for label in ("Apps", "Files", "Web"):
            item = Gtk.Label(label=label)
            item.add_css_class("tg-panel-item")
            panel.append(item)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        panel.append(spacer)
        clock = Gtk.Label(label="12:34")
        clock.add_css_class("tg-panel-accent")
        panel.append(clock)
        return panel

    def _window_mock(self) -> Gtk.Widget:
        window = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        window.add_css_class("tg-window")
        window.set_size_request(380, 240)

        self.preview_titlebar = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=5
        )
        self.preview_titlebar.add_css_class("tg-titlebar")
        self.preview_left_buttons = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=4
        )
        self.preview_title = Gtk.Label(label="Preview")
        self.preview_title.add_css_class("tg-title")
        self.preview_title.set_hexpand(True)
        self.preview_right_buttons = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=4
        )
        self.preview_titlebar.append(self.preview_left_buttons)
        self.preview_titlebar.append(self.preview_title)
        self.preview_titlebar.append(self.preview_right_buttons)

        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        body.set_vexpand(True)
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        sidebar.add_css_class("tg-sidebar")
        sidebar.set_size_request(104, -1)
        for index, label in enumerate(("Overview", "Colours", "Window", "Splash")):
            item = Gtk.Label(label=label, xalign=0)
            item.add_css_class("tg-row")
            if index == 0:
                item.add_css_class("tg-row-active")
            sidebar.append(item)

        view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        view.add_css_class("tg-view")
        view.set_hexpand(True)
        heading = Gtk.Label(label="Theme preview", xalign=0)
        heading.add_css_class("tg-heading")
        muted = Gtk.Label(label="Image-derived appearance", xalign=0)
        muted.add_css_class("tg-muted")
        entry = Gtk.Label(label="Search", xalign=0)
        entry.add_css_class("tg-entry")
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        accent = Gtk.Label(label="Apply")
        accent.add_css_class("tg-button-accent")
        plain = Gtk.Label(label="Cancel")
        plain.add_css_class("tg-button")
        buttons.append(accent)
        buttons.append(plain)
        badges = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for text, cls in (
            ("Error", "tg-badge-negative"),
            ("Warning", "tg-badge-neutral"),
            ("OK", "tg-badge-positive"),
            ("Link", "tg-link"),
        ):
            label = Gtk.Label(label=text)
            label.add_css_class(cls)
            badges.append(label)
        for widget in (heading, muted, entry, buttons, badges):
            view.append(widget)
        body.append(sidebar)
        body.append(view)
        window.append(self.preview_titlebar)
        window.append(body)
        return window

    def _splash_preview(self) -> Gtk.Overlay:
        overlay = Gtk.Overlay()
        overlay.set_child(self._wallpaper_box("splash"))
        dim = Gtk.Box()
        dim.add_css_class("tg-dim")
        dim.set_can_target(False)
        overlay.add_overlay(dim)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_halign(Gtk.Align.CENTER)
        content.set_valign(Gtk.Align.CENTER)
        content.set_can_target(False)
        ring = Gtk.Box()
        ring.add_css_class("tg-ring")
        ring.set_size_request(48, 48)
        ring.set_halign(Gtk.Align.CENTER)
        self.splash_text = Gtk.Label(label="Starting …")
        self.splash_text.add_css_class("tg-splash-text")
        self.splash_text.set_justify(Gtk.Justification.CENTER)
        self.splash_text.set_wrap(True)
        self.splash_text.set_max_width_chars(30)
        content.append(ring)
        content.append(self.splash_text)
        overlay.add_overlay(content)
        return overlay

    def _login_preview(self) -> Gtk.Overlay:
        overlay = Gtk.Overlay()
        overlay.set_child(self._wallpaper_box("login"))
        dim = Gtk.Box()
        dim.add_css_class("tg-dim")
        dim.set_can_target(False)
        overlay.add_overlay(dim)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        card.add_css_class("tg-login-card")
        card.set_size_request(240, -1)
        card.set_halign(Gtk.Align.CENTER)
        card.set_valign(Gtk.Align.CENTER)
        card.set_can_target(False)
        title = Gtk.Label(label="Welcome", xalign=0)
        title.add_css_class("tg-heading")
        card.append(title)
        for text in ("Username", "••••••••", "Plasma"):
            item = Gtk.Label(label=text, xalign=0)
            item.add_css_class("tg-entry")
            card.append(item)
        login = Gtk.Label(label="Log In")
        login.add_css_class("tg-button-accent")
        card.append(login)
        overlay.add_overlay(card)
        return overlay

    def _palette_preview(self) -> Gtk.Widget:
        flow = Gtk.FlowBox()
        flow.set_selection_mode(Gtk.SelectionMode.NONE)
        flow.set_column_spacing(9)
        flow.set_row_spacing(9)
        flow.set_max_children_per_line(4)
        flow.set_min_children_per_line(2)
        flow.set_halign(Gtk.Align.FILL)
        flow.set_valign(Gtk.Align.START)
        for name in PALETTE_FIELDS:
            item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            item.set_size_request(118, -1)
            chip = Gtk.Box()
            chip.add_css_class("tg-swatch")
            chip.add_css_class(f"tg-swatch-{name}")
            chip.set_size_request(118, 44)
            role = Gtk.Label(label=PALETTE_LABELS[name], xalign=0)
            role.add_css_class("tg-role")
            value = Gtk.Label(label=DEFAULT_PALETTE_HEX[name], xalign=0)
            value.add_css_class("tg-hex")
            self.swatch_labels[name] = value
            item.append(chip)
            item.append(role)
            item.append(value)
            flow.append(item)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.set_margin_top(4)
        box.append(flow)
        return box

    def set_picture(self, kind: str, path: Path | None) -> None:
        picture = self.pictures.get(kind)
        if picture is None or path is None or not Path(path).exists():
            return
        try:
            picture.set_paintable(Gdk.Texture.new_from_filename(str(path)))
        except Exception:  # noqa: BLE001 - invalid or missing preview
            pass

    def update_palette_labels(self, hexes: dict[str, str]) -> None:
        for name, label in self.swatch_labels.items():
            label.set_label(hexes[name])

    def update_structure(self, theme_name: str, message: str,
                         decoration: DecorationOptions,
                         plasma_enabled: bool) -> None:
        if plasma_enabled:
            self.preview_panel.remove_css_class("tg-panel-disabled")
        else:
            self.preview_panel.add_css_class("tg-panel-disabled")
        title = theme_name.strip() or "Preview"
        self.preview_title.set_label(title)
        splash_message = message.strip() or "Starting {name}"
        self.splash_text.set_label(splash_message.replace("{name}", title))

        alignment = {
            "left": Gtk.Align.START,
            "center": Gtk.Align.CENTER,
            "right": Gtk.Align.END,
        }.get(decoration.title_alignment, Gtk.Align.CENTER)
        self.preview_title.set_halign(alignment)
        spacing = decoration.button_spacing
        self.preview_titlebar.set_spacing(spacing)
        self.preview_left_buttons.set_spacing(spacing)
        self.preview_right_buttons.set_spacing(spacing)
        self.preview_title.set_size_request(-1, decoration.title_height)
        self._refresh_window_buttons(decoration.left_buttons,
                                     decoration.right_buttons)

    def _refresh_window_buttons(self, left: str, right: str) -> None:
        for box, chars in (
            (self.preview_left_buttons, left),
            (self.preview_right_buttons, right),
        ):
            child = box.get_first_child()
            while child is not None:
                nxt = child.get_next_sibling()
                box.remove(child)
                child = nxt
            for char in chars.upper():
                label = Gtk.Label(label=char)
                label.add_css_class("tg-winbtn")
                if char == "X":
                    label.add_css_class("tg-close")
                box.append(label)
