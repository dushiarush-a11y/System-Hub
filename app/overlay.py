import customtkinter as ctk

from app.context import AppContext, detect_context
from app.launcher import launch
from app.media import get_now_playing, media_next, media_play_pause, media_previous
from app.monitors import get_system_stats
from app.theme import CARD, DANGER, SUCCESS, TEXT_MUTED, WARNING, get_theme


class ContextOverlay(ctk.CTkToplevel):
    WIDTH = 340

    def __init__(self, master, config: dict, on_close=None):
        theme = get_theme(config.get("theme", "blue"))
        self.accent = theme["accent"]
        self.accent_hover = theme["accent_hover"]
        self.config = config
        self.on_close = on_close
        self._visible = False
        self._drag_x = 0
        self._drag_y = 0
        self._current_kind = ""

        super().__init__(master)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", float(config.get("overlay_opacity", 0.92)))
        self.configure(fg_color="#121216")
        self.geometry(f"{self.WIDTH}x420")

        self.shell = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14)
        self.shell.pack(fill="both", expand=True, padx=6, pady=6)
        self.shell.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(self.shell, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        top.grid_columnconfigure(0, weight=1)

        self.badge = ctk.CTkLabel(
            top,
            text="OVERLAY",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=self.accent,
            anchor="w",
        )
        self.badge.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            top,
            text="×",
            width=28,
            height=28,
            fg_color="#3A3A40",
            hover_color=DANGER,
            command=self.hide,
        ).grid(row=0, column=1, sticky="e")

        self.title_label = ctk.CTkLabel(
            self.shell,
            text="Detecting…",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
            wraplength=self.WIDTH - 40,
        )
        self.title_label.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 2))

        self.subtitle_label = ctk.CTkLabel(
            self.shell,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
            anchor="w",
            wraplength=self.WIDTH - 40,
        )
        self.subtitle_label.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 8))

        self.content = ctk.CTkFrame(self.shell, fg_color="transparent")
        self.content.grid(row=3, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.content.grid_columnconfigure(0, weight=1)
        self.shell.grid_rowconfigure(3, weight=1)

        self.bind("<Button-1>", self._start_drag)
        self.bind("<B1-Motion>", self._on_drag)
        self.shell.bind("<Button-1>", self._start_drag)
        self.shell.bind("<B1-Motion>", self._on_drag)

        self._position_window()
        self.after(800, self.refresh)

    def _position_window(self) -> None:
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        position = self.config.get("overlay_position", "top-right")
        margin = 16
        height = 420
        if position == "top-left":
            x, y = margin, margin
        elif position == "bottom-right":
            x, y = screen_w - self.WIDTH - margin, screen_h - height - margin - 40
        elif position == "bottom-left":
            x, y = margin, screen_h - height - margin - 40
        else:
            x, y = screen_w - self.WIDTH - margin, margin
        self.geometry(f"{self.WIDTH}x{height}+{x}+{y}")

    def _start_drag(self, event) -> None:
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event) -> None:
        x = self.winfo_x() + event.x - self._drag_x
        y = self.winfo_y() + event.y - self._drag_y
        self.geometry(f"+{x}+{y}")

    def show(self) -> None:
        self._position_window()
        self.deiconify()
        self.lift()
        self._visible = True
        self.refresh()

    def hide(self) -> None:
        self.withdraw()
        self._visible = False
        if self.on_close:
            self.on_close()

    def toggle(self) -> None:
        if self._visible:
            self.hide()
        else:
            self.show()

    def is_visible(self) -> bool:
        return self._visible

    def update_config(self, config: dict) -> None:
        self.config = config
        theme = get_theme(config.get("theme", "blue"))
        self.accent = theme["accent"]
        self.accent_hover = theme["accent_hover"]
        self.attributes("-alpha", float(config.get("overlay_opacity", 0.92)))

    def refresh(self) -> None:
        if not self.winfo_exists():
            return

        context = detect_context(self.config.get("known_games", []))
        if self.config.get("overlay_auto_context") and not self._visible:
            if context.kind in {"music", "game"}:
                self.show()

        if self._visible:
            if context.kind != self._current_kind:
                self._render_context(context)
            elif context.kind == "music":
                self._render_context(context)

        self.after(1200, self.refresh)

    def _clear_content(self) -> None:
        for widget in self.content.winfo_children():
            widget.destroy()

    def _render_context(self, context: AppContext) -> None:
        self._current_kind = context.kind
        labels = {
            "music": "♪ MUSIC OVERLAY",
            "game": "🎮 GAME OVERLAY",
            "browser": "🌐 BROWSER OVERLAY",
            "general": "⚡ SYSTEM OVERLAY",
        }
        self.badge.configure(text=labels.get(context.kind, "OVERLAY"))
        self.title_label.configure(text=context.window_title or context.process_name or "Desktop")
        self.subtitle_label.configure(text=context.process_name)
        self._clear_content()

        if context.kind == "music":
            self._render_music(context)
        elif context.kind == "game":
            self._render_game(context)
        elif context.kind == "browser":
            self._render_browser(context)
        else:
            self._render_general(context)

    def _mini_stat(self, row: int, label: str, value: str, percent: float | None = None) -> None:
        frame = ctk.CTkFrame(self.content, fg_color="#2D2D33", corner_radius=8)
        frame.grid(row=row, column=0, sticky="ew", pady=4)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text=label, text_color=TEXT_MUTED, anchor="w").grid(
            row=0, column=0, sticky="w", padx=10, pady=(8, 0)
        )
        ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=16, weight="bold"), anchor="w").grid(
            row=1, column=0, sticky="w", padx=10, pady=(0, 4)
        )
        if percent is not None:
            bar = ctk.CTkProgressBar(frame, height=8)
            bar.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))
            bar.set(max(0.0, min(1.0, percent / 100)))
            color = SUCCESS if percent < 65 else (WARNING if percent < 85 else DANGER)
            bar.configure(progress_color=color)

    def _render_music(self, context: AppContext) -> None:
        media = get_now_playing(context.window_title, context.process_name)
        artist = media.get("artist") or "Unknown artist"
        title = media.get("title") or context.window_title or "Now playing"
        self.title_label.configure(text=title)
        self.subtitle_label.configure(text=artist)

        controls = ctk.CTkFrame(self.content, fg_color="transparent")
        controls.grid(row=0, column=0, pady=(0, 8))
        for index, (label, action) in enumerate(
            [("⏮", media_previous), ("⏯", media_play_pause), ("⏭", media_next)]
        ):
            ctk.CTkButton(
                controls,
                text=label,
                width=70,
                height=40,
                fg_color="#2D2D33",
                hover_color=self.accent_hover,
                command=action,
            ).grid(row=0, column=index, padx=4)

        stats = get_system_stats()
        self._mini_stat(1, "CPU", f"{stats['cpu_percent']:.0f}%", stats["cpu_percent"])
        self._mini_stat(2, "RAM", f"{stats['ram_percent']:.0f}%", stats["ram_percent"])
        self._quick_buttons(3, self.config.get("shortcuts", [])[:4])

    def _render_game(self, context: AppContext) -> None:
        stats = get_system_stats()
        self._mini_stat(0, "CPU", f"{stats['cpu_percent']:.0f}%", stats["cpu_percent"])
        self._mini_stat(1, "RAM", f"{stats['ram_percent']:.0f}%", stats["ram_percent"])
        gpu = stats.get("gpu", {})
        if gpu.get("available"):
            self._mini_stat(
                2,
                "GPU",
                f"{gpu.get('load_percent', 0):.0f}% · {gpu.get('name', 'GPU')[:18]}",
                gpu.get("load_percent", 0),
            )
            row = 3
        else:
            row = 2

        actions = ctk.CTkFrame(self.content, fg_color="transparent")
        actions.grid(row=row, column=0, sticky="ew", pady=6)
        for index, (name, target, launch_type) in enumerate(
            [
                ("Task Mgr", "taskmgr", "app"),
                ("Explorer", "explorer", "app"),
                ("Terminal", "wt", "app"),
            ]
        ):
            ctk.CTkButton(
                actions,
                text=name,
                height=34,
                fg_color="#2D2D33",
                hover_color=self.accent_hover,
                command=lambda t=target, lt=launch_type: launch(t, lt),
            ).grid(row=0, column=index, sticky="ew", padx=3)
            actions.grid_columnconfigure(index, weight=1)

        self._quick_buttons(row + 1, self.config.get("shortcuts", [])[:3])

    def _render_browser(self, context: AppContext) -> None:
        stats = get_system_stats()
        self._mini_stat(0, "CPU", f"{stats['cpu_percent']:.0f}%", stats["cpu_percent"])
        self._mini_stat(1, "RAM", f"{stats['ram_percent']:.0f}%", stats["ram_percent"])
        self._quick_buttons(2, self.config.get("shortcuts", [])[:6])

    def _render_general(self, context: AppContext) -> None:
        stats = get_system_stats()
        self._mini_stat(0, "CPU", f"{stats['cpu_percent']:.0f}%", stats["cpu_percent"])
        self._mini_stat(1, "RAM", f"{stats['ram_percent']:.0f}%", stats["ram_percent"])
        net = stats.get("network", {})
        self._mini_stat(
            2,
            "Network",
            f"↓ {net.get('download_mbps', 0):.1f} Mbps  ↑ {net.get('upload_mbps', 0):.1f} Mbps",
        )
        battery = stats.get("battery", {})
        if battery.get("available"):
            self._mini_stat(
                3,
                "Battery",
                f"{battery.get('percent', 0):.0f}% · {battery.get('time_left', '—')}",
                battery.get("percent"),
            )
            row = 4
        else:
            row = 3
        self._quick_buttons(row, self.config.get("shortcuts", [])[:4])

    def _quick_buttons(self, row: int, shortcuts: list) -> None:
        if not shortcuts:
            return
        frame = ctk.CTkFrame(self.content, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", pady=(6, 0))
        for index, shortcut in enumerate(shortcuts):
            ctk.CTkButton(
                frame,
                text=shortcut.get("name", "App")[:14],
                height=32,
                fg_color="#2D2D33",
                hover_color=self.accent_hover,
                command=lambda s=shortcut: launch(s.get("target", ""), s.get("type", "app")),
            ).grid(row=index // 2, column=index % 2, sticky="ew", padx=3, pady=3)
            frame.grid_columnconfigure(index % 2, weight=1)
