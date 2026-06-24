import ctypes
from dataclasses import dataclass

user32 = ctypes.windll.user32

MUSIC_PROCESSES = {
    "spotify.exe", "applemusic.exe", "itunes.exe", "groove.exe",
    "musicbee.exe", "vlc.exe", "aimp.exe", "foobar2000.exe",
}
BROWSER_PROCESSES = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe",
    "opera.exe", "vivaldi.exe", "arc.exe",
}
DEFAULT_GAME_PROCESSES = {
    "cs2.exe", "valorant-win64-shipping.exe", "valorant.exe",
    "fortniteclient-win64-shipping.exe", "r5apex.exe", "cod.exe",
    "eldenring.exe", "gta5.exe", "rocketleague.exe", "overwatch.exe",
    "minecraft.exe", "javaw.exe", "destiny2.exe", "dota2.exe",
    "league of legends.exe", "leagueclientux.exe", "steam.exe",
}


@dataclass
class AppContext:
    kind: str
    process_name: str
    window_title: str
    exe_path: str = ""


def _get_foreground_info() -> tuple[int, str, str, str]:
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return 0, "", "", ""

    length = user32.GetWindowTextLengthW(hwnd)
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    title = buffer.value

    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

    try:
        import psutil

        proc = psutil.Process(pid.value)
        return pid.value, proc.name(), title, proc.exe()
    except Exception:
        return pid.value, "", title, ""


def detect_context(known_games: list[str] | None = None) -> AppContext:
    _pid, process_name, title, exe_path = _get_foreground_info()
    process_lower = process_name.lower()
    exe_lower = exe_path.lower() if exe_path else ""
    game_set = {name.lower() for name in (known_games or [])} | DEFAULT_GAME_PROCESSES

    from app.media import get_now_playing

    media = get_now_playing(title, process_name)
    if media.get("title") and media.get("status") in {"Playing", "Paused", "2", "3", "4", "5"}:
        return AppContext(kind="music", process_name=process_name, window_title=title, exe_path=exe_path)

    if process_lower in MUSIC_PROCESSES or any(name in exe_lower for name in ("spotify", "apple music")):
        return AppContext(kind="music", process_name=process_name, window_title=title, exe_path=exe_path)

    if process_lower in game_set or any(game in exe_lower for game in game_set):
        return AppContext(kind="game", process_name=process_name, window_title=title, exe_path=exe_path)

    if process_lower in BROWSER_PROCESSES:
        return AppContext(kind="browser", process_name=process_name, window_title=title, exe_path=exe_path)

    if title and process_name and process_name.lower() not in {"explorer.exe", "systemhub", "python.exe", "pythonw.exe"}:
        if any(token in title.lower() for token in ("game", "playing", "multiplayer")):
            return AppContext(kind="game", process_name=process_name, window_title=title, exe_path=exe_path)

    return AppContext(kind="general", process_name=process_name, window_title=title, exe_path=exe_path)
