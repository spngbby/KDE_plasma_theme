"""GTK application entry point."""

from __future__ import annotations

import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, Gtk  # noqa: E402

from ..paths import migrate_legacy_paths  # noqa: E402
from .window import ThemeGenWindow  # noqa: E402


class ThemeGenApplication(Adw.Application):
    def __init__(self) -> None:
        super().__init__(
            application_id="com.kdethemegen.ThemeGen",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )

    def do_activate(self) -> None:  # noqa: N802 - GTK override
        window = self.props.active_window
        if not window:
            window = ThemeGenWindow(self)
        window.present()


def main(argv: list[str] | None = None) -> int:
    migrate_legacy_paths()
    Gtk.Window.set_default_icon_name("com.kdethemegen.ThemeGen")
    app = ThemeGenApplication()
    # Never forward CLI subcommands (such as "app") to GApplication: it would
    # treat them as files to open and abort with "This application can not
    # open files".
    arguments = list(argv) if argv is not None else [sys.argv[0]]
    return app.run(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
