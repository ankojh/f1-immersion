# F1 Immersion

Monorepo for the F1 immersion experience: a **React + Vite** frontend and a **FastAPI** backend backed by **Postgres**.

## Project layout

```
backend/     Python FastAPI API
frontend/    TypeScript React app (Vite)
docker-compose.yml   Postgres + API + frontend
```

## Quick start (Docker — recommended)

Requires [Docker](https://www.docker.com/) only.

Use the project start script (not bare `docker compose up`). It stops any existing stack, frees ports **5433**, **8000**, and **5173** if something else is bound to them, then starts everything:

```bash
./scripts/compose-up.sh --build
# or
make up
```

| Service  | URL |
|----------|-----|
| Frontend | http://localhost:5173 |
| Sessions | http://localhost:5173/sessions |
| API      | http://localhost:8000 |
| Sessions API | http://localhost:8000/api/sessions?year=2024 |
| API docs | http://localhost:8000/docs |
| Postgres | `localhost:5433` (host) → `postgres:5432` (inside Compose) |

Run detached: `./scripts/compose-up.sh --build -d` or `make up ARGS="-d"`  
Stop: `make down` or `docker compose down`

## Native dev (without Docker for app code)

Use this if you prefer running the API and frontend on the host. Postgres can still run in Docker.

### 1. Postgres

```bash
docker compose up -d postgres
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # optional; defaults work with docker compose postgres
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173 — proxies `/api` to http://localhost:8000.

## Health endpoint

`GET /api/health` returns:

```json
{
  "status": "ok",
  "service": "f1-immersion-api",
  "timestamp": "2026-05-26T12:00:00+00:00",
  "database": "connected"
}
```

`status` is `degraded` when Postgres is unreachable; `database` is `unavailable` in that case.

## Environment

| Variable | Default (native) | Docker Compose |
|----------|------------------|----------------|
| `DATABASE_URL` | `postgresql+psycopg://f1:f1@localhost:5433/f1_immersion` | `postgresql+psycopg://f1:f1@postgres:5432/f1_immersion` |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | same |
| `API_PROXY_TARGET` | `http://localhost:8000` (Vite) | `http://backend:8000` |

Copy `backend/.env.example` to `backend/.env` to override backend settings when running natively.

| `OPENF1_BASE_URL` | `https://api.openf1.org` | OpenF1 API base URL |
| `OPENF1_TIMEOUT_SECONDS` | `30` | Upstream HTTP timeout |

## OpenF1 integration

The backend proxies [OpenF1](https://openf1.org/docs/) using a **ports & adapters** layout:

```
domain/openf1/     Endpoint catalog, query model, resource enums
ports/             OpenF1ClientPort (outbound interface)
adapters/openf1/   OpenF1HttpAdapter (httpx → api.openf1.org)
services/          OpenF1Service (application API)
routers/openf1.py  HTTP routes under /api/openf1/*
```

**Catalog (telemetry vs snapshot):** `GET /api/openf1/catalog`

| Kind | Resources | How to use |
|------|-----------|------------|
| `telemetry` | `car_data`, `location` | Poll ~3–4 Hz; pass `since` or `date>` for incremental rows |
| `streaming` | `intervals`, `position`, `race_control` | Poll every few seconds with `since` / `date>` |
| `snapshot` | `drivers`, `sessions`, `session_result`, `starting_grid` | Fetch once per session or schedule |
| `event` | `laps` | Poll for new laps (lap_number / time filters) |

**Historical only (2023+):** free, no API key. Live/real-time OpenF1 is paid and not used here.

Car coordinates for a full session (all drivers, all x/y/z points):

```http
GET /api/openf1/sessions/{session_key}/locations?chunk_minutes=10
```

Returns `points_by_driver` keyed by `driver_number`, fetched via chunked `/v1/location` calls over the session time window.

Other passthrough routes: `/api/openf1/car-data`, `/api/openf1/drivers`, `/api/openf1/location`, …
