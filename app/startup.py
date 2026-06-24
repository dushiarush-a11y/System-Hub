"""Windows startup shortcut management."""

import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
STARTUP_FOLDER = Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
SHORTCUT_NAME = "System Hub.lnk"
LAUNCH_VBS = PROJECT_ROOT / "launch.vbs"


def is_startup_enabled() -> bool:
    return (STARTUP_FOLDER / SHORTCUT_NAME).exists()


def set_startup_enabled(enabled: bool) -> tuple[bool, str]:
    shortcut_path = STARTUP_FOLDER / SHORTCUT_NAME

    if enabled:
        if not LAUNCH_VBS.exists():
            return False, "launch.vbs not found in project folder"

        STARTUP_FOLDER.mkdir(parents=True, exist_ok=True)
        vbs_path = str(LAUNCH_VBS).replace("'", "''")
        shortcut = str(shortcut_path).replace("'", "''")

        script = f"""
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut('{shortcut}')
$link.TargetPath = 'wscript.exe'
$link.Arguments = '"{vbs_path}"'
$link.WorkingDirectory = '{str(PROJECT_ROOT).replace("'", "''")}'
$link.Description = 'System Hub — monitor and launch apps'
$link.Save()
"""
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                check=True,
                capture_output=True,
                text=True,
            )
            return True, "Added to Windows startup"
        except subprocess.CalledProcessError as error:
            detail = error.stderr.strip() or error.stdout.strip() or "Unknown error"
            return False, detail

    if shortcut_path.exists():
        try:
            shortcut_path.unlink()
            return True, "Removed from Windows startup"
        except OSError as error:
            return False, str(error)

    return True, "Startup already disabled"
