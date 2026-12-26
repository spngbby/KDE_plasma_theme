"""Preview pane showing the palette, desktop, splash, login and samples."""

from __future__ import annotations

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Gdk, Gtk

from ..build.previews import (
    appstyle_class,
    appstyle_label,
    aurorae_preview_css,
    decoration_class,
    decoration_display_name,
    toolbar_layout,
)
from ..model.decorations import aurorae_preview_spec
from ..model.options import ThemeOptions
from ..model.palette import PALETTE_FIELDS, PALETTE_LABELS, Palette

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
        self.deco_css_provider = Gtk.CssProvider()
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, self.deco_css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
            )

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

    def _wallpaper_box(self, kind: str, height: int = 270) -> Gtk.Box:
        wall = Gtk.Box()
        wall.add_css_class("tg-wall")
        wall.set_size_request(-1, height)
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
        overlay.set_child(self._wallpaper_box("wallpaper", 350))
        mock = self._window_mock()
        mock.set_halign(Gtk.Align.CENTER)
        mock.set_valign(Gtk.Align.CENTER)
        mock.set_margin_top(44)
        mock.set_margin_bottom(56)
        overlay.add_overlay(mock)
        self.preview_panel = self._panel_mock()
        overlay.add_overlay(self.preview_panel)
        self.preview_caption = Gtk.Label()
        self.preview_caption.add_css_class("tg-caption")
        self.preview_caption.set_halign(Gtk.Align.CENTER)
        self.preview_caption.set_valign(Gtk.Align.START)
        self.preview_caption.set_margin_top(8)
        overlay.add_overlay(self.preview_caption)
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

    def _menu_row(self) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row.add_css_class("tg-menu-row")
        self.preview_menu_icons: list[Gtk.Image] = []
        for icon_name, text in (
            ("document-new-symbolic", "New"),
            ("document-open-symbolic", "Open"),
            ("document-save-symbolic", "Save"),
        ):
            item = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            item.add_css_class("tg-menu-item")
            icon = Gtk.Image.new_from_icon_name(icon_name)
            icon.set_pixel_size(11)
            label = Gtk.Label(label=text)
            item.append(icon)
            item.append(label)
            row.append(item)
            self.preview_menu_icons.append(icon)
        return row

    def _toolbar_row(self, items: tuple[tuple[str, str], ...]):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row.add_css_class("tg-toolbar-row")
        widgets: list[tuple[Gtk.Box, Gtk.Image, Gtk.Label]] = []
        for icon_name, text in items:
            item = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            item.add_css_class("tg-toolbar-item")
            icon = Gtk.Image.new_from_icon_name(icon_name)
            icon.set_pixel_size(12)
            label = Gtk.Label(label=text)
            item.append(icon)
            item.append(label)
            row.append(item)
            widgets.append((item, icon, label))
        return row, widgets

    def _window_mock(self) -> Gtk.Widget:
        window = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        window.add_css_class("tg-window")
        window.set_size_request(410, 300)
        self.preview_window = window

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

        view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        view.add_css_class("tg-view")
        view.set_hexpand(True)
        menu_row = self._menu_row()
        self.preview_main_toolbar, self.preview_main_toolbar_items = (
            self._toolbar_row((
                ("document-open-symbolic", "Open"),
                ("document-save-symbolic", "Save"),
            ))
        )
        self.preview_secondary_toolbar, self.preview_secondary_toolbar_items = (
            self._toolbar_row((
                ("go-previous-symbolic", "Back"),
                ("go-next-symbolic", "Forward"),
            ))
        )
        heading = Gtk.Label(label="Theme preview", xalign=0)
        heading.add_css_class("tg-heading")
        muted = Gtk.Label(label="Image-derived appearance", xalign=0)
        muted.add_css_class("tg-muted")
        entry = Gtk.Label(label="Search", xalign=0)
        entry.add_css_class("tg-entry")
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.preview_apply_button = Gtk.Label(label="Apply")
        self.preview_apply_button.add_css_class("tg-button-accent")
        self.preview_cancel_button = Gtk.Label(label="Cancel")
        self.preview_cancel_button.add_css_class("tg-button")
        buttons.append(self.preview_apply_button)
        buttons.append(self.preview_cancel_button)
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
        for widget in (
            menu_row, self.preview_main_toolbar,
            self.preview_secondary_toolbar,
            heading, muted, entry, buttons, badges,
        ):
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
                         options: ThemeOptions, palette: Palette) -> None:
        if options.plasma.enabled:
            self.preview_panel.remove_css_class("tg-panel-disabled")
        else:
            self.preview_panel.add_css_class("tg-panel-disabled")
        title = theme_name.strip() or "Preview"
        self.preview_title.set_label(title)
        splash_message = message.strip() or "Starting {name}"
        self.splash_text.set_label(splash_message.replace("{name}", title))

        appstyle = options.appstyle.normalized()
        decoration_style = options.decoration.style
        self.preview_caption.set_label(
            f"Application style: {appstyle_label(appstyle.widget_style)}"
            f"  ·  Window decoration: "
            f"{decoration_display_name(decoration_style)}"
        )
        for css_class in (
            "tg-app-fusion", "tg-app-breeze", "tg-app-kvantum",
        ):
            self.preview_window.remove_css_class(css_class)
        self.preview_window.add_css_class(
            appstyle_class(appstyle.widget_style)
        )
        for css_class in (
            "tg-deco-breeze", "tg-deco-plastik", "tg-deco-aurorae",
        ):
            self.preview_window.remove_css_class(css_class)
        self.preview_window.add_css_class(
            decoration_class(decoration_style)
        )
        spec = aurorae_preview_spec(decoration_style)
        if spec is not None:
            self.deco_css_provider.load_from_string(
                aurorae_preview_css(spec, palette)
            )
            left_buttons = spec.left_buttons
            right_buttons = spec.right_buttons
            alignment = {
                "left": Gtk.Align.START,
                "center": Gtk.Align.CENTER,
                "right": Gtk.Align.END,
            }.get(spec.title_alignment, Gtk.Align.CENTER)
            spacing = spec.button_spacing
            title_height = spec.title_height
        else:
            self.deco_css_provider.load_from_string("")
            left_buttons = "MS"
            right_buttons = "HIAX"
            alignment = Gtk.Align.CENTER
            spacing = 2
            title_height = 16
        self.preview_title.set_halign(alignment)
        self.preview_titlebar.set_spacing(spacing)
        self.preview_left_buttons.set_spacing(spacing)
        self.preview_right_buttons.set_spacing(spacing)
        self.preview_title.set_size_request(-1, title_height)
        self._refresh_window_buttons(left_buttons, right_buttons)
        show_button_icons = appstyle.icons_on_buttons == "show"
        self.preview_apply_button.set_label(
            "✓ Apply" if show_button_icons else "Apply"
        )
        self.preview_cancel_button.set_label(
            "✕ Cancel" if show_button_icons else "Cancel"
        )
        show_menu_icons = appstyle.icons_in_menus == "show"
        for icon in self.preview_menu_icons:
            icon.set_visible(show_menu_icons)
        self._apply_toolbar_layout(
            self.preview_main_toolbar_items, appstyle.main_toolbar_label
        )
        self._apply_toolbar_layout(
            self.preview_secondary_toolbar_items,
            appstyle.secondary_toolbar_label,
        )

    def _apply_toolbar_layout(
        self,
        items: list[tuple[Gtk.Box, Gtk.Image, Gtk.Label]],
        choice: str,
    ) -> None:
        show_icon, show_text, vertical = toolbar_layout(choice)
        for item, icon, label in items:
            icon.set_visible(show_icon)
            label.set_visible(show_text)
            item.set_orientation(
                Gtk.Orientation.VERTICAL if vertical
                else Gtk.Orientation.HORIZONTAL
            )
            item.set_spacing(1 if vertical else 4)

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
