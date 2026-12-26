"""Main application window."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gdk, GLib, Gtk

from ..model import color as c
from ..build.pipeline import build_theme
from ..build.previews import build_css, preview_cache_dir, render_preview_assets
from ..imaging.ffmpeg import ImageRenderer
from ..imaging.ffmpeg import extract_palette
from ..install.apply import install as install_theme
from ..layout.backup import (
    backup as backup_layout,
    default_layouts_root,
    list_backups,
    restore as restore_layout,
)
from ..library.library import (
    default_library,
    delete_theme,
    list_themes,
    source_image,
)
from ..model.options import (
    ThemeOptions,
    apply_updates,
    option_specs,
    parse_resolution_text,
)
from ..model.palette import PALETTE_FIELDS, PALETTE_LABELS, Palette
from .pages import OptionControl, build_option_groups
from .preview_view import DEFAULT_PALETTE_HEX, PreviewView
from .workers import run_in_thread


def _rgba(value: str) -> Gdk.RGBA:
    rgba = Gdk.RGBA()
    rgba.parse(value)
    return rgba


def _hex_of(rgba: Gdk.RGBA) -> str:
    return c.to_hex((
        round(rgba.red * 255),
        round(rgba.green * 255),
        round(rgba.blue * 255),
    ))


class ThemeGenWindow(Adw.ApplicationWindow):
    def __init__(self, application: Adw.Application) -> None:
        super().__init__(application=application, title="KDE ThemeGen")
        self.set_default_size(1240, 860)

        self.image_path: Path | None = None
        self.extracted: Palette | None = None
        self.library_root = default_library()
        self.layouts_root = default_layouts_root()
        self.layout_buttons: list[Gtk.Button] = []
        self.last_theme: Path | None = None
        self.color_buttons: dict[str, Gtk.ColorDialogButton] = {}
        self.option_controls: dict[str, OptionControl] = {}
        self.preview = PreviewView()
        self._loading = False
        self._ready = False
        self._thumb_gen = 0
        self._thumb_timeout = 0

        self.css_provider = Gtk.CssProvider()
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, self.css_provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
            )

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        toolbar.add_top_bar(header)
        self.spinner = Gtk.Spinner()
        header.pack_end(self.spinner)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        paned.set_position(560)
        paned.set_resize_start_child(False)
        paned.set_shrink_start_child(False)
        controls_scroller = Gtk.ScrolledWindow()
        controls_scroller.set_policy(Gtk.PolicyType.NEVER,
                                     Gtk.PolicyType.AUTOMATIC)
        controls_scroller.set_size_request(480, -1)
        controls_scroller.set_child(self._build_controls())
        paned.set_start_child(controls_scroller)
        paned.set_end_child(self.preview)
        toolbar.set_content(paned)
        self.set_content(toolbar)

        self._ready = True
        self._refresh_css()
        self._refresh_preview_widgets()
        self.refresh_library()
        self.refresh_layouts()

    # -- controls -------------------------------------------------------
    def _build_controls(self) -> Adw.PreferencesPage:
        page = Adw.PreferencesPage()
        page.add(self._source_group())
        page.add(self._palette_group())
        groups, self.option_controls = build_option_groups(
            option_specs(), self._on_option_changed
        )
        for _title, group in groups:
            page.add(group)
        page.add(self._actions_group())
        page.add(self._log_group())
        page.add(self._result_group())
        page.add(self._library_group())
        page.add(self._layout_group())
        return page

    def _source_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Source")
        self.image_row = Adw.ActionRow(title="Image", subtitle="No image selected")
        choose_image = Gtk.Button(label="Choose…")
        choose_image.connect("clicked", self.on_choose_image)
        self.image_row.add_suffix(choose_image)
        group.add(self.image_row)

        self.name_row = Adw.EntryRow(title="Theme name")
        self.name_row.set_text("")
        self.name_row.set_tooltip_text(
            "Filled from the image filename; edit it if you want another name"
        )
        self.name_row.connect("notify::text", self._on_option_changed)
        group.add(self.name_row)

        self.out_row = Adw.ActionRow(
            title="Library folder", subtitle=str(self.library_root)
        )
        choose_out = Gtk.Button(label="Choose…")
        choose_out.connect("clicked", self.on_choose_output)
        self.out_row.add_suffix(choose_out)
        group.add(self.out_row)

        self.res_row = Adw.EntryRow(title="Resolutions")
        self.res_row.set_text("1920x1080, 2560x1440")
        self.res_row.connect("notify::text", self._on_option_changed)
        group.add(self.res_row)
        return group

    def _palette_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Colour palette")
        header = Adw.ActionRow(
            title="Image palette",
            subtitle="Extracted automatically; click a swatch to override.",
        )
        self.reset_button = Gtk.Button(label="Reset to image")
        self.reset_button.set_sensitive(False)
        self.reset_button.connect("clicked", self.on_reset_palette)
        header.add_suffix(self.reset_button)
        group.add(header)
        for name in PALETTE_FIELDS:
            row = Adw.ActionRow(title=PALETTE_LABELS[name])
            button = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
            button.set_rgba(_rgba(DEFAULT_PALETTE_HEX[name]))
            button.connect("notify::rgba", self._on_color_changed, name)
            row.add_suffix(button)
            self.color_buttons[name] = button
            group.add(row)
        return group

    def _actions_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup()
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.set_halign(Gtk.Align.CENTER)
        self.generate_button = Gtk.Button(label="Generate theme")
        self.generate_button.add_css_class("suggested-action")
        self.generate_button.add_css_class("pill")
        self.generate_button.connect("clicked", self.on_generate)
        row.append(self.generate_button)
        group.add(row)
        return group

    def _log_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Log")
        self.buffer = Gtk.TextBuffer()
        self.log_view = Gtk.TextView(
            buffer=self.buffer, editable=False, monospace=True,
            cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR,
        )
        scroller = Gtk.ScrolledWindow()
        scroller.set_child(self.log_view)
        scroller.set_min_content_height(150)
        scroller.add_css_class("card")
        group.add(scroller)
        return group

    def _result_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Result")
        self.result_row = Adw.ActionRow(title="Not generated yet", subtitle="")
        self.open_button = Gtk.Button(label="Open folder")
        self.open_button.set_sensitive(False)
        self.open_button.connect("clicked", self.on_open_folder)
        self.result_row.add_suffix(self.open_button)
        self.install_button = Gtk.Button(label="Install & apply")
        self.install_button.add_css_class("suggested-action")
        self.install_button.set_sensitive(False)
        self.install_button.connect("clicked", self.on_install)
        self.result_row.add_suffix(self.install_button)
        group.add(self.result_row)
        return group

    def _library_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Library")
        self.library_header = Adw.ActionRow(title="Stored themes")
        refresh = Gtk.Button(label="Refresh")
        refresh.connect("clicked", self.on_refresh_library)
        self.library_header.add_suffix(refresh)
        group.add(self.library_header)
        self.library_list = Gtk.ListBox()
        self.library_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.library_list.add_css_class("boxed-list")
        group.add(self.library_list)
        return group

    def _layout_group(self) -> Adw.PreferencesGroup:
        group = Adw.PreferencesGroup(title="Desktop layout")
        self.layout_header = Adw.ActionRow(title="Layout snapshots")
        self.layout_backup_button = Gtk.Button(label="Back up now")
        self.layout_backup_button.connect("clicked", self.on_layout_backup)
        self.layout_header.add_suffix(self.layout_backup_button)
        group.add(self.layout_header)

        self.layout_label_row = Adw.EntryRow(title="Snapshot label (optional)")
        group.add(self.layout_label_row)

        self.layout_list = Gtk.ListBox()
        self.layout_list.set_selection_mode(Gtk.SelectionMode.NONE)
        self.layout_list.add_css_class("boxed-list")
        group.add(self.layout_list)
        self.layout_buttons = [self.layout_backup_button]
        return group

    # -- helpers --------------------------------------------------------
    def append_log(self, message: str) -> bool:
        self.buffer.insert(self.buffer.get_end_iter(), message.rstrip() + "\n")
        end = self.buffer.get_end_iter()
        self.log_view.scroll_to_iter(end, 0.0, False, 0.0, 0.0)
        return False

    def _log_callback(self, message: str) -> None:
        GLib.idle_add(self.append_log, message)

    def set_busy(self, busy: bool) -> None:
        self.generate_button.set_sensitive(not busy)
        self.install_button.set_sensitive(
            not busy and self.last_theme is not None
        )
        for button in self.layout_buttons:
            button.set_sensitive(not busy)
        if busy:
            self.spinner.start()
        else:
            self.spinner.stop()

    def _current_palette(self) -> Palette:
        values = {
            name: c.parse_hex(_hex_of(self.color_buttons[name].get_rgba()))
            for name in PALETTE_FIELDS
        }
        return Palette(**values)

    def _controls_options(self) -> ThemeOptions:
        updates = {
            path: control.get_value()
            for path, control in self.option_controls.items()
        }
        return apply_updates(ThemeOptions(), updates)

    def _collect_options(self, resolutions: list[tuple[int, int]]) -> ThemeOptions:
        options = self._controls_options()
        data = options.to_dict()
        data["resolutions"] = [list(r) for r in resolutions]
        palette = {
            name: _hex_of(self.color_buttons[name].get_rgba())
            for name in PALETTE_FIELDS
        }
        if self.extracted is not None:
            extracted = self.extracted.as_hex()
            palette = {
                name: value for name, value in palette.items()
                if value != extracted.get(name)
            }
        data["palette"] = palette
        return ThemeOptions.from_dict(data)

    def _refresh_css(self) -> None:
        palette = self._current_palette()
        options = self._controls_options()
        self.css_provider.load_from_string(build_css(
            palette, options.decoration, options.plasma
        ))
        self.preview.update_palette_labels(palette.as_hex())

    def _refresh_preview_widgets(self) -> None:
        options = self._controls_options()
        message = str(self.option_controls["splash.message"].get_value())
        self.preview.update_structure(
            self.name_row.get_text(),
            message,
            options.decoration,
            options.plasma.enabled,
        )

    def _on_color_changed(self, _button, _pspec, _name: str) -> None:
        if self._loading or not self._ready:
            return
        self._refresh_css()
        self._schedule_thumbnails()

    def _on_option_changed(self, *_args) -> None:
        if self._loading or not self._ready:
            return
        self._refresh_css()
        self._refresh_preview_widgets()
        self._schedule_thumbnails()

    def _load_palette(self, palette: Palette) -> None:
        self._loading = True
        hexes = palette.as_hex()
        for name in PALETTE_FIELDS:
            self.color_buttons[name].set_rgba(_rgba(hexes[name]))
        self._loading = False
        self._refresh_css()
        self._schedule_thumbnails()

    # -- preview thumbnails --------------------------------------------
    def _schedule_thumbnails(self) -> None:
        if self.image_path is None:
            return
        if self._thumb_timeout:
            GLib.source_remove(self._thumb_timeout)
        self._thumb_timeout = GLib.timeout_add(250, self._start_thumbnails)

    def _start_thumbnails(self) -> bool:
        self._thumb_timeout = 0
        if self.image_path is None:
            return False
        self._thumb_gen += 1
        generation = self._thumb_gen
        image = self.image_path
        options = self._collect_options([(1920, 1080)])
        cache = preview_cache_dir()

        def work() -> dict[str, Path]:
            renderer = ImageRenderer(cache / "render-cache")
            return render_preview_assets(image, options, renderer, cache)

        run_in_thread(
            work,
            on_done=lambda assets: self._thumbnails_ready(generation, assets),
            on_error=lambda exc: self.append_log(f"! preview failed: {exc}"),
        )
        return False

    def _thumbnails_ready(self, generation: int,
                          assets: dict[str, Path]) -> bool:
        if generation != self._thumb_gen:
            return False
        for kind, path in assets.items():
            self.preview.set_picture(kind, path)
        return False

    # -- file pickers ---------------------------------------------------
    def on_choose_image(self, _button: Gtk.Button) -> None:
        dialog = Gtk.FileDialog(title="Choose an image")
        from gi.repository import Gio

        filters = Gio.ListStore.new(Gtk.FileFilter)
        image_filter = Gtk.FileFilter()
        image_filter.set_name("Images")
        for pattern in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.bmp",
                        "*.gif", "*.ppm"):
            image_filter.add_pattern(pattern)
        filters.append(image_filter)
        dialog.set_filters(filters)
        dialog.open(self, None, self._image_chosen)

    def _image_chosen(self, dialog: Gtk.FileDialog, result) -> None:
        try:
            file = dialog.open_finish(result)
        except GLib.Error:
            return
        path = file.get_path()
        if not path:
            return
        self.image_path = Path(path)
        self.image_row.set_subtitle(str(self.image_path))
        self.name_row.set_text(self.image_path.stem)
        self._refresh_preview_widgets()
        self._schedule_thumbnails()
        run_in_thread(
            lambda: extract_palette(self.image_path),
            on_done=self._palette_ready,
            on_error=lambda exc: self.append_log(
                f"! palette extraction failed: {exc}"
            ),
        )

    def _palette_ready(self, palette: Palette) -> bool:
        self.extracted = palette
        self.reset_button.set_sensitive(True)
        self._load_palette(palette)
        self.append_log(
            f"palette extracted: accent {palette.as_hex()['accent']}"
        )
        return False

    def on_reset_palette(self, _button: Gtk.Button) -> None:
        if self.extracted is not None:
            self._load_palette(self.extracted)

    def on_choose_output(self, _button: Gtk.Button) -> None:
        dialog = Gtk.FileDialog(title="Choose library folder")
        dialog.select_folder(self, None, self._output_chosen)

    def _output_chosen(self, dialog: Gtk.FileDialog, result) -> None:
        try:
            folder = dialog.select_folder_finish(result)
        except GLib.Error:
            return
        path = folder.get_path()
        if path:
            self.library_root = Path(path)
            self.out_row.set_subtitle(str(self.library_root))
            self.refresh_library()

    # -- actions --------------------------------------------------------
    def on_generate(self, _button: Gtk.Button) -> None:
        if self.image_path is None:
            self.append_log("! choose an image first")
            return
        name = self.name_row.get_text().strip()
        if not name:
            self.append_log("! enter a theme name")
            return
        try:
            resolutions = parse_resolution_text(self.res_row.get_text())
            options = self._collect_options(resolutions)
        except ValueError as exc:
            self.append_log(f"! {exc}")
            return
        self.set_busy(True)
        self.append_log(f"generating “{name}” …")
        image = self.image_path
        library_root = self.library_root

        def work() -> Path:
            return build_theme(
                image, name, library_root, options=options,
                log=self._log_callback,
            )

        run_in_thread(
            work,
            on_done=lambda theme: self._generate_done(theme, None),
            on_error=lambda exc: self._generate_done(None, str(exc)),
        )

    def _generate_done(self, theme: Path | None, error: str | None) -> bool:
        self.set_busy(False)
        if error or theme is None:
            self.append_log(f"! generation failed: {error}")
            self.result_row.set_title("Generation failed")
            self.result_row.set_subtitle(error or "")
            return False
        self.last_theme = theme
        self.append_log(f"saved to {theme}")
        self.result_row.set_title("Theme generated")
        self.result_row.set_subtitle(str(theme))
        self.open_button.set_sensitive(True)
        self.install_button.set_sensitive(True)
        self.refresh_library()
        return False

    def on_open_folder(self, _button: Gtk.Button) -> None:
        if self.last_theme:
            subprocess.Popen(["xdg-open", str(self.last_theme)])

    def on_install(self, _button: Gtk.Button) -> None:
        if self.last_theme is None:
            return
        theme = self.last_theme
        login = bool(self.option_controls["login.enabled"].get_value())
        self.set_busy(True)
        self.append_log("installing and applying as a Global Theme …")

        def work():
            return install_theme(
                theme, login=login, apply=True, log=self._log_callback
            )

        run_in_thread(
            work,
            on_done=lambda _outcome: self._install_done(None),
            on_error=lambda exc: self._install_done(str(exc)),
        )

    def _install_done(self, error: str | None) -> bool:
        self.set_busy(False)
        if error:
            self.append_log(f"! install failed: {error}")
            self.result_row.set_title("Install failed")
        else:
            self.result_row.set_title("Installed and applied")
        return False

    # -- library --------------------------------------------------------
    def refresh_library(self) -> None:
        row = self.library_list.get_row_at_index(0)
        while row is not None:
            self.library_list.remove(row)
            row = self.library_list.get_row_at_index(0)
        themes = list_themes(self.library_root)
        self.library_header.set_subtitle(
            f"{len(themes)} theme(s) · {self.library_root}"
        )
        if not themes:
            self.library_list.append(Adw.ActionRow(
                title="No stored themes yet",
                subtitle="Generate a theme to add it here",
            ))
            return
        for theme in themes:
            row = Adw.ActionRow(title=theme.name, subtitle=theme.subtitle())
            apply_button = Gtk.Button(label="Apply")
            apply_button.add_css_class("suggested-action")
            apply_button.connect(
                "clicked", self.on_apply_stored, theme.path, apply_button
            )
            regenerate_button = Gtk.Button(label="Regenerate")
            regenerate_button.set_tooltip_text(
                f"Rebuild {theme.name} from its stored image with current settings"
            )
            regenerate_button.connect(
                "clicked", self.on_regenerate_stored, theme.path, theme.name
            )
            delete_button = Gtk.Button(label="Delete")
            delete_button.add_css_class("destructive-action")
            delete_button.set_tooltip_text(f"Delete {theme.name}")
            delete_button.connect(
                "clicked", self.on_delete_stored, theme.path, theme.name
            )
            row.add_suffix(apply_button)
            row.add_suffix(regenerate_button)
            row.add_suffix(delete_button)
            self.library_list.append(row)

    def on_regenerate_stored(self, _button: Gtk.Button, path: Path,
                             name: str) -> None:
        try:
            image = source_image(path)
            resolutions = parse_resolution_text(self.res_row.get_text())
            options = self._collect_options(resolutions)
        except (OSError, ValueError) as exc:
            self.append_log(f"! regenerate failed: {exc}")
            return
        dialog = Adw.AlertDialog(
            heading=f"Regenerate “{name}”?",
            body=("Rebuilds the theme from its stored source image with the "
                  "current settings and replaces the library copy."),
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("regenerate", "Regenerate")
        dialog.set_response_appearance(
            "regenerate", Adw.ResponseAppearance.SUGGESTED
        )
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._regenerate_response, path, name,
                       image, options)
        dialog.present(self)

    def _regenerate_response(self, _dialog: Adw.AlertDialog, response: str,
                             path: Path, name: str, image: Path,
                             options: ThemeOptions) -> None:
        if response != "regenerate":
            return
        self.set_busy(True)
        self.append_log(f"regenerating “{name}” …")

        def work() -> Path:
            return build_theme(
                image, name, path.parent, options=options,
                log=self._log_callback,
            )

        run_in_thread(
            work,
            on_done=lambda theme: self._generate_done(theme, None),
            on_error=lambda exc: self._generate_done(None, str(exc)),
        )

    def on_delete_stored(self, _button: Gtk.Button, path: Path,
                         name: str) -> None:
        dialog = Adw.AlertDialog(
            heading=f"Delete “{name}”?",
            body="This permanently removes the generated theme from the library.",
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance(
            "delete", Adw.ResponseAppearance.DESTRUCTIVE
        )
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._delete_response, path, name)
        dialog.present(self)

    def _delete_response(self, _dialog: Adw.AlertDialog, response: str,
                         path: Path, name: str) -> None:
        if response != "delete":
            return
        try:
            deleted = delete_theme(path, self.library_root)
        except OSError as exc:
            self.append_log(f"! delete failed: {exc}")
            return
        if not deleted:
            self.append_log(f"! refused to delete {path}")
            return
        self.append_log(f"deleted {name}")
        if self.last_theme is not None:
            try:
                same = self.last_theme.resolve() == path.resolve()
            except OSError:
                same = False
            if same:
                self.last_theme = None
                self.install_button.set_sensitive(False)
                self.result_row.set_title("Theme deleted")
        self.refresh_library()

    def on_refresh_library(self, _button: Gtk.Button) -> None:
        self.refresh_library()
        self.append_log(f"library refreshed: {self.library_root}")

    def on_apply_stored(self, _button: Gtk.Button, path: Path,
                        apply_button: Gtk.Button) -> None:
        self.append_log(f"applying stored theme {path.name} …")
        apply_button.set_sensitive(False)
        self.set_busy(True)

        def work():
            return install_theme(path, login=False, apply=True,
                                 log=self._log_callback)

        def done(_outcome=None) -> bool:
            apply_button.set_sensitive(True)
            self.set_busy(False)
            return False

        def failed(exc: Exception) -> bool:
            self.append_log(f"! apply failed: {exc}")
            apply_button.set_sensitive(True)
            self.set_busy(False)
            return False

        run_in_thread(work, on_done=done, on_error=failed)

    # -- desktop layout snapshots --------------------------------------
    def refresh_layouts(self) -> None:
        row = self.layout_list.get_row_at_index(0)
        while row is not None:
            self.layout_list.remove(row)
            row = self.layout_list.get_row_at_index(0)
        self.layout_buttons = [self.layout_backup_button]
        snapshots = list_backups(self.layouts_root)
        self.layout_header.set_subtitle(
            f"{len(snapshots)} snapshot(s) · {self.layouts_root}"
        )
        if not snapshots:
            self.layout_list.append(Adw.ActionRow(
                title="No layout snapshots yet",
                subtitle="Back up panels, widgets and window rules",
            ))
            return
        for entry in snapshots:
            title = entry.label or "Layout snapshot"
            row = Adw.ActionRow(title=title, subtitle=entry.subtitle())
            restore_button = Gtk.Button(label="Restore")
            restore_button.connect(
                "clicked", self.on_restore_layout, entry.path
            )
            row.add_suffix(restore_button)
            self.layout_buttons.append(restore_button)
            self.layout_list.append(row)

    def on_layout_backup(self, _button: Gtk.Button) -> None:
        label = self.layout_label_row.get_text().strip() or None
        root = self.layouts_root
        self.set_busy(True)
        self.append_log("backing up desktop layout …")
        run_in_thread(
            lambda: backup_layout(label, root=root),
            on_done=self._layout_backup_done,
            on_error=lambda exc: self._layout_backup_done(None, str(exc)),
        )

    def _layout_backup_done(self, path: Path | None,
                            error: str | None = None) -> bool:
        self.set_busy(False)
        if error or path is None:
            self.append_log(f"! layout backup failed: {error}")
            return False
        self.layout_label_row.set_text("")
        self.append_log(f"layout backup saved: {path}")
        self.refresh_layouts()
        return False

    def on_restore_layout(self, _button: Gtk.Button, path: Path) -> None:
        dialog = Adw.AlertDialog(
            heading="Restore layout snapshot?",
            body=(
                "This replaces your Plasma panel, widget and window-rule "
                "settings with the snapshot. A safety snapshot of the current "
                "layout is saved first. Log out and back in afterwards."
            ),
        )
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("restore", "Restore")
        dialog.set_response_appearance(
            "restore", Adw.ResponseAppearance.DESTRUCTIVE
        )
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", self._restore_layout_response, path)
        dialog.present(self)

    def _restore_layout_response(self, _dialog: Adw.AlertDialog,
                                 response: str, path: Path) -> None:
        if response != "restore":
            return
        root = self.layouts_root
        self.set_busy(True)
        self.append_log(f"restoring layout snapshot {path.name} …")
        run_in_thread(
            lambda: restore_layout(path, root=root),
            on_done=self._layout_restore_done,
            on_error=lambda exc: self._layout_restore_done(None, str(exc)),
        )

    def _layout_restore_done(self, result, error: str | None = None) -> bool:
        self.set_busy(False)
        if error or result is None:
            self.append_log(f"! layout restore failed: {error}")
        else:
            self.append_log(
                f"layout restored from {result.source.name} "
                f"({len(result.restored)} item(s))"
            )
            if result.safety_backup is not None:
                self.append_log(
                    f"safety snapshot saved: {result.safety_backup}"
                )
            self.append_log("log out and back in to apply the restored layout")
        self.refresh_layouts()
        return False
