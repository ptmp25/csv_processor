# CSV Processor API

Python backend to upload CSV files, run async operations with Celery + Redis, and fetch task results.

## Quick Start (Docker)

```bash
docker compose up --build
```

Then open **http://127.0.0.1:8000/health** in your browser to test the API.

---

## Tech Stack

- FastAPI
- Celery + Redis
- SQLAlchemy + SQLite
- JWT authentication
- Docker + Docker Compose
- Bruno API collection

## Features

- CSV upload API with validation
- Async operations:
  - `dedup`
  - `unique` (by column)
  - `filter` (column equals value)
- Task status endpoint (`PENDING`, `SUCCESS`, `FAILURE`)
- JWT-protected CSV endpoints
- Processed file output + preview data

## Project Structure

- `app/main.py` — FastAPI app entry
- `app/api/auth.py` — register/login APIs
- `app/api/csv.py` — upload/operation/status APIs
- `app/workers/celery_app.py` — Celery configuration
- `app/workers/task.py` — CSV processing task
- `uploads/` — uploaded CSVs
- `processed/` — processed CSV outputs
- `bruno/` — Bruno API requests and environment

## Prerequisites

Choose one of these approaches:

1. **Docker (recommended for full app)**
   - Docker Desktop
   - Docker Compose

2. **Local Python setup**
   - Python 3.11+
   - Redis server running on `localhost:6379`

---

## Run Entire App (Docker)

### Setup and Start

From project root:

```bash
# Build and start all services
docker compose up --build
```

This starts three services:

- **web** (FastAPI) — `http://127.0.0.1:8000`
- **redis** — broker for Celery
- **worker** (Celery) — async task processor

### Verify Services

```bash
# Check running containers
docker compose ps

# View logs from all services
docker compose logs -f

# View specific service logs
docker compose logs -f web      # FastAPI
docker compose logs -f worker   # Celery worker
docker compose logs -f redis    # Redis
```

### Test via Browser/Docs

- Open **http://127.0.0.1:8000/docs** (FastAPI Swagger UI)
- Or use Bruno collection: open `bruno/` folder in Bruno app. In `/bruno` have README about how to use too. 

### Common Docker Commands

```bash
# Restart all services
docker compose restart

# Rebuild only web image (after code changes)
docker compose up -d --build web

# Stop all services
docker compose stop

# Stop and remove all containers
docker compose down

# Remove all containers and volumes
docker compose down -v
```

### Environment Variables

Docker Compose automatically sets:

- `REDIS_URL=redis://redis:6379/0`
- `CELERY_BROKER_URL=redis://redis:6379/0`
- `CELERY_RESULT_BACKEND=redis://redis:6379/0`

---

## Run Entire App (Local Development)

### 1) Create and activate virtual environment

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2) Install dependencies

```powershell
pip install -r requirements.txt
```

Docker also installs dependencies from `requirements.txt` during image build.

### 3) Start Redis

If Redis is not installed locally, run it with Docker:

```powershell
docker run -d --name csv-redis -p 6379:6379 redis:7
```

### 4) Start FastAPI server

```powershell
uvicorn app.main:app --reload --port 8001
```

### 5) Start Celery worker (new terminal)

```powershell
celery -A app.workers.celery_app worker --loglevel=info
```

### 6) Open docs

- `http://127.0.0.1:8001/docs`

---

## Authentication + API Flow

1. `POST /api/register/` (form-data)
2. `POST /api/login/` (form-data) → get `access_token`
3. `POST /api/upload-csv` (multipart file, Bearer token)
4. `POST /api/perform-operation` (JSON + Bearer token)
5. `GET /api/task-status?task_id=<id>&n=50` (Bearer token)
6. `GET /api/processed/<file_id>_<uuid>.csv` (Bearer token)

### Operation payload examples

- `dedup`

```json
{
  "file_id": "<file_id>",
  "operation": "dedup"
}
```

- `unique`

```json
{
  "file_id": "<file_id>",
  "operation": "unique",
  "column": "email"
}
```

- `filter`

```json
{
  "file_id": "<file_id>",
  "operation": "filter",
  "column": "city",
  "value": "Dhaka"
}
```

---

## API Testing with Bruno

Bruno collection is already included in `bruno/`.

1. Open Bruno and load the `bruno` folder
2. Select environment: `local`
3. Run in order:
   - `Auth/Register`
   - `Auth/Login`
   - `CSV/Upload CSV`
   - one of `CSV/Perform Operation - *`
   - `CSV/Task Status`

See `bruno/README.md` for request details.

---

## Data and Storage Notes

- Database: SQLite file `test.db` in project root
- Uploaded files: `uploads/*.csv`
- Processed files: `processed/*.csv`

Create folders automatically if missing.

---

## Troubleshooting

- `401 Invalid token`: run login again and use returned Bearer token
- Task stays `PENDING`: make sure Celery worker is running and connected to Redis
- `Invalid file format`: upload a non-empty `.csv` file only
- Redis connection errors in local mode: ensure Redis is running on port `6379`
