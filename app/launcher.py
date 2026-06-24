import os
import shutil
import subprocess
import webbrowser
from pathlib import Path

from app.config import expand_path

KNOWN_APPS = {
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
    "msedge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
    "explorer": ["explorer"],
    "notepad": ["notepad"],
    "calc": ["calc"],
    "wt": ["wt"],
    "taskmgr": ["taskmgr"],
    "cmd": ["cmd"],
}


def _resolve_app(target: str) -> str | None:
    target = target.strip()
    if not target:
        return None

    if os.path.isfile(target):
        return target

    expanded = expand_path(target)
    if os.path.isfile(expanded):
        return expanded

    if target.lower() in KNOWN_APPS:
        for candidate in KNOWN_APPS[target.lower()]:
            if os.path.isfile(candidate):
                return candidate
        return candidate

    found = shutil.which(target)
    if found:
        return found

    return target


def launch(target: str, launch_type: str = "app") -> tuple[bool, str]:
    try:
        if launch_type == "url":
            if target.startswith(("http://", "https://", "ms-settings:", "ms-")):
                os.startfile(target)
            else:
                webbrowser.open(target)
            return True, f"Opened {target}"

        if launch_type == "folder":
            folder = expand_path(target)
            if not os.path.isdir(folder):
                return False, f"Folder not found: {folder}"
            os.startfile(folder)
            return True, f"Opened {folder}"

        resolved = _resolve_app(target)
        if not resolved:
            return False, "No target specified"

        if resolved.lower() in {"explorer", "notepad", "calc", "wt", "taskmgr", "cmd"}:
            subprocess.Popen([resolved], shell=False)
        elif os.path.isfile(resolved):
            os.startfile(resolved)
        else:
            subprocess.Popen(resolved, shell=True)
        return True, f"Launched {target}"
    except OSError as error:
        return False, str(error)


def launch_raw(command: str) -> tuple[bool, str]:
    command = command.strip()
    if not command:
        return False, "Enter a command or path"

    if command.startswith(("http://", "https://")):
        return launch(command, "url")

    if os.path.isdir(expand_path(command)):
        return launch(command, "folder")

    return launch(command, "app")
