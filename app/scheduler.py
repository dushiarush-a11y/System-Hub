import datetime
import threading
import time

from app.launcher import launch


class ScheduleService:
    DAY_MAP = {
        "mon": 0, "tue": 1, "wed": 2, "thu": 3,
        "fri": 4, "sat": 5, "sun": 6,
    }

    def __init__(self, on_launch=None):
        self._on_launch = on_launch or (lambda _msg: None)
        self._config = {"scheduled_launches": []}
        self._fired: set[str] = set()
        self._running = False
        self._thread: threading.Thread | None = None

    def update_config(self, config: dict) -> None:
        self._config = config

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        while self._running:
            self._tick()
            time.sleep(20)

    def _tick(self) -> None:
        now = datetime.datetime.now()
        today_key = now.strftime("%Y-%m-%d")
        weekday = now.weekday()
        current = now.strftime("%H:%M")

        for index, item in enumerate(self._config.get("scheduled_launches", [])):
            if not item.get("enabled", True):
                continue
            if item.get("time") != current:
                continue
            days = item.get("days") or list(self.DAY_MAP.keys())
            day_indexes = {self.DAY_MAP[day.lower()[:3]] for day in days if day.lower()[:3] in self.DAY_MAP}
            if weekday not in day_indexes:
                continue

            fire_key = f"{today_key}:{index}:{current}"
            if fire_key in self._fired:
                continue
            self._fired.add(fire_key)

            success, message = launch(item.get("target", ""), item.get("type", "app"))
            name = item.get("name", "Scheduled app")
            self._on_launch(message if success else f"{name} failed: {message}")

        if now.hour == 0 and now.minute == 0:
            self._fired.clear()
