import psutil

_warmed_up = False
_last_net = None


def _bytes_to_gb(value: int) -> float:
    return value / (1024 ** 3)


def _format_uptime(seconds: int) -> str:
    days, remainder = divmod(int(seconds), 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, _ = divmod(remainder, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours or days:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return " ".join(parts)


def get_gpu_stats() -> dict:
    try:
        import GPUtil

        gpus = GPUtil.getGPUs()
        if gpus:
            gpu = gpus[0]
            return {
                "available": True,
                "name": gpu.name,
                "load_percent": round(gpu.load * 100, 1),
                "memory_percent": round(gpu.memoryUtil * 100, 1),
                "memory_used_mb": round(gpu.memoryUsed, 0),
                "memory_total_mb": round(gpu.memoryTotal, 0),
                "temperature": gpu.temperature,
            }
    except Exception:
        pass
    return {"available": False}


def get_battery_stats() -> dict:
    battery = psutil.sensors_battery()
    if battery is None:
        return {"available": False}
    hours, minutes = divmod(int(battery.secsleft), 3600) if battery.secsleft > 0 else (0, 0)
    _, minutes = divmod(minutes, 60) if battery.secsleft > 0 else (0, 0)
    return {
        "available": True,
        "percent": battery.percent,
        "plugged": battery.power_plugged,
        "time_left": f"{hours}h {minutes}m" if battery.secsleft > 0 else ("Charging" if battery.power_plugged else "—"),
    }


def get_network_stats() -> dict:
    global _last_net
    counters = psutil.net_io_counters()
    now = psutil.time.time()
    download_mbps = 0.0
    upload_mbps = 0.0

    if _last_net is not None:
        elapsed = max(now - _last_net["time"], 0.001)
        download_mbps = (counters.bytes_recv - _last_net["recv"]) * 8 / elapsed / 1_000_000
        upload_mbps = (counters.bytes_sent - _last_net["sent"]) * 8 / elapsed / 1_000_000

    _last_net = {"time": now, "recv": counters.bytes_recv, "sent": counters.bytes_sent}
    return {
        "download_mbps": max(0.0, download_mbps),
        "upload_mbps": max(0.0, upload_mbps),
        "total_sent_gb": _bytes_to_gb(counters.bytes_sent),
        "total_recv_gb": _bytes_to_gb(counters.bytes_recv),
    }


def get_system_stats() -> dict:
    global _warmed_up
    if not _warmed_up:
        psutil.cpu_percent(interval=0.1)
        _warmed_up = True

    cpu_percent = psutil.cpu_percent(interval=None)
    cpu_count = psutil.cpu_count(logical=True) or 0
    cpu_freq = psutil.cpu_freq()
    cpu_ghz = cpu_freq.current / 1000 if cpu_freq and cpu_freq.current else 0

    memory = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")
    boot_time = psutil.boot_time()
    uptime_seconds = max(0, int(psutil.time.time() - boot_time))

    stats = {
        "cpu_percent": cpu_percent,
        "cpu_count": cpu_count,
        "cpu_ghz": cpu_ghz,
        "ram_percent": memory.percent,
        "ram_used_gb": _bytes_to_gb(memory.used),
        "ram_total_gb": _bytes_to_gb(memory.total),
        "ram_available_gb": _bytes_to_gb(memory.available),
        "disk_percent": disk.percent,
        "disk_used_gb": _bytes_to_gb(disk.used),
        "disk_total_gb": _bytes_to_gb(disk.total),
        "uptime": _format_uptime(uptime_seconds),
        "gpu": get_gpu_stats(),
        "battery": get_battery_stats(),
        "network": get_network_stats(),
    }
    return stats
