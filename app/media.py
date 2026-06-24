import ctypes
import subprocess

MEDIA_PREV = 0xB1
MEDIA_NEXT = 0xB0
MEDIA_PLAY_PAUSE = 0xB3


def send_media_key(vk_code: int) -> None:
    user32 = ctypes.windll.user32
    user32.keybd_event(vk_code, 0, 0, 0)
    user32.keybd_event(vk_code, 0, 2, 0)


def media_previous() -> None:
    send_media_key(MEDIA_PREV)


def media_next() -> None:
    send_media_key(MEDIA_NEXT)


def media_play_pause() -> None:
    send_media_key(MEDIA_PLAY_PAUSE)


def _parse_spotify_title(title: str) -> tuple[str, str]:
    if " - Spotify" in title:
        title = title.replace(" - Spotify", "")
    if "Spotify - " in title:
        title = title.replace("Spotify - ", "")
    parts = title.split(" - ", 1)
    if len(parts) == 2:
        return parts[1].strip(), parts[0].strip()
    return title.strip(), ""


def _get_media_via_powershell() -> dict | None:
    script = """
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType=WindowsRuntime]
    $mgr = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync().GetAwaiter().GetResult()
    $session = $mgr.GetCurrentSession()
    if ($null -eq $session) { exit 1 }
    $props = $session.TryGetMediaPropertiesAsync().GetAwaiter().GetResult()
    $app = $session.SourceAppUserModelId
    Write-Output ("TITLE:" + $props.Title)
    Write-Output ("ARTIST:" + $props.Artist)
    Write-Output ("APP:" + $app)
    Write-Output ("STATUS:" + $session.GetPlaybackInfo().PlaybackStatus)
} catch { exit 1 }
"""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Sta", "-Command", script],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if result.returncode != 0:
            return None
        data = {}
        for line in result.stdout.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                data[key.strip().lower()] = value.strip()
        if data.get("title"):
            return {
                "title": data.get("title", ""),
                "artist": data.get("artist", ""),
                "app": data.get("app", ""),
                "status": data.get("status", "Unknown"),
                "source": "system",
            }
    except (subprocess.TimeoutExpired, OSError):
        pass
    return None


def get_now_playing(fallback_title: str = "", fallback_process: str = "") -> dict:
    media = _get_media_via_powershell()
    if media and media.get("title"):
        return media

    process = fallback_process.lower()
    if "spotify" in process and fallback_title:
        title, artist = _parse_spotify_title(fallback_title)
        return {"title": title, "artist": artist, "app": "Spotify", "status": "Playing", "source": "title"}

    if fallback_title and any(
        token in process for token in ("spotify", "applemusic", "groove", "musicbee", "vlc", "itunes")
    ):
        return {"title": fallback_title, "artist": "", "app": fallback_process, "status": "Playing", "source": "title"}

    return {"title": "", "artist": "", "app": "", "status": "Stopped", "source": "none"}
