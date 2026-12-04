# Deployment Guide — LabSense

## 1. Local Docker Compose (Recommended Full-Stack Container Execution)
Docker Compose builds and orchestrates PostgreSQL 16, the FastAPI backend (running Alembic migrations automatically on start), and an Nginx-served React production bundle. A root `.dockerignore` excludes virtualenvs (`**/.venv`, `**/.venv312`), `**/node_modules`, `**/__pycache__`, caches (`**/.pytest_cache`, `**/.ruff_cache`), local SQLite databases (`**/*.db`), `**/dist`, `.git`, and `.env` so container builds stay lean and isolated.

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

Stop or reset containers:
```bash
docker compose down        # stop containers (keeps Postgres volume)
docker compose down -v     # stop and wipe database volume
```

## 2. Database Migrations (PostgreSQL or SQLite)
`deploy/Dockerfile.backend` executes `alembic upgrade head` before starting Uvicorn. To run migrations manually against PostgreSQL or SQLite:
```bash
cd backend
alembic upgrade head
```

## 3. Cloud Deployment Blueprint (Render / Railway / Static + App Service)
A ready-to-use `deploy/render.yaml` blueprint is included for deploying:
1. Managed PostgreSQL database (`labsense-db`)
2. FastAPI Web Service (`labsense-backend`, running `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`)
3. Static Site (`labsense-frontend`, building `frontend/dist` with SPA `/* -> /index.html` rewrite)

### Required Environment Variables for Production
- `LABSENSE_ENV=production`
- `DATABASE_URL=postgresql+psycopg://<user>:<pass>@<host>:5432/<db>` (`postgres://` and `postgresql://` provider URLs are normalized automatically)
- `CORS_ORIGINS=https://<your-frontend-domain>`
- `REQUIRE_AUTH_IN_PRODUCTION=false` (or set `true` together with `LABSENSE_API_TOKEN=<strong-random-secret>` stored in your host secret manager)
- `VITE_API_BASE_URL=https://<your-backend-domain>` (set at frontend build time when frontend & backend are hosted on separate domains)

## 4. Production Verification Checklist
1. `GET /api/health` returns `{"status": "ok"}`.
2. Landing page `/` renders and primary CTA opens `/app/dashboard`.
3. Demo dataset populates on clean database startup.
4. Machine detail, Incident investigation, Simulator, and CSV/PDF report exports succeed.
