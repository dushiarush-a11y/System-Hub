"""System tray integration for System Hub."""

import threading
from typing import Callable

from PIL import Image, ImageDraw
import pystray


def _create_icon_image() -> Image.Image:
    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, 60, 60), radius=12, fill="#3B82F6")
    draw.rounded_rectangle((18, 18, 46, 28), radius=4, fill="#FFFFFF")
    draw.rounded_rectangle((18, 34, 46, 44), radius=4, fill="#93C5FD")
    return image


class TrayManager:
    def __init__(
        self,
        on_show: Callable[[], None],
        on_quit: Callable[[], None],
        tooltip: str = "System Hub",
    ):
        self._on_show = on_show
        self._on_quit = on_quit
        self._icon: pystray.Icon | None = None
        self._thread: threading.Thread | None = None
        self._tooltip = tooltip

    def start(self) -> None:
        if self._icon is not None:
            return

        menu = pystray.Menu(
            pystray.MenuItem("Show System Hub", self._handle_show, default=True),
            pystray.MenuItem("Quit", self._handle_quit),
        )
        self._icon = pystray.Icon(
            "system_hub",
            _create_icon_image(),
            self._tooltip,
            menu,
        )
        self._thread = threading.Thread(target=self._icon.run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._icon is None:
            return
        self._icon.stop()
        self._icon = None
        self._thread = None

    def notify(self, title: str, message: str) -> None:
        if self._icon is not None:
            self._icon.notify(message, title)

    def _handle_show(self, _icon, _item) -> None:
        self._on_show()

    def _handle_quit(self, _icon, _item) -> None:
        self._on_quit()
