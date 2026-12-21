"""Read-only snapshots. Keep just one generation of CPU counters."""
import time
from threading import Lock

import psutil

_lock = Lock()
_previous = {}


def snapshot():
    with _lock:
        return _sample()


def _sample():
    current = {}
    rows = []
    cores = psutil.cpu_count() or 1
    for pid in psutil.pids():
        if pid == 0:  # Windows idle time isn't CPU work.
            continue
        try:
            proc = psutil.Process(pid)
            info = proc.as_dict(attrs=['name', 'ppid', 'username', 'create_time',
                                       'cpu_times', 'memory_info'], ad_value=None)
            if not proc.is_running():
                continue
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            info = {}
        start = info.get('create_time')
        times = info.get('cpu_times')
        memory = info.get('memory_info')
        cpu = age = None
        pending = False
        if start is not None:
            age = max(0, int(time.time() - start))
            if times is not None:
                key = pid, start
                now = time.monotonic()
                total = times.user + times.system
                current[key] = now, total
                old = _previous.get(key)
                if old and 0.5 <= now - old[0] <= 60 and total >= old[1]:
                    percent = 100 * (total - old[1]) / (now - old[0]) / cores
                    cpu = round(min(100, percent), 2)
                else:
                    pending = True
                    if old and now - old[0] < 0.5:
                        current[key] = old
        rows.append(dict(pid=pid, ppid=info.get('ppid'), name=info.get('name'),
                         owner=info.get('username'), cpu=cpu, pending=pending,
                         memory=memory.rss if memory else None, age=age))
    _previous.clear()
    _previous.update(current)
    return rows
