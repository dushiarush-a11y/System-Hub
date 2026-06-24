import time


class AlertManager:
    def __init__(self):
        self._last_cpu_alert = 0.0
        self._last_ram_alert = 0.0

    def check(self, stats: dict, config: dict) -> list[tuple[str, str]]:
        now = time.time()
        cooldown = int(config.get("alert_cooldown_seconds", 120))
        cpu_threshold = float(config.get("alert_cpu_threshold", 90))
        ram_threshold = float(config.get("alert_ram_threshold", 90))
        alerts = []

        cpu = stats.get("cpu_percent", 0)
        ram = stats.get("ram_percent", 0)

        if cpu >= cpu_threshold and now - self._last_cpu_alert >= cooldown:
            self._last_cpu_alert = now
            alerts.append(("CPU Alert", f"CPU usage is at {cpu:.0f}%"))

        if ram >= ram_threshold and now - self._last_ram_alert >= cooldown:
            self._last_ram_alert = now
            alerts.append(("Memory Alert", f"RAM usage is at {ram:.0f}%"))

        return alerts
