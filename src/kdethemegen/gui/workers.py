"""Background worker helper: run blocking work off the GTK main thread."""

from __future__ import annotations

import threading
from typing import Callable

from gi.repository import GLib


def run_in_thread(work: Callable[[], object],
                  on_done: Callable[[object], object] | None = None,
                  on_error: Callable[[Exception], object] | None = None) -> None:
    def runner() -> None:
        try:
            result = work()
        except Exception as exc:  # noqa: BLE001 - forwarded to the UI thread
            if on_error is not None:
                GLib.idle_add(on_error, exc)
            return
        if on_done is not None:
            GLib.idle_add(on_done, result)

    threading.Thread(target=runner, daemon=True).start()
