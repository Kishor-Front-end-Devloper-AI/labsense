# Deploy LabSense for college staff

This release uses a public frontend and API. The API requires staff sign-in and device enrollment tokens, and pauses sign-in for 15 minutes after eight unsuccessful attempts on an account. A new hosted workspace starts with zero devices and demo data disabled.

## Before deployment

- Use the college IT team's Render workspace or an account managed by an authorized adult. Do not use a personal account or payment method without its account holder's approval.
- The included Render Blueprint creates a paid API service because Render does not attach persistent disks to free web services. The disk stores staff accounts, enrolled devices, and telemetry across restarts.
- This build uses SQLite on one API instance. Do not increase the API instance count or remove its disk. For multiple API instances, migrate to managed PostgreSQL first.
- Confirm college authorization for collecting aggregate CPU, memory, disk, network byte counters, uptime, and OS version from selected computers. Choose a retention policy with college IT; automatic deletion is not implemented yet.

## Deploy from GitHub with Render Blueprint

1. Push the project to the GitHub `main` branch.
2. Sign in to Render using the college/authorized account, choose **New → Blueprint**, and connect `Kishor-Front-end-Devloper-AI/labsense` (or the college's approved fork).
3. Render reads the root `render.yaml`. Review the API service and persistent disk plan before applying it. Confirm paid resources with the account holder.
4. Apply the Blueprint. Render builds the API and frontend, connects the frontend to the API URL, and sets CORS to the frontend origin. No external AI API key is required.
5. In the API service's **Environment** page, privately reveal `LABSENSE_BOOTSTRAP_TOKEN`. Open the frontend URL and create the first administrator with that token. This bootstrap token is only for one-time first setup; store it securely.
6. Sign in as administrator. Under **Staff access**, create single-use invitations for staff and share each link through an approved private channel. The app does not send invitation email automatically.
7. Under **Device inventory**, register only college-authorized computers. Copy each device token once, install the collector on that computer, and start it with the API URL. Its status changes from offline after its first snapshot arrives.

## Install the collector on a registered device

From the repository folder on each authorized computer, run:

```powershell
python -m pip install -r backend\agent-requirements.txt
python -m backend.app.agent --api "https://YOUR-API-URL" --name "Lab PC 01" --room "Computer Lab A" --interval 60
```

Paste the one-time device token when prompted. The collector reads aggregate operating-system metrics only. It does not read documents, passwords, browsing history, accounts, or process contents. Stop it with Ctrl+C. Use it only on devices approved by the college.

## Verify the deployment

- `https://YOUR-API-URL/api/health` reports healthy.
- The frontend opens at its Render URL and presents first-admin setup, then login.
- The new workspace shows zero devices until an administrator adds one.
- A newly registered device first appears offline, then reports its latest aggregate snapshot after its collector runs.
- Refreshing an app route returns the app instead of a 404.
- Render shows the API's persistent disk mounted at `/data` and exactly one API instance.

## Backups, limits, and API needs

LabSense includes the API it needs; it does not require an external AI API key. Keep the bootstrap and device tokens private. Arrange backups and account reviews with college IT before relying on this for operations.

The model uses synthetic training data and has not been validated against real college-lab incidents; its findings are review prompts, not diagnoses. Network latency is not actively probed. The settings page records an intended retention period, but automatic deletion is not implemented. Do not use this release as the college's sole security or availability monitoring system.

For local Docker Compose deployment, follow the project README. Render preserves only files under a disk's mount path; deleting the disk deletes the saved SQLite database.
