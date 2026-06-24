import psutil


def get_top_processes(limit: int = 12, sort_by: str = "memory") -> list[dict]:
    processes = []
    for proc in psutil.process_iter(["pid", "name", "memory_percent", "cpu_percent"]):
        try:
            info = proc.info
            processes.append(
                {
                    "pid": info["pid"],
                    "name": info["name"] or "Unknown",
                    "memory_percent": info["memory_percent"] or 0.0,
                    "cpu_percent": info["cpu_percent"] or 0.0,
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    key = "memory_percent" if sort_by == "memory" else "cpu_percent"
    processes.sort(key=lambda item: item[key], reverse=True)
    return processes[:limit]


def kill_process(pid: int) -> tuple[bool, str]:
    try:
        proc = psutil.Process(pid)
        name = proc.name()
        proc.terminate()
        proc.wait(timeout=3)
        return True, f"Closed {name} (PID {pid})"
    except psutil.NoSuchProcess:
        return False, "Process already closed"
    except psutil.AccessDenied:
        return False, "Access denied — run as admin or use Task Manager"
    except psutil.TimeoutExpired:
        try:
            proc.kill()
            return True, f"Force-closed PID {pid}"
        except psutil.Error as error:
            return False, str(error)
    except psutil.Error as error:
        return False, str(error)
