<p align="center"><img src="static/images/hextrace.png" width="160" alt="HexTrace"></p>

# HexTrace

**v0.2.1** | Python · Flask · JavaScript

HexTrace is a local lab for investigating suspicious sign-ins. Sentinel checks authentication events for patterns. Blackbox shows the exact records that triggered each alert.

The demo uses 30 synthetic events across four hosts. Simulation is the default. Live mode reads local Windows sign-ins. Both modes show real system usage.

![Security overview showing seven failed logins and one high-severity alert](docs/overview.webp)

## Investigate a sign-in

1. Open **Investigate** on the high-severity alert. Five failed attempts for `alex` on `vault-01` begin at 08:03:30 UTC. A successful login follows at 08:04:20 from the same address, `192.0.2.45`.
2. Search the event log for `vault-01` to isolate those six records. The table shows newest first. The evidence timeline reads oldest first.
3. Replace the search with `succeeded`. The table shows 23 of 30 records. The timeline still includes the failures because filtering only changes the table.

![Blackbox timeline and the filtered event log](docs/investigation.webp)

## Detection rule HT-001

Sentinel sorts records by time and keeps a queue of failures for each combination of source IP, host and username. At each event it discards failures older than 60 seconds. A successful login with at least five remaining failures triggers a high-severity alert. Every success resets that queue.

The rule includes failures exactly 60 seconds old. It can flag a legitimate user retrying a password and miss attempts spread across multiple addresses. Verify the sign-in with the account owner before concluding that the account was compromised.

## Run locally

Open PowerShell in the extracted folder containing app.py. Use Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [the dashboard](http://127.0.0.1:5000). Press Ctrl+C to stop Flask.

## Live mode and privacy

Choose Live · Windows only on an authorized machine. Each refresh runs a read-only PowerShell query for the newest 500 Security events matching 4624 or 4625. Check the Security log in Event Viewer for the same time, account and host. An access error displays a warning with cached records. The app never requests elevation. Keep Flask on loopback. Anyone with local access to the dashboard can view the logs.

SQLite stores timestamps, record IDs, hosts, usernames, addresses and outcomes in instance/events.sqlite in plaintext. Each mode keeps up to 10,000 records. To clear both histories, stop Flask and remove that database. Keep it out of Git and shared archives.

## How it works

1. The browser requests a snapshot on load and every 15 seconds while Auto is checked. Closing the page stops polling. Bursts exceeding 500 events between polls can leave gaps.
2. Flask merges records by mode, timestamp, record ID and host. Sentinel evaluates the latest 1,000 records. Unknown users and hosts are excluded. Missing addresses qualify only for logon types 2, 7 and 11. Domain and logon type separate queues.
3. Blackbox displays the contributing records. Each bar represents an active UTC minute. Click to filter the table. Pulse shows CPU, RAM and usage of the volume holding the database.

## Tests

Run python -m unittest discover -s tests -v from the project folder using the virtual environment. The tests use sample XML and a temporary database. Validate the updated collector on Windows.

## Future work

Investigation notes, longer Blackbox replay, Ghost and Phantasm.

## 0.2.1 update

Stop Flask before applying the update over 0.2.0. Keep your instance folder and .gitignore. Run the tests before starting app.py. Use a hard browser refresh. The first snapshot adds a companion SQLite table and a cleanup trigger. Old records receive context when collected again. Older records outside that batch can lack these details.

Pulse samples logical CPU usage, memory, disk space, system uptime, process count and aggregate network rates. Wait for two samples for rates. The app stores no process list. Closing the tab stops automatic sampling. Simulation uses real host counters.

The local API remains unauthenticated. Use only on a trusted single-user development computer. SQLite data including domains, usernames and addresses remains in plaintext. Do not expose the server or include databases in commits. The display reports excluded records for HT-001. Locally classified sign-ins without an IP share a queue by host, user, domain and logon type. A match warrants investigation and can be a false positive.
