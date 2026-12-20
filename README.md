<p align="center"><img src="static/images/hextrace.png" width="160" alt="HexTrace"></p>

# HexTrace

**v0.1.0 · Awakening** | Python · Flask · JavaScript | MIT

HexTrace is a local lab for investigating suspicious sign-ins. Sentinel checks authentication events for patterns. Blackbox shows the exact records that triggered each alert.

The demo uses 30 synthetic events across four hosts. It runs in memory and does not read your computer’s logs or store investigation data.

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

From the cloned repository in PowerShell, with Python installed (tested on Windows with Python 3.13.3), run the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [the dashboard](http://127.0.0.1:5000). Press Ctrl+C to stop Flask.

## How the dashboard works

```mermaid
flowchart TD
    A[Synthetic events] --> B[Sentinel rule HT-001]
    A --> C[Flask dashboard]
    B --> D[Matching evidence]
    D --> C
    C --> E[Searchable event log]
    C --> F[Blackbox timeline]
```

[Sentinel](modules/sentinel.py) generates and evaluates the sample records on each request. [Flask](app.py) passes the results to the [dashboard template](templates/index.html). [JavaScript](static/js/script.js) filters rows locally.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The [three tests](tests/test_sentinel.py) check the six-event timeline, separation between users and the difference between 60 and 61 seconds.

## Roadmap

- [ ] Store event history in SQLite.
- [ ] Import Windows authentication events with a separate demo mode.
- [ ] Add activity charts and investigation notes.

## License

[MIT](LICENSE)
