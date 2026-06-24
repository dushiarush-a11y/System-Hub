import customtkinter as ctk

from app.alerts import AlertManager
from app.clipboard_history import ClipboardHistory
from app.config import load_config, save_config
from app.context import detect_context
from app.hotkeys import HotkeyService
from app.launcher import launch, launch_raw
from app.monitors import get_system_stats
from app.overlay import ContextOverlay
from app.processes import get_top_processes, kill_process
from app.scheduler import ScheduleService
from app.startup import is_startup_enabled, set_startup_enabled
from app.theme import CARD, SURFACE, TEXT_MUTED, THEMES, get_theme
from app.tray import TrayManager
from app.weather import fetch_weather
from app.widgets import MetricCard, ShortcutManagerDialog

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class SystemHubApp(ctk.CTk):
    def __init__(self, start_minimized: bool = False):
        super().__init__()
        self.config_data = load_config()
        self._quitting = False
        self._apply_theme()

        self.title("System Hub")
        self.geometry("1040x760")
        self.minsize(920, 680)

        self.status_var = ctk.StringVar(value="Ready")
        self.alert_manager = AlertManager()
        self.clipboard = ClipboardHistory(int(self.config_data.get("clipboard_max_items", 25)))
        self.scheduler = ScheduleService(on_launch=lambda msg: self.after(0, lambda: self.set_status(msg)))
        self.scheduler.update_config(self.config_data)
        self.scheduler.start()
        self.hotkeys = HotkeyService()

        self._build_ui()
        self.rebuild_shortcuts()

        self.tray = TrayManager(on_show=self._show_from_tray, on_quit=self._quit_from_tray)
        self.tray.start()

        self.overlay = ContextOverlay(self, self.config_data)
        if self.config_data.get("overlay_enabled"):
            self.overlay.show()

        self._register_hotkeys()
        self._schedule_refresh()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if start_minimized or self.config_data.get("start_minimized"):
            self.after(100, self._hide_to_tray)

    def _apply_theme(self) -> None:
        theme = get_theme(self.config_data.get("theme", "blue"))
        self.accent = theme["accent"]
        self.accent_hover = theme["accent_hover"]
        self.configure(fg_color=SURFACE)
        if self.config_data.get("always_on_top"):
            self.attributes("-topmost", True)

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(header, text="System Hub", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header, text="Monitor · Launch · Smart overlay",
            font=ctk.CTkFont(size=13), text_color=TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w")

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, rowspan=2, sticky="e")
        ctk.CTkButton(actions, text="Toggle overlay", width=120, fg_color="#2D2D33", hover_color=self.accent_hover, command=self._toggle_overlay).pack(side="left", padx=4)
        ctk.CTkButton(actions, text="Hide to tray", width=100, fg_color="#2D2D33", hover_color=self.accent_hover, command=self._hide_to_tray).pack(side="left", padx=4)

        self.tabs = ctk.CTkTabview(self, fg_color=CARD)
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 8))
        self.tabs.add("Home")
        self.tabs.add("Processes")
        self.tabs.add("Network")
        self.tabs.add("Tools")
        self.tabs.add("Schedule")
        self.tabs.add("Apps")
        self.tabs.add("Settings")

        self._build_home_tab()
        self._build_processes_tab()
        self._build_network_tab()
        self._build_tools_tab()
        self._build_schedule_tab()
        self._build_apps_tab()
        self._build_settings_tab()

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 14))
        ctk.CTkLabel(footer, textvariable=self.status_var, text_color=TEXT_MUTED, anchor="w").pack(side="left")
        self.context_label = ctk.CTkLabel(footer, text="", text_color=self.accent, anchor="e")
        self.context_label.pack(side="right")

    def _build_home_tab(self) -> None:
        tab = self.tabs.tab("Home")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(tab, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(8, 6), pady=8)
        left.grid_columnconfigure(0, weight=1)

        self.cpu_card = MetricCard(left, "CPU Usage", self.accent)
        self.cpu_card.grid(row=0, column=0, sticky="ew", pady=6)
        self.ram_card = MetricCard(left, "Memory", self.accent)
        self.ram_card.grid(row=1, column=0, sticky="ew", pady=6)
        self.disk_card = MetricCard(left, "Disk (C:)", self.accent)
        self.disk_card.grid(row=2, column=0, sticky="ew", pady=6)
        self.gpu_card = MetricCard(left, "GPU", self.accent)
        self.gpu_card.grid(row=3, column=0, sticky="ew", pady=6)

        uptime_card = ctk.CTkFrame(left, fg_color=CARD, corner_radius=12)
        uptime_card.grid(row=4, column=0, sticky="ew", pady=6)
        ctk.CTkLabel(uptime_card, text="UPTIME", text_color=TEXT_MUTED, font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=16, pady=(12, 4))
        self.uptime_label = ctk.CTkLabel(uptime_card, text="—", font=ctk.CTkFont(size=22, weight="bold"))
        self.uptime_label.pack(anchor="w", padx=16, pady=(0, 12))

        right = ctk.CTkFrame(tab, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 8), pady=8)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="Quick Launch", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, sticky="w")
        self.shortcuts_frame = ctk.CTkScrollableFrame(right, fg_color=CARD, corner_radius=12, label_text="Apps")
        self.shortcuts_frame.grid(row=1, column=0, sticky="nsew", pady=8)
        for col in range(3):
            self.shortcuts_frame.grid_columnconfigure(col, weight=1)

        run_frame = ctk.CTkFrame(right, fg_color=CARD, corner_radius=12)
        run_frame.grid(row=2, column=0, sticky="ew")
        run_frame.grid_columnconfigure(0, weight=1)
        self.run_entry = ctk.CTkEntry(run_frame, placeholder_text="Run app, folder, or URL…", height=38)
        self.run_entry.grid(row=0, column=0, sticky="ew", padx=(14, 8), pady=14)
        self.run_entry.bind("<Return>", lambda _e: self._run_custom_command())
        ctk.CTkButton(run_frame, text="Run", width=80, fg_color=self.accent, hover_color=self.accent_hover, command=self._run_custom_command).grid(row=0, column=1, padx=(0, 14), pady=14)

    def _build_processes_tab(self) -> None:
        tab = self.tabs.tab("Processes")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkLabel(top, text="Top processes", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        self.process_sort = ctk.CTkSegmentedButton(top, values=["memory", "cpu"], command=lambda _v: self._refresh_processes())
        self.process_sort.set("memory")
        self.process_sort.pack(side="right")

        self.process_list = ctk.CTkScrollableFrame(tab, fg_color=CARD, corner_radius=12)
        self.process_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.process_list.grid_columnconfigure(0, weight=1)

    def _build_network_tab(self) -> None:
        tab = self.tabs.tab("Network")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        self.net_card = MetricCard(tab, "Download", self.accent)
        self.net_card.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        self.upload_card = MetricCard(tab, "Upload", self.accent)
        self.upload_card.grid(row=0, column=1, sticky="ew", padx=8, pady=8)
        self.battery_card = MetricCard(tab, "Battery", self.accent)
        self.battery_card.grid(row=1, column=0, sticky="ew", padx=8, pady=8)
        self.network_total_card = MetricCard(tab, "Total traffic", self.accent)
        self.network_total_card.grid(row=1, column=1, sticky="ew", padx=8, pady=8)

    def _build_tools_tab(self) -> None:
        tab = self.tabs.tab("Tools")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        clip_frame = ctk.CTkFrame(tab, fg_color=CARD, corner_radius=12)
        clip_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        clip_frame.grid_rowconfigure(1, weight=1)
        clip_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(clip_frame, text="Clipboard history", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, sticky="w", padx=14, pady=12)
        self.clipboard_list = ctk.CTkScrollableFrame(clip_frame, fg_color="transparent")
        self.clipboard_list.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        right = ctk.CTkFrame(tab, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        weather_frame = ctk.CTkFrame(right, fg_color=CARD, corner_radius=12)
        weather_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        weather_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(weather_frame, text="Weather", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=3, sticky="w", padx=14, pady=(12, 8))
        self.weather_city_entry = ctk.CTkEntry(weather_frame, placeholder_text="City")
        self.weather_city_entry.insert(0, self.config_data.get("weather_city", "New York"))
        self.weather_city_entry.grid(row=1, column=0, sticky="ew", padx=(14, 8), pady=(0, 12))
        ctk.CTkButton(weather_frame, text="Refresh", width=90, fg_color=self.accent, hover_color=self.accent_hover, command=self._refresh_weather).grid(row=1, column=1, padx=(0, 14), pady=(0, 12))
        self.weather_label = ctk.CTkLabel(weather_frame, text="Loading weather…", text_color=TEXT_MUTED, anchor="w")
        self.weather_label.grid(row=2, column=0, columnspan=3, sticky="ew", padx=14, pady=(0, 12))

        notes_frame = ctk.CTkFrame(right, fg_color=CARD, corner_radius=12)
        notes_frame.grid(row=1, column=0, sticky="nsew")
        notes_frame.grid_rowconfigure(1, weight=1)
        notes_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(notes_frame, text="Quick notes", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, sticky="w", padx=14, pady=12)
        self.notes_box = ctk.CTkTextbox(notes_frame, fg_color="#2D2D33")
        self.notes_box.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
        self.notes_box.insert("1.0", self.config_data.get("notes", ""))
        ctk.CTkButton(notes_frame, text="Save notes", fg_color=self.accent, hover_color=self.accent_hover, command=self._save_notes).grid(row=2, column=0, sticky="e", padx=14, pady=(0, 12))

    def _build_schedule_tab(self) -> None:
        tab = self.tabs.tab("Schedule")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        form = ctk.CTkFrame(tab, fg_color=CARD, corner_radius=12)
        form.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Schedule app launches", font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, columnspan=4, sticky="w", padx=14, pady=12)
        self.sched_name = ctk.CTkEntry(form, placeholder_text="Name")
        self.sched_name.grid(row=1, column=0, padx=(14, 6), pady=4, sticky="ew")
        self.sched_target = ctk.CTkEntry(form, placeholder_text="App / URL / folder")
        self.sched_target.grid(row=1, column=1, padx=6, pady=4, sticky="ew")
        self.sched_time = ctk.CTkEntry(form, placeholder_text="HH:MM (24h)")
        self.sched_time.grid(row=1, column=2, padx=6, pady=4)
        self.sched_type = ctk.CTkOptionMenu(form, values=["app", "url", "folder"])
        self.sched_type.grid(row=1, column=3, padx=(6, 14), pady=4)
        self.sched_days = ctk.CTkEntry(form, placeholder_text="Days: mon,tue,wed…")
        self.sched_days.insert(0, "mon,tue,wed,thu,fri")
        self.sched_days.grid(row=2, column=0, columnspan=3, sticky="ew", padx=(14, 6), pady=(4, 12))
        ctk.CTkButton(form, text="Add schedule", fg_color=self.accent, hover_color=self.accent_hover, command=self._add_schedule).grid(row=2, column=3, padx=(6, 14), pady=(4, 12))

        self.schedule_list = ctk.CTkScrollableFrame(tab, fg_color=CARD, corner_radius=12)
        self.schedule_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.schedule_list.grid_columnconfigure(0, weight=1)
        self._refresh_schedule_list()

    def _build_apps_tab(self) -> None:
        tab = self.tabs.tab("Apps")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=8, pady=8)
        ctk.CTkLabel(top, text="Your apps & shortcuts", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="Add app…", fg_color=self.accent, hover_color=self.accent_hover, command=self._open_shortcut_manager).pack(side="right")

        self.apps_list = ctk.CTkScrollableFrame(tab, fg_color=CARD, corner_radius=12)
        self.apps_list.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.apps_list.grid_columnconfigure(0, weight=1)

    def _build_settings_tab(self) -> None:
        tab = self.tabs.tab("Settings")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(tab, fg_color=CARD, corner_radius=12)
        left.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        ctk.CTkLabel(left, text="General", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=16, pady=(14, 8))

        self.always_on_top_var = ctk.BooleanVar(value=self.config_data.get("always_on_top", False))
        ctk.CTkSwitch(left, text="Always on top", variable=self.always_on_top_var, command=self._toggle_always_on_top).pack(anchor="w", padx=16, pady=4)
        self.minimize_to_tray_var = ctk.BooleanVar(value=self.config_data.get("minimize_to_tray", True))
        ctk.CTkSwitch(left, text="Close hides to tray", variable=self.minimize_to_tray_var, command=self._toggle_minimize_to_tray).pack(anchor="w", padx=16, pady=4)

        startup_enabled = is_startup_enabled()
        self.config_data["start_with_windows"] = startup_enabled
        self.start_with_windows_var = ctk.BooleanVar(value=startup_enabled)
        ctk.CTkSwitch(left, text="Start with Windows", variable=self.start_with_windows_var, command=self._toggle_start_with_windows).pack(anchor="w", padx=16, pady=4)
        self.start_minimized_var = ctk.BooleanVar(value=self.config_data.get("start_minimized", False))
        ctk.CTkSwitch(left, text="Start minimized to tray", variable=self.start_minimized_var, command=self._toggle_start_minimized).pack(anchor="w", padx=16, pady=4)

        ctk.CTkLabel(left, text="Theme", text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(12, 4))
        self.theme_menu = ctk.CTkOptionMenu(left, values=list(THEMES.keys()), command=self._change_theme)
        self.theme_menu.set(self.config_data.get("theme", "blue"))
        self.theme_menu.pack(anchor="w", padx=16, pady=(0, 14))

        right = ctk.CTkFrame(tab, fg_color=CARD, corner_radius=12)
        right.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
        ctk.CTkLabel(right, text="Overlay & alerts", font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w", padx=16, pady=(14, 8))

        self.overlay_enabled_var = ctk.BooleanVar(value=self.config_data.get("overlay_enabled", True))
        ctk.CTkSwitch(right, text="Enable smart overlay", variable=self.overlay_enabled_var, command=self._toggle_overlay_enabled).pack(anchor="w", padx=16, pady=4)
        self.overlay_auto_var = ctk.BooleanVar(value=self.config_data.get("overlay_auto_context", True))
        ctk.CTkSwitch(right, text="Auto-show for music & games", variable=self.overlay_auto_var, command=self._toggle_overlay_auto).pack(anchor="w", padx=16, pady=4)

        ctk.CTkLabel(right, text="Overlay position", text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(8, 4))
        self.overlay_pos_menu = ctk.CTkOptionMenu(
            right, values=["top-right", "top-left", "bottom-right", "bottom-left"], command=self._change_overlay_position,
        )
        self.overlay_pos_menu.set(self.config_data.get("overlay_position", "top-right"))
        self.overlay_pos_menu.pack(anchor="w", padx=16)

        ctk.CTkLabel(right, text="Hotkeys: Ctrl+Shift+H (show/hide), Ctrl+Shift+O (overlay)", text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(12, 4))
        ctk.CTkLabel(right, text="CPU alert threshold (%)", text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(8, 4))
        self.cpu_alert_entry = ctk.CTkEntry(right, width=80)
        self.cpu_alert_entry.insert(0, str(self.config_data.get("alert_cpu_threshold", 90)))
        self.cpu_alert_entry.pack(anchor="w", padx=16)
        ctk.CTkLabel(right, text="RAM alert threshold (%)", text_color=TEXT_MUTED).pack(anchor="w", padx=16, pady=(8, 4))
        self.ram_alert_entry = ctk.CTkEntry(right, width=80)
        self.ram_alert_entry.insert(0, str(self.config_data.get("alert_ram_threshold", 90)))
        self.ram_alert_entry.pack(anchor="w", padx=16)
        ctk.CTkButton(right, text="Save alert settings", fg_color=self.accent, hover_color=self.accent_hover, command=self._save_alert_settings).pack(anchor="w", padx=16, pady=(12, 14))

    def rebuild_shortcuts(self) -> None:
        for widget in self.shortcuts_frame.winfo_children():
            widget.destroy()
        shortcuts = self.config_data.get("shortcuts", [])
        for index, shortcut in enumerate(shortcuts):
            r, c = divmod(index, 3)
            ctk.CTkButton(
                self.shortcuts_frame,
                text=shortcut.get("name", "App"),
                height=44,
                fg_color="#2D2D33",
                hover_color=self.accent_hover,
                command=lambda s=shortcut: self._launch_shortcut(s),
            ).grid(row=r, column=c, sticky="ew", padx=6, pady=6)
        add_index = len(shortcuts)
        ctk.CTkButton(
            self.shortcuts_frame, text="+ Add", height=44, fg_color="transparent", border_width=1,
            border_color=self.accent, hover_color=self.accent_hover, command=self._open_shortcut_manager,
        ).grid(row=add_index // 3, column=add_index % 3, sticky="ew", padx=6, pady=6)
        self._refresh_apps_list()

    def _refresh_apps_list(self) -> None:
        for widget in self.apps_list.winfo_children():
            widget.destroy()
        for index, shortcut in enumerate(self.config_data.get("shortcuts", [])):
            row = ctk.CTkFrame(self.apps_list, fg_color="#2D2D33", corner_radius=8)
            row.grid(row=index, column=0, sticky="ew", padx=8, pady=6)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=shortcut.get("name", "App"), font=ctk.CTkFont(size=14, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 0))
            ctk.CTkLabel(row, text=f"{shortcut.get('type', 'app')} · {shortcut.get('target', '')}", text_color=TEXT_MUTED, anchor="w").grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 10))
            ctk.CTkButton(row, text="Launch", width=70, fg_color=self.accent, hover_color=self.accent_hover, command=lambda s=shortcut: self._launch_shortcut(s)).grid(row=0, column=1, rowspan=2, padx=12, pady=8)

    def _refresh_processes(self) -> None:
        for widget in self.process_list.winfo_children():
            widget.destroy()
        processes = get_top_processes(sort_by=self.process_sort.get())
        for index, proc in enumerate(processes):
            row = ctk.CTkFrame(self.process_list, fg_color="#2D2D33", corner_radius=8)
            row.grid(row=index, column=0, sticky="ew", padx=8, pady=4)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                row,
                text=f"{proc['name']}  (PID {proc['pid']})",
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="w",
            ).grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 0))
            ctk.CTkLabel(
                row,
                text=f"CPU {proc['cpu_percent']:.1f}% · RAM {proc['memory_percent']:.1f}%",
                text_color=TEXT_MUTED,
                anchor="w",
            ).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
            ctk.CTkButton(
                row, text="End", width=56, height=28, fg_color="#4B1D1D", hover_color="#EF4444",
                command=lambda pid=proc["pid"], name=proc["name"]: self._kill_process(pid, name),
            ).grid(row=0, column=1, rowspan=2, padx=12, pady=8)

    def _refresh_clipboard(self) -> None:
        items = self.clipboard.poll()
        for widget in self.clipboard_list.winfo_children():
            widget.destroy()
        for index, item in enumerate(items[:15]):
            preview = item if len(item) <= 80 else item[:77] + "…"
            ctk.CTkButton(
                self.clipboard_list,
                text=preview,
                anchor="w",
                fg_color="#2D2D33",
                hover_color=self.accent_hover,
                command=lambda text=item: self.clipboard.copy_to_clipboard(text),
            ).grid(row=index, column=0, sticky="ew", pady=3)

    def _refresh_schedule_list(self) -> None:
        for widget in self.schedule_list.winfo_children():
            widget.destroy()
        for index, item in enumerate(self.config_data.get("scheduled_launches", [])):
            row = ctk.CTkFrame(self.schedule_list, fg_color="#2D2D33", corner_radius=8)
            row.grid(row=index, column=0, sticky="ew", padx=8, pady=6)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=item.get("name", "Scheduled"), font=ctk.CTkFont(size=13, weight="bold"), anchor="w").grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 0))
            ctk.CTkLabel(row, text=f"{item.get('time', '??:??')} · {', '.join(item.get('days', []))} · {item.get('target', '')}", text_color=TEXT_MUTED, anchor="w").grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
            ctk.CTkButton(row, text="Remove", width=72, fg_color="#4B1D1D", hover_color="#EF4444", command=lambda i=index: self._remove_schedule(i)).grid(row=0, column=1, rowspan=2, padx=12, pady=8)

    def _register_hotkeys(self) -> None:
        self.hotkeys.register(self.config_data.get("hotkey_show_hide", "ctrl+shift+h"), lambda: self.after(0, self._hotkey_toggle_window))
        self.hotkeys.register(self.config_data.get("hotkey_overlay", "ctrl+shift+o"), lambda: self.after(0, self._toggle_overlay))

    def _hotkey_toggle_window(self) -> None:
        if self.state() == "withdrawn":
            self._restore_window()
        else:
            self._hide_to_tray()

    def _launch_shortcut(self, shortcut: dict) -> None:
        success, message = launch(shortcut.get("target", ""), shortcut.get("type", "app"))
        self.set_status(message if success else message)

    def _run_custom_command(self) -> None:
        success, message = launch_raw(self.run_entry.get())
        self.set_status(message)
        if success:
            self.run_entry.delete(0, "end")

    def _open_shortcut_manager(self) -> None:
        ShortcutManagerDialog(self)

    def _kill_process(self, pid: int, name: str) -> None:
        success, message = kill_process(pid)
        self.set_status(message if success else f"Could not end {name}: {message}")
        self._refresh_processes()

    def _add_schedule(self) -> None:
        entry = {
            "name": self.sched_name.get().strip() or "Scheduled app",
            "target": self.sched_target.get().strip(),
            "type": self.sched_type.get(),
            "time": self.sched_time.get().strip(),
            "days": [day.strip() for day in self.sched_days.get().split(",") if day.strip()],
            "enabled": True,
        }
        if not entry["target"] or not entry["time"]:
            self.set_status("Enter a target and time (HH:MM)")
            return
        self.config_data.setdefault("scheduled_launches", []).append(entry)
        save_config(self.config_data)
        self.scheduler.update_config(self.config_data)
        self._refresh_schedule_list()
        self.set_status(f"Scheduled {entry['name']} at {entry['time']}")

    def _remove_schedule(self, index: int) -> None:
        items = self.config_data.get("scheduled_launches", [])
        if 0 <= index < len(items):
            removed = items.pop(index)
            save_config(self.config_data)
            self.scheduler.update_config(self.config_data)
            self._refresh_schedule_list()
            self.set_status(f"Removed schedule: {removed.get('name', 'item')}")

    def _save_notes(self) -> None:
        self.config_data["notes"] = self.notes_box.get("1.0", "end-1c")
        save_config(self.config_data)
        self.set_status("Notes saved")

    def _refresh_weather(self) -> None:
        city = self.weather_city_entry.get().strip()
        self.config_data["weather_city"] = city
        save_config(self.config_data)
        weather = fetch_weather(city, self.config_data.get("weather_lat"), self.config_data.get("weather_lon"))
        if weather.get("available"):
            self.weather_label.configure(
                text=f"{weather['city']}: {weather['temp_c']:.0f}°C · {weather['description']} · {weather['humidity']}% humidity · Wind {weather['wind_kmh']} km/h"
            )
        else:
            self.weather_label.configure(text=weather.get("error", "Weather unavailable"))

    def _save_alert_settings(self) -> None:
        try:
            self.config_data["alert_cpu_threshold"] = int(self.cpu_alert_entry.get())
            self.config_data["alert_ram_threshold"] = int(self.ram_alert_entry.get())
            save_config(self.config_data)
            self.set_status("Alert settings saved")
        except ValueError:
            self.set_status("Enter valid numbers for alert thresholds")

    def _toggle_always_on_top(self) -> None:
        self.config_data["always_on_top"] = self.always_on_top_var.get()
        self.attributes("-topmost", self.config_data["always_on_top"])
        save_config(self.config_data)

    def _toggle_minimize_to_tray(self) -> None:
        self.config_data["minimize_to_tray"] = self.minimize_to_tray_var.get()
        save_config(self.config_data)

    def _toggle_start_minimized(self) -> None:
        self.config_data["start_minimized"] = self.start_minimized_var.get()
        save_config(self.config_data)

    def _toggle_start_with_windows(self) -> None:
        enabled = self.start_with_windows_var.get()
        success, message = set_startup_enabled(enabled)
        if success:
            self.config_data["start_with_windows"] = enabled
            save_config(self.config_data)
            self.set_status(message)
        else:
            self.start_with_windows_var.set(not enabled)
            self.set_status(f"Startup error: {message}")

    def _change_theme(self, theme_name: str) -> None:
        self.config_data["theme"] = theme_name
        save_config(self.config_data)
        self.set_status(f"Theme set to {theme_name}. Restart app to apply everywhere.")

    def _toggle_overlay_enabled(self) -> None:
        self.config_data["overlay_enabled"] = self.overlay_enabled_var.get()
        save_config(self.config_data)
        if self.config_data["overlay_enabled"]:
            self.overlay.update_config(self.config_data)
            self.overlay.show()
        else:
            self.overlay.hide()

    def _toggle_overlay_auto(self) -> None:
        self.config_data["overlay_auto_context"] = self.overlay_auto_var.get()
        save_config(self.config_data)
        self.overlay.update_config(self.config_data)

    def _change_overlay_position(self, position: str) -> None:
        self.config_data["overlay_position"] = position
        save_config(self.config_data)
        self.overlay.update_config(self.config_data)
        if self.overlay.is_visible():
            self.overlay.show()

    def _toggle_overlay(self) -> None:
        self.overlay.update_config(self.config_data)
        self.overlay.toggle()

    def _hide_to_tray(self) -> None:
        self.withdraw()
        self.tray.notify("System Hub", "Running in background — Ctrl+Shift+H to show")

    def _show_from_tray(self) -> None:
        self.after(0, self._restore_window)

    def _restore_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    def _quit_from_tray(self) -> None:
        self.after(0, self._quit_app)

    def _refresh_all(self) -> None:
        stats = get_system_stats()
        self.cpu_card.update_metric(stats["cpu_percent"], f"{stats['cpu_percent']:.0f}%", f"{stats['cpu_count']} cores · {stats['cpu_ghz']:.1f} GHz")
        self.ram_card.update_metric(stats["ram_percent"], f"{stats['ram_percent']:.0f}%", f"{stats['ram_used_gb']:.1f} / {stats['ram_total_gb']:.1f} GB")
        self.disk_card.update_metric(stats["disk_percent"], f"{stats['disk_percent']:.0f}%", f"{stats['disk_used_gb']:.0f} / {stats['disk_total_gb']:.0f} GB")
        gpu = stats.get("gpu", {})
        if gpu.get("available"):
            self.gpu_card.update_metric(gpu.get("load_percent", 0), f"{gpu.get('load_percent', 0):.0f}%", f"{gpu.get('name', 'GPU')} · {gpu.get('temperature', '—')}°C")
        else:
            self.gpu_card.update_metric(None, "N/A", "No NVIDIA GPU detected via GPUtil")
        self.uptime_label.configure(text=stats["uptime"])

        net = stats.get("network", {})
        self.net_card.update_metric(None, f"{net.get('download_mbps', 0):.1f} Mbps", "Live download speed")
        self.upload_card.update_metric(None, f"{net.get('upload_mbps', 0):.1f} Mbps", "Live upload speed")
        battery = stats.get("battery", {})
        if battery.get("available"):
            self.battery_card.update_metric(battery.get("percent"), f"{battery.get('percent', 0):.0f}%", f"{'Plugged in' if battery.get('plugged') else 'On battery'} · {battery.get('time_left', '—')}")
        else:
            self.battery_card.update_metric(None, "N/A", "Desktop PC — no battery")
        self.network_total_card.update_metric(None, f"↓ {net.get('total_recv_gb', 0):.1f} GB", f"↑ {net.get('total_sent_gb', 0):.1f} GB since boot")

        context = detect_context(self.config_data.get("known_games", []))
        self.context_label.configure(text=f"Active: {context.kind} · {context.process_name or 'Desktop'}")

        for title, message in self.alert_manager.check(stats, self.config_data):
            self.tray.notify(title, message)

        self._refresh_processes()
        self._refresh_clipboard()

    def _schedule_refresh(self) -> None:
        if self._quitting:
            return
        self._refresh_all()
        if not hasattr(self, "_weather_loaded"):
            self._weather_loaded = True
            self._refresh_weather()
        interval = int(self.config_data.get("refresh_interval_ms", 1500))
        self.after(interval, self._schedule_refresh)

    def _on_close(self) -> None:
        if self.config_data.get("minimize_to_tray", True):
            self._hide_to_tray()
            return
        self._quit_app()

    def _quit_app(self) -> None:
        self._quitting = True
        self.config_data["notes"] = self.notes_box.get("1.0", "end-1c")
        save_config(self.config_data)
        self.scheduler.stop()
        self.hotkeys.unregister_all()
        self.clipboard.destroy()
        self.tray.stop()
        self.destroy()


def run_app(start_minimized: bool = False) -> None:
    app = SystemHubApp(start_minimized=start_minimized)
    app.mainloop()
