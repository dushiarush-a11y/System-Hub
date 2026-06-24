import tkinter as tk


class ClipboardHistory:
    def __init__(self, max_items: int = 25):
        self.max_items = max_items
        self._history: list[str] = []
        self._last_seen = ""
        self._root = tk.Tk()
        self._root.withdraw()

    def poll(self) -> list[str]:
        try:
            text = self._root.clipboard_get()
            if text and text != self._last_seen:
                self._last_seen = text
                if not self._history or self._history[0] != text:
                    self._history.insert(0, text)
                    self._history = self._history[: self.max_items]
        except tk.TclError:
            pass
        return list(self._history)

    def copy_to_clipboard(self, text: str) -> None:
        self._root.clipboard_clear()
        self._root.clipboard_append(text)
        self._last_seen = text

    def set_max_items(self, max_items: int) -> None:
        self.max_items = max_items
        self._history = self._history[:max_items]

    def destroy(self) -> None:
        self._root.destroy()
