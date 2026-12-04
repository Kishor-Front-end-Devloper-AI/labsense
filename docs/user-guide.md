# User guide

## First visit

The quick tour introduces the overview, evidence-based insights, and hypothetical simulator. Choose **Skip tour** to go directly to the application; use the help icon or Workspace settings to restart it.

## Read the overview

The dashboard summarizes machine status, open incidents, a resource trend, and recent signals. Status is a simple guide based on current utilization and is not a diagnosis. Look at the machine, signal, and source details before deciding what to do.

## Investigate a machine or incident

Open **Machines** and search or filter by status. A machine page includes recent CPU, memory, and disk readings, a time series, deviation flags, model context, and related service links. In **Incidents**, open a case to inspect evidence, possible explanations, unknowns, and suggested checks. These clues do not establish cause.

## Try the simulator

Choose a machine and a hypothetical action, then compare the baseline with alternatives. The pressure index uses illustrative guide levels shown on the page. It is an estimate based on stated assumptions and never changes the real computer.

## Record a maintenance outcome

Use the incident form or **Feedback** page to record an action, improvement, recommendation usefulness, and resolution status. Saving a `resolved` outcome updates the incident. Feedback is retained for review and does not retrain the model automatically.

## Connect data

Synthetic data is seeded on first start. On **Settings**, use the displayed command to start the optional local collector on a computer you administer, or choose a CSV file with the documented columns. Stop the agent with Ctrl+C. Each machine and sample displays its source.

## Export a report

Use **Export machine CSV** to download the current inventory. **Print / save as PDF** opens the browser print dialog for the report page; select the browser’s Save as PDF destination.
