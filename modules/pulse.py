"""Sample host counters, keeping only the last network reading in memory."""
import time
from threading import Lock

import psutil

_lock = Lock()
_previous = None


def sample():
    global _previous
    cores = psutil.cpu_percent(interval=0.12, percpu=True)
    rates = None
    with _lock:
        now = time.monotonic()
        counters = psutil.net_io_counters()
        if counters:
            if _previous:
                stamp, old = _previous
                elapsed = now - stamp
                if elapsed >= 0.5:
                    rates = [round(max(0, getattr(counters, k) - getattr(old, k))
                                   / elapsed / 1024, 1) for k in ('bytes_recv', 'bytes_sent')]
            if not _previous or now - _previous[0] >= 0.5:
                _previous = now, counters
    return dict(cores=cores, rates=rates, processes=len(psutil.pids()),
                uptime=int(time.time() - psutil.boot_time()))
