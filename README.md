<p align="center"><img src="static/images/hextrace.png" width="160" alt="HexTrace"></p>

# HexTrace

**Windows sign-in investigation and process monitoring**
Python · Flask · SQLite · JavaScript · psutil

Five failed sign-ins cross a minute boundary. A sixth attempt succeeds. Would your detection rule catch it?

HexTrace correlates Windows sign-ins in a rolling 60-second window and shows exactly which records triggered an alert. Run the built-in case without Security log access, then inspect live processes on your own machine.

[Read the sample investigation](docs/HT-001.md) · [Run locally](#run-locally) · [Review the tests](tests/)

![Simulation overview with seven failures and one alert](docs/overview.webp)

## Try the case

1. Start in **Simulation**. Expect 30 sign-ins, four hosts, seven failures and one alert.
2. Click **Investigate**. Blackbox shows five failures and a success for `alex` on `vault-01` over 50 seconds.
3. Search for `vault-01`. The log lists the newest record first. The timeline keeps the evidence in chronological order.
4. Open **Pulse** and choose **Show processes**. Search by name, owner or ID. Click a column to sort. Process details are real even in Simulation. Hide them before sharing screenshots.

## Design decisions

| Component | Decision and tradeoff |
|---|---|
| [Sentinel](modules/sentinel.py) | Keep a queue per source, host, user, domain and logon type. Count failures up to 60 seconds old, including the boundary. Every success clears its queue. Attempts spread across sources can escape this rule. |
| [Blackbox](static/js/script.js) | Rebuild evidence from stored events. Filtering the table leaves the alert intact. Older alerts can disappear as records leave the analysis window. |
| [Pulse](modules/processes.py) | Pair each PID with its creation time to handle PID reuse. Estimate CPU as a share of total capacity from two samples. A new process shows “Sampling…” until a second reading. Process lists stay out of SQLite. |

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

## Verify the build

From the project root in PowerShell, run

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The [Windows test workflow](.github/workflows/tests.yml) runs the same suite on pushes to development and main and on pull requests into main. The tests cover the sample investigation, time boundaries, cached events, permission failures and PID reuse. Synthetic XML and mocked Windows reads leave live Security log access as a separate manual check.

## Deployment limits

This is a single-user lab. The API has no user authentication. Keep it on loopback. Process inspection is read-only and excludes command lines and environment variables. The process table reflects the current machine and cannot reconstruct historical process activity.

**Next investigation feature** · Save an alert with its supporting records so an analyst can reopen the case after the analysis window moves.
