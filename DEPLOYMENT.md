# Deployment Guide — LabSense

## 1. Local Docker Compose (Recommended Full-Stack Container Execution)
Docker Compose launches PostgreSQL 16, FastAPI Backend, and Nginx-served React Production Build:
```bash
cp .env.example .env
docker compose up --build -d
```
Verify:
- Landing & App: `http://localhost:3000`
- Backend Health: `http://localhost:8000/api/health`

## 2. Database Migrations (PostgreSQL or SQLite)
Before running a fresh PostgreSQL instance in production:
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
- `DATABASE_URL=postgresql+psycopg://<user>:<pass>@<host>:5432/<db>`
- `CORS_ORIGINS=https://<your-frontend-domain>`
- `LABSENSE_API_TOKEN=<strong-random-secret>` (stored in hosting secret manager; never committed)
- `VITE_API_BASE_URL=https://<your-backend-domain>` (set at frontend build time)

## 4. Production Verification Checklist
1. `GET /api/health` returns `{"status": "ok"}`.
2. Landing page `/` renders and primary CTA opens `/app/dashboard`.
3. Demo dataset populates on clean database startup.
4. Machine detail, Incident investigation, Simulator, and CSV/PDF report exports succeed.
