# LabSense

LabSense is a staff workspace for monitoring computers that an administrator registers. A fresh workspace starts with **zero devices**. It does not scan the college network or install software by itself.

## Staff access

- The first administrator is created once using the private `LABSENSE_BOOTSTRAP_TOKEN` setting.
- Administrators can create 72-hour, single-use staff invitations from **Staff access**.
- Staff accounts are individual. Staff can review the registered lab; administrators can add or revoke devices and manage invitations.
- Each computer receives its own random collector token. The token is shown once and can be revoked by removing that device.
- Passwords use scrypt hashes. Session tokens are random, expire after 12 hours, and are stored hashed in SQLite.

## What a collector sends

The optional collector reads aggregate CPU, memory, disk, network byte counters, uptime, disk activity, operating-system version, and its configured device name. It does not read documents, passwords, browser activity, accounts, or process contents. Snapshots are sent to the API over HTTPS when hosted. Use it only on computers the college authorizes you to monitor.

## Run locally

Requirements: Python 3.11+ and Node.js 20+.

In PowerShell, start the API with a fresh private bootstrap code:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
$env:LABSENSE_BOOTSTRAP_TOKEN = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:LABSENSE_DEMO = "false"
uvicorn backend.app.main:app --reload
```

In a second PowerShell window:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. The first page asks you to create the administrator account. The API health endpoint is http://localhost:8000/api/health. Local data is stored in `data/labsense.db`.

## Add a computer

1. Sign in as an administrator and open **Device inventory → Add a device**.
2. Enter its name and room. Copy the one-time device token from the confirmation screen.
3. On that computer, clone this repository and open PowerShell in the project folder:

   ```powershell
   python -m pip install -r backend\agent-requirements.txt
   python -m backend.app.agent --api "https://YOUR-API-URL" --name "Lab PC 01" --room "Computer Lab A" --interval 60
   ```

4. Paste the token when the collector prompts for it. The device appears as offline until its first snapshot arrives. Stop the collector with Ctrl+C.

The collector can also read `LABSENSE_AGENT_TOKEN` from its environment for unattended operation. Keep that value private. If a token is lost, revoke the device and register it again.

## Deploy for staff

The backend and frontend are separate services in a hosted setup:

- Build the backend from the repository-root `Dockerfile`.
- Build the static frontend from `frontend` with `npm ci && npm run build`; publish `dist`.
- Set frontend `VITE_API_URL` to the backend's HTTPS base URL.
- Set backend `LABSENSE_CORS_ORIGINS` to the exact HTTPS frontend origin, and set a private random `LABSENSE_BOOTSTRAP_TOKEN` in the hosting provider's secret settings.
- Attach persistent storage at `/data`; the container stores SQLite at `/data/labsense.db`.
- Configure the backend health check as `/api/health` and run one API instance with SQLite.

Do not use the local sample database or expose the API without staff sign-in and per-device tokens. A persistent database disk is required to keep telemetry through restarts and redeploys. This SQLite build is intended for a single API instance; moving to multiple instances or managed PostgreSQL requires a database migration first. See [deployment notes](docs/deployment.md).

## Important limits

- The resource-event model is trained on synthetic data and has not been validated against real college-lab incidents. Treat its estimates as prompts for staff review, not diagnoses.
- LabSense never changes computers or applies what-if results.
- Automatic telemetry deletion is not implemented yet. Set a retention policy with college IT before collecting real data.
- Network latency is not actively measured by the collector.

## Project guides

- [Architecture](docs/architecture.md)
- [API and data](docs/data-api.md)
- [Deployment](docs/deployment.md)
- [Privacy and collection](docs/user-guide.md)
- [Model limits](docs/model-evaluation.md)
