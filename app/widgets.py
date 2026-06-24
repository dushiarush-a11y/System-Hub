import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from app.config import save_config
from app.launcher import launch
from app.theme import CARD, DANGER, SUCCESS, SURFACE, TEXT_MUTED, WARNING, get_theme

LAUNCH_TYPES = ["app", "url", "folder"]


def usage_color(percent: float, accent: str) -> str:
    if percent >= 85:
        return DANGER
    if percent >= 65:
        return WARNING
    return SUCCESS


class MetricCard(ctk.CTkFrame):
    def __init__(self, master, title: str, accent: str, **kwargs):
        super().__init__(master, fg_color=CARD, corner_radius=12, **kwargs)
        self.accent = accent
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text=title.upper(), font=ctk.CTkFont(size=11, weight="bold"),
            text_color=TEXT_MUTED, anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))

        self.value_label = ctk.CTkLabel(self, text="—", font=ctk.CTkFont(size=28, weight="bold"), anchor="w")
        self.value_label.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 2))

        self.detail_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12), text_color=TEXT_MUTED, anchor="w",
        )
        self.detail_label.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 6))

        self.progress = ctk.CTkProgressBar(self, height=10, corner_radius=6)
        self.progress.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 14))
        self.progress.set(0)

    def update_metric(self, percent: float | None, value_text: str, detail_text: str) -> None:
        self.value_label.configure(text=value_text)
        self.detail_label.configure(text=detail_text)
        if percent is None:
            self.progress.grid_remove()
            return
        self.progress.grid()
        self.progress.set(max(0.0, min(1.0, percent / 100)))
        self.progress.configure(progress_color=usage_color(percent, self.accent))


class ShortcutManagerDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        theme = get_theme(parent.config_data.get("theme", "blue"))
        self.parent = parent
        self.accent = theme["accent"]
        self.accent_hover = theme["accent_hover"]

        super().__init__(parent)
        self.title("Manage Apps & Shortcuts")
        self.geometry("560x580")
        self.minsize(520, 520)
        self.configure(fg_color=SURFACE)
        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self, text="Apps & shortcuts", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=20, pady=(18, 8)
        )

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color=CARD, corner_radius=12)
        self.list_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 12))
        self.list_frame.grid_columnconfigure(0, weight=1)

        add_frame = ctk.CTkFrame(self, fg_color=CARD, corner_radius=12)
        add_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 20))
        add_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(add_frame, text="Add app or shortcut", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(14, 10)
        )

        self.name_entry = ctk.CTkEntry(add_frame, placeholder_text="Display name")
        self.name_entry.grid(row=1, column=0, columnspan=3, sticky="ew", padx=16, pady=4)

        self.target_entry = ctk.CTkEntry(add_frame, placeholder_text="App name, .exe path, folder, or URL")
        self.target_entry.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(16, 8), pady=4)

        ctk.CTkButton(
            add_frame, text="Browse…", width=90, command=self._browse_app,
        ).grid(row=2, column=2, padx=(0, 16), pady=4)

        self.type_menu = ctk.CTkOptionMenu(add_frame, values=LAUNCH_TYPES)
        self.type_menu.set("app")
        self.type_menu.grid(row=3, column=0, sticky="w", padx=16, pady=4)

        ctk.CTkButton(
            add_frame, text="Add shortcut", fg_color=self.accent, hover_color=self.accent_hover,
            command=self._add_shortcut,
        ).grid(row=3, column=2, sticky="e", padx=16, pady=4)

        self._refresh_list()

    def _browse_app(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            title="Select application",
            filetypes=[("Applications", "*.exe"), ("All files", "*.*")],
        )
        if path:
            self.target_entry.delete(0, "end")
            self.target_entry.insert(0, path)
            if not self.name_entry.get().strip():
                self.name_entry.insert(0, path.split("\\")[-1].replace(".exe", ""))

    def _refresh_list(self) -> None:
        for widget in self.list_frame.winfo_children():
            widget.destroy()
        shortcuts = self.parent.config_data.get("shortcuts", [])
        for index, shortcut in enumerate(shortcuts):
            row = ctk.CTkFrame(self.list_frame, fg_color="#2D2D33", corner_radius=8)
            row.grid(row=index, column=0, sticky="ew", padx=8, pady=6)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                row,
                text=f"{shortcut.get('name', 'App')} · {shortcut.get('type', 'app')}",
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="w",
            ).grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 0))
            ctk.CTkLabel(row, text=shortcut.get("target", ""), text_color=TEXT_MUTED, anchor="w").grid(
                row=1, column=0, sticky="ew", padx=12, pady=(0, 10)
            )
            ctk.CTkButton(
                row, text="Remove", width=72, height=28, fg_color="#4B1D1D", hover_color=DANGER,
                command=lambda i=index: self._remove_shortcut(i),
            ).grid(row=0, column=1, rowspan=2, padx=12, pady=8)

    def _add_shortcut(self) -> None:
        name = self.name_entry.get().strip()
        target = self.target_entry.get().strip()
        if not name or not target:
            self.parent.set_status("Enter both a name and target")
            return
        self.parent.config_data.setdefault("shortcuts", []).append(
            {"name": name, "type": self.type_menu.get(), "target": target}
        )
        save_config(self.parent.config_data)
        self.parent.rebuild_shortcuts()
        self.name_entry.delete(0, "end")
        self.target_entry.delete(0, "end")
        self.parent.set_status(f"Added shortcut: {name}")
        self._refresh_list()

    def _remove_shortcut(self, index: int) -> None:
        shortcuts = self.parent.config_data.get("shortcuts", [])
        if 0 <= index < len(shortcuts):
            removed = shortcuts.pop(index)
            save_config(self.parent.config_data)
            self.parent.rebuild_shortcuts()
            self.parent.set_status(f"Removed shortcut: {removed.get('name', 'App')}")
            self._refresh_list()
