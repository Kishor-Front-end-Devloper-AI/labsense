# Deployment Guide — LabSense

## 1. Single-Container Docker Deployment (Recommended for Render + Neon Postgres)
The root [Dockerfile](Dockerfile) builds both the React + Vite frontend (`frontend/dist`) and the FastAPI backend into one unified production image served on port `${PORT:-8000}`. Because frontend and `/api/*` share the same origin, no separate frontend hosting or CORS setup is required.

### Render + Neon PostgreSQL Steps
1. Create a PostgreSQL database in Neon and copy its connection string (`postgresql://...?sslmode=require`).
2. In Render, create **New + → Web Service** connected to this repository:
   - **Runtime:** `Docker`
   - **Root Directory:** *(leave blank / `.`)*
   - **Dockerfile Path:** `./Dockerfile` *(do **not** point Dockerfile Path to `docker-compose.yml` or `deploy/render.yaml`)*
   - **Health Check Path:** `/api/health`
3. Add **Environment Variables** on Render:
   - `DATABASE_URL` = `<your-neon-connection-string>` (`postgresql://` and `postgres://` are normalized automatically to `postgresql+psycopg://`)
   - `LABSENSE_ENV` = `production`
   - `DEFAULT_DATA_MODE` = `demo`
   - `ENABLE_LOCAL_COLLECTION` = `false`
   - `REQUIRE_AUTH_IN_PRODUCTION` = `false` *(or set `true` with `LABSENSE_API_TOKEN` to lock write endpoints)*
4. Deploy. On startup, the container runs `alembic upgrade head`, seeds Demo Mode idempotently, and serves the full UI + API at your Render URL.

---

## 2. Multi-Container Docker Compose (Local or VPS)
Docker Compose builds PostgreSQL 16, FastAPI Backend (`deploy/Dockerfile.backend`), and Nginx Frontend (`deploy/Dockerfile.frontend` + `deploy/nginx.conf`). A root `.dockerignore` excludes virtualenvs (`**/.venv`, `**/.venv312`), `**/node_modules`, `**/__pycache__`, caches (`**/.pytest_cache`, `**/.ruff_cache`), local SQLite databases (`**/*.db`), `**/dist`, `.git`, and `.env`.

```bash
cd labsense
cp .env.example .env
docker compose up --build -d
```

Verify containers and endpoints:
- Check status: `docker compose ps`
- Landing & App: `http://localhost:3000`
- Backend Health: `http://localhost:8000/api/health`
- API Docs: `http://localhost:8000/docs`

---

## 3. Split Render Blueprint (Optional Alternative)
`deploy/render.yaml` is also available if you prefer separate Render Managed Postgres + Python Web Service + Static Site instead of Neon + single Docker container.

## 4. Production Verification Checklist
1. `GET /api/health` returns `{"status": "ok"}`.
2. Landing page `/` renders and primary CTA opens `/app/dashboard`.
3. Direct reload on `/app/dashboard` works (SPA fallback).
4. Machine detail, Incident investigation, Simulator, and CSV/PDF report exports succeed.
