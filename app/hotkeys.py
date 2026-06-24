import ctypes
import threading
from ctypes import wintypes

user32 = ctypes.windll.user32
WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

VK_MAP = {
    **{chr(code).lower(): code for code in range(ord("A"), ord("Z") + 1)},
    **{str(digit): ord(str(digit)) for digit in range(0, 10)},
    "space": 0x20,
    "o": ord("O"),
    "h": ord("H"),
}


def parse_hotkey(text: str) -> tuple[int, int]:
    parts = [part.strip().lower() for part in text.split("+") if part.strip()]
    modifiers = 0
    key = "h"
    for part in parts:
        if part in {"ctrl", "control"}:
            modifiers |= MOD_CONTROL
        elif part == "alt":
            modifiers |= MOD_ALT
        elif part == "shift":
            modifiers |= MOD_SHIFT
        elif part in {"win", "windows"}:
            modifiers |= MOD_WIN
        else:
            key = part
    vk = VK_MAP.get(key, ord(key.upper()) if len(key) == 1 else 0x48)
    return modifiers, vk


class HotkeyService:
    def __init__(self):
        self._handlers: dict[int, callable] = {}
        self._running = False
        self._thread: threading.Thread | None = None
        self._next_id = 1

    def register(self, combo: str, callback) -> int:
        hotkey_id = self._next_id
        self._next_id += 1
        modifiers, vk = parse_hotkey(combo)
        self._handlers[hotkey_id] = callback
        user32.RegisterHotKey(None, hotkey_id, modifiers, vk)
        if not self._running:
            self.start()
        return hotkey_id

    def unregister_all(self) -> None:
        for hotkey_id in list(self._handlers):
            user32.UnregisterHotKey(None, hotkey_id)
        self._handlers.clear()
        self._running = False

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        msg = wintypes.MSG()
        while self._running and user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == WM_HOTKEY:
                handler = self._handlers.get(msg.wParam)
                if handler:
                    handler()
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
