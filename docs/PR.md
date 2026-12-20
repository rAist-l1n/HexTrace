# Add persistent sign-in monitoring and a live dashboard

Proposed branch feature/v0.2 into main. The baseline combines the v0.1 source and documentation archives.

Review the new SQLite retention behavior and Windows PowerShell reader first. The UI defaults to simulation and shows real system usage in both modes.

- Run the six automated tests.
- In Simulation verify 30 events, seven failures and one six-record investigation.
- On Windows compare Live results with Event Viewer. Refresh twice and check for duplicates. Confirm that switching back restores 30 simulated records.
- For rollback, stop the server and restore the prior source. The local database remains until removed.
