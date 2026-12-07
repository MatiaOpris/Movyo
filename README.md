# Movyo — Full-Stack Movie Catalog Web Application

Movyo is a full-stack movie catalog web application built by extending the existing layered-architecture Python backend with a **FastAPI** REST API, **MongoDB (PyMongo)** persistence, and a **Next.js (App Router)** frontend.

Anyone visiting the site can browse, search, filter, sort, view details, create, edit, and delete movies.

---

## Technology Stack

- **Frontend (`frontend/`)**: Next.js (App Router), React, TypeScript, Tailwind CSS
- **Backend (`src/`)**: Python 3.11+, FastAPI, Pydantic, Uvicorn
- **Database**: MongoDB via official `pymongo` driver (with in-memory fallback for local dev without MongoDB)
- **Testing & Security**: `pytest`, `unittest`, `httpx` (`TestClient`), Vitest, React Testing Library, `bandit`, `pip-audit`, `npm audit`

---

## Architecture & Existing Backend Preservation

```
Next.js Frontend (frontend/)  ──REST JSON──▶  FastAPI Layer (src/api/)
                                                    │
                                                    ▼
                                       MovieRentalService (src/services/)
                                                    │
                                                    ▼
                                       MovieMongoRepository / AbstractRepository (src/repository/)
                                                    │
                                                    ▼
                                                MongoDB
```

- **Next.js is strictly the frontend**: no Next.js API routes, no direct database access, and no business logic in Next.js.
- **Preserved Python core**:
  - `src/domain/` (`Movie`, `Client`, `Rental`, `exceptions.py`) — **unchanged**.
  - `src/services/undo_redo_service.py`, `src/ui/console_ui.py`, `main.py` — **unchanged**.
  - `src/repository/base.py`, `movie_repository.py`, `client_repository.py`, `rental_repository.py` — **unchanged**.
- **Minimal localized backend additions/modifications**:
  - `src/repository/mongo_repository.py` (new): `MovieMongoRepository(AbstractRepository[Movie])` using PyMongo, indexes on `movie_id` (unique), `title`, `genre`, and stripping internal `_id` (`ObjectId`).
  - `src/api/` (new): thin HTTP adapter (`app.py`, `schemas.py`, `dependencies.py`, `security.py`, `routes/movies.py`) delegating directly to `MovieRentalService`.
  - `src/services/movie_rental_service.py` (modified): added `list_movies_paginated(...)` and `get_next_movie_id()` delegation methods; all existing methods remain untouched.
  - `src/config.py` & `src/repository/__init__.py` (modified): added `mongodb` backend support and `seed_movies_if_empty()`.

---

## Environment Variables

### Backend (`.env` at repository root, see `.env.example`)
| Variable | Default | Description |
|---|---|---|
| `MONGODB_URI` | *(empty -> in-memory fallback)* | MongoDB / MongoDB Atlas connection string |
| `MONGODB_DB_NAME` | `movyo` | MongoDB database name |
| `ALLOWED_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Explicit comma-separated CORS & Origin allowlist |
| `ENFORCE_ORIGIN_CHECK` | `false` | Set `true` in production to require `Origin`/`Referer` on writes |
| `RATE_LIMIT_REQUESTS` | `120` | Max requests per IP per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Sliding window duration in seconds |
| `MAX_REQUEST_BODY_BYTES` | `65536` | Max JSON request body size (bytes) |
| `SEED_SAMPLE_MOVIES` | `true` | Seed 10 initial movies if catalog is empty |

### Frontend (`frontend/.env.local`, see `frontend/.env.example`)
| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the FastAPI backend |

---

## MongoDB Setup

1. Create a free cluster in **MongoDB Atlas** (or run `docker compose up mongodb -d` locally).
2. Create a database user with **least-privilege** `readWrite` access on the `movyo` database only.
3. Copy the connection string into `MONGODB_URI` in `.env`.
4. Indexes (`movie_id` unique, `title`, `genre`) and initial sample movies are created automatically on FastAPI startup.

---

## Running Locally

### 1. Backend (FastAPI)
```bash
python3 -m pip install -r requirements.txt
cp .env.example .env
uvicorn src.api.app:app --reload --port 8000
```
- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

### 2. Frontend (Next.js)
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
Open `http://localhost:3000`.

### 3. Production Build (Frontend)
```bash
cd frontend
npm run build
npm run start
```

---

## REST API Endpoints

| Method | Endpoint | Purpose | Status Codes |
|---|---|---|---|
| `GET` | `/api/movies` | Paginated list (`q`, `genre`, `sort_by`, `sort_order`, `page`, `page_size`) | `200`, `422`, `429` |
| `GET` | `/api/movies/{movie_id}` | Retrieve single movie | `200`, `404`, `422` |
| `POST` | `/api/movies` | Create movie | `201`, `400`, `422`, `429` |
| `PATCH` | `/api/movies/{movie_id}` | Update movie | `200`, `400`, `404`, `422`, `429` |
| `DELETE` | `/api/movies/{movie_id}` | Delete movie | `204`, `404`, `422`, `429` |
| `GET` | `/api/health` | Service & backend health check | `200` |

---

## Running Tests

```bash
# Backend unit, API, MongoDB repository, and security tests
python3 -m pytest -v

# Frontend component & integration tests
cd frontend && npm test
```

---

## Security Implementation & Known Limitations

- **XSS**: React escapes all rendered text automatically; `dangerouslySetInnerHTML` is never used; `next.config.ts` sets a strict `Content-Security-Policy` (`object-src 'none'`, `frame-ancestors 'none'`).
- **CSRF / Origin**: JSON-only API (`Content-Type: application/json` enforced), explicit `ALLOWED_ORIGINS` CORS (no `*`), `Origin`/`Referer` validation on `POST`/`PATCH`/`DELETE`.
- **NoSQL Injection**: Queries are constructed exclusively from validated Pydantic primitives; regex filters use `re.escape()`; raw user dicts and `$where`/`$ne` operators are never passed to PyMongo.
- **Abuse & Resource Limits**: Sliding-window per-IP rate limiting (`429`), `64 KB` body size cap, strict field length bounds, and pagination limits (`page_size <= 50`).
- **Transport (MITM)**: Local dev uses HTTP; production requires HTTPS/TLS termination at the hosting/reverse proxy layer with HTTP→HTTPS redirect and HSTS (`Strict-Transport-Security` enabled in production Next.js config).
- **Known Limitation (Public CRUD)**: Because authentication is intentionally omitted, anyone can create, edit, or delete movies. Rate limiting and Origin checks mitigate automated abuse, but cannot prevent intentional edits by human visitors.

---

## Deployment

- **Database**: MongoDB Atlas (`MONGODB_URI` with TLS `mongodb+srv://...`).
- **Backend (Render / Railway / Fly.io)**:
  - Build: `pip install -r requirements.txt`
  - Start: `uvicorn src.api.app:app --host 0.0.0.0 --port $PORT`
  - Env: `MONGODB_URI`, `MONGODB_DB_NAME=movyo`, `ALLOWED_ORIGINS=https://your-app.vercel.app`, `ENFORCE_ORIGIN_CHECK=true`.
- **Frontend (Vercel)**:
  - Root Directory: `frontend`
  - Env: `NEXT_PUBLIC_API_URL=https://your-backend.onrender.com`
