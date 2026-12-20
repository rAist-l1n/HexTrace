"""Synthetic authentication records, in chronological order."""
from collections import defaultdict, deque
from datetime import datetime, timedelta


def scenario():
    start = datetime(2026, 12, 20, 8, 0)
    rows = []
    for i in range(30):
        burst = 21 <= i <= 26
        host = "vault-01" if burst else ["edge-02", "relay-01", "desk-04"][i % 3]
        rows.append(dict(time=start + timedelta(seconds=i * 10),
                         host=host, source="192.0.2.45" if burst else f"198.51.100.{10+i%3}",
                         user="alex" if burst else ["lee", "sam", "kai"][i % 3],
                         action="Login failed" if 21 <= i <= 25 or i in (4, 13)
                         else "Login succeeded"))
    return rows


def detect(events):
    """Alert on a success following 5 failures in the prior 60 seconds."""
    recent = defaultdict(deque)
    alerts = []
    for event in sorted(events, key=lambda e: e["time"]):
        key = (event["source"], event["host"], event["user"],
               event.get("domain", "-"), event.get("logon_type", "-"))
        failures = recent[key]
        while failures and event["time"] - failures[0]["time"] > timedelta(seconds=60):
            failures.popleft()
        if event["action"] == "Login failed":
            failures.append(event)
        elif event["action"] == "Login succeeded":
            if len(failures) >= 5:
                alerts.append([*failures, event])
            failures.clear()
    return alerts
