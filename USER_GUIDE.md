# User Guide — LabSense

## Getting Started in Demo Mode
1. Visit `/` and click **Explore LabSense** to enter `/app/dashboard`.
2. Inspect the **Fleet Condition Snapshot** and **Estimated Risk Spectrum** to identify machines needing attention (`ws-201-04`, `gpu-201-02`, `ws-201-06`).
3. Open **Incidents** (`/app/incidents`) and click an incident to examine:
   - **Observed Symptoms** (direct measurements)
   - **ML & Correlation Evidence** (Isolation Forest drivers)
   - **Possible Explanations** (supporting vs. contradicting evidence + missing info)
4. Click **Test This Intervention in Simulator** to preview hypothetical RAM upgrades, workload reduction, or disk cleanup on `/app/simulator`.
5. After applying real maintenance, open **Feedback** (`/app/feedback`) to record whether the suggestion worked and promote verified cases.

## Switching to Opt-In Local Monitoring
1. Navigate to **Settings** (`/app/settings`).
2. Select **Local Monitoring Mode (Opt-In psutil)**.
3. Check **Local Host Collection (Strict Opt-In)**, click **Save Configuration**, and click **Capture Snapshot Now** (or let the polling interval collect automatically).

## Importing Your Own CSV Dataset
1. On **Settings** (`/app/settings`), click **Download Template CSV** to inspect the expected schema (`machine_id, timestamp, cpu_pct, memory_pct, disk_pct` plus optional columns).
2. Upload your `.csv` file (<= 5 MB). LabSense automatically validates, cleans, runs Isolation Forest, generates incidents, and switches to **CSV Import Mode**.

## Exporting Reports
Visit **Reports** (`/app/reports`), click **Generate Lab Report**, and export as **CSV**, **PDF**, **JSON**, or **Print View**.
