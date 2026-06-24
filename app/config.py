import json
import os
from copy import deepcopy
from pathlib import Path

DEFAULT_SHORTCUTS = [
    {"name": "Google", "type": "url", "target": "https://www.google.com"},
    {"name": "Chrome", "type": "app", "target": "chrome"},
    {"name": "Edge", "type": "app", "target": "msedge"},
    {"name": "Explorer", "type": "app", "target": "explorer"},
    {"name": "Notepad", "type": "app", "target": "notepad"},
    {"name": "Calculator", "type": "app", "target": "calc"},
    {"name": "Settings", "type": "url", "target": "ms-settings:"},
    {"name": "Terminal", "type": "app", "target": "wt"},
    {"name": "Task Manager", "type": "app", "target": "taskmgr"},
    {"name": "Downloads", "type": "folder", "target": "%USERPROFILE%\\Downloads"},
]

DEFAULT_CONFIG = {
    "refresh_interval_ms": 1500,
    "always_on_top": False,
    "minimize_to_tray": True,
    "start_with_windows": False,
    "start_minimized": False,
    "theme": "blue",
    "alert_cpu_threshold": 90,
    "alert_ram_threshold": 90,
    "alert_cooldown_seconds": 120,
    "hotkey_show_hide": "ctrl+shift+h",
    "hotkey_overlay": "ctrl+shift+o",
    "overlay_enabled": True,
    "overlay_auto_context": True,
    "overlay_opacity": 0.92,
    "overlay_position": "top-right",
    "weather_city": "New York",
    "weather_lat": 40.7128,
    "weather_lon": -74.006,
    "notes": "",
    "clipboard_history": [],
    "clipboard_max_items": 25,
    "scheduled_launches": [],
    "known_games": [],
    "shortcuts": DEFAULT_SHORTCUTS,
}

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.json"
NOTES_PATH = Path(__file__).resolve().parent.parent / "notes.txt"


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            with CONFIG_PATH.open(encoding="utf-8") as handle:
                data = json.load(handle)
            merged = deepcopy(DEFAULT_CONFIG)
            for key in DEFAULT_CONFIG:
                if key in data:
                    merged[key] = data[key]
            if isinstance(data.get("shortcuts"), list) and data["shortcuts"]:
                merged["shortcuts"] = data["shortcuts"]
            if NOTES_PATH.exists():
                merged["notes"] = NOTES_PATH.read_text(encoding="utf-8")
            return merged
        except (json.JSONDecodeError, OSError):
            pass
    save_config(DEFAULT_CONFIG)
    return deepcopy(DEFAULT_CONFIG)


def save_config(config: dict) -> None:
    payload = deepcopy(config)
    notes = payload.pop("notes", "")
    NOTES_PATH.write_text(notes, encoding="utf-8")
    with CONFIG_PATH.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


def expand_path(path: str) -> str:
    return os.path.expandvars(os.path.expanduser(path))
