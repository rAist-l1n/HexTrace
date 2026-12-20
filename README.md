<p align="center"><img src="static/images/hextrace.png" width="160" alt="HexTrace"></p>

# HexTrace

**v0.2.0** | Python · Flask · JavaScript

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
2. Flask merges records by mode, timestamp, record ID and host. Sentinel evaluates the latest 1,000 records. Missing users or addresses marked with a dash are excluded. Account domains and logon types are not distinguished.
3. Blackbox displays the contributing records. Each bar represents an active UTC minute. Click to filter the table. System shows CPU, RAM and usage of the volume holding the database.

## Tests

Run python -m unittest discover -s tests -v from the project folder using the virtual environment. The tests use sample XML and a temporary database. Native Windows collection still needs validation.

## Future work

Investigation notes, longer Blackbox replay, Ghost and Phantasm.
