# Scrapling Testing Playground

An interactive, self-hostable web app for testing, benchmarking, and documenting
the [`scrapling`](https://github.com/D4Vinci/Scrapling) library — built as two
containerised services:

| Service   | Tech                 | URL (default)            |
|-----------|----------------------|--------------------------|
| Backend   | FastAPI + Scrapling  | http://localhost:8000    |
| Frontend  | Reflex (pure Python) | http://localhost:3000    |

> Built across five engineering phases — see [`docs/`](./docs): PRD, architecture
> & API contract, roadmap, and the UI/UX spec.

## Features

- **Request Builder** — run any of the four fetchers (`basic`, `async`,
  `dynamic`, `stealthy`) with full control over method, headers, params, cookies,
  body, proxy, TLS impersonation, and browser/anti-bot options.
- **Parser Playground** — apply CSS / XPath / text / regex / `find_all` /
  adaptive *Smart Element Tracking* rules to any HTML.
- **Benchmark** — compare latency (min/mean/median/p95/max), payload size, and
  success rate across fetchers over N runs.
- **Dashboard** — worker health, Scrapling availability, live CPU/memory, and a
  catalog of available fetchers.
- **Graceful errors** — timeouts, proxy failures, anti-bot blocks, and bad
  selectors come back as clean, typed messages — never a stack trace.

## Architecture

```
Browser ──▶ Reflex frontend (:3000) ──▶ Reflex event backend (:8001→8000)
                                              │ httpx (server-side)
                                              ▼
                                   FastAPI backend (:8000)
                              api → usecases → interfaces ← infrastructure
                                              │
                                       Scrapling core
```

The FastAPI backend follows **Clean Architecture** (domain / schemas / interfaces
/ usecases / infrastructure / api). Scrapling is imported only in the
infrastructure layer; synchronous fetchers are offloaded to a worker thread so
the event loop never blocks. See [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
for the full API contract.

## Quick start (Docker — recommended)

Requirements: Docker + Docker Compose.

```bash
cd playground
cp .env.example .env          # optional — sensible defaults work out of the box
docker compose up --build
```

Then open:

- **UI:**            http://localhost:3000
- **API docs:**      http://localhost:8000/docs

The first build is slow: the backend image installs Chromium + Playwright system
dependencies so the `dynamic` and `stealthy` fetchers work. Subsequent builds are
cached.

## Local development (without Docker)

Two terminals, Python 3.10+.

**Backend**
```bash
cd playground/backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Provision browsers for the dynamic/stealthy fetchers (optional):
scrapling install
uvicorn app.main:app --reload --port 8000
```

**Frontend**
```bash
cd playground/frontend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export BACKEND_URL=http://localhost:8000   # how the UI reaches FastAPI
export API_URL=http://localhost:8000       # browser → Reflex backend (local)
reflex run
```

> In local dev the Reflex backend uses its default port 8000, which collides with
> FastAPI. Either run FastAPI on a different port (`--port 8002` and set
> `BACKEND_URL` accordingly) or run the stack via Docker, where the two `:8000`
> backends live in separate containers.

## Configuration

All settings have safe defaults. See [`.env.example`](./.env.example):

| Variable                        | Service  | Purpose                                   |
|---------------------------------|----------|-------------------------------------------|
| `PLAYGROUND_LOG_LEVEL`          | backend  | Log verbosity                             |
| `PLAYGROUND_MAX_BENCHMARK_RUNS` | backend  | Benchmark fan-out ceiling                 |
| `PLAYGROUND_DEFAULT_PROXY`      | backend  | Fallback proxy for fetches without one    |
| `BACKEND_URL`                   | frontend | Server-side URL of the FastAPI backend    |
| `API_URL`                       | frontend | Browser-facing URL of the Reflex backend  |

## API reference

| Method | Path                 | Purpose                                  |
|--------|----------------------|------------------------------------------|
| GET    | `/api/health`        | Liveness                                 |
| GET    | `/api/system/status` | Worker status, Scrapling info, CPU/mem   |
| GET    | `/api/fetchers`      | Fetcher catalog + option metadata        |
| POST   | `/api/fetch`         | Run one fetch (+ inline extraction)      |
| POST   | `/api/parse`         | Apply extraction rules to pasted HTML    |
| POST   | `/api/benchmark`     | N runs × M fetchers comparison           |
| WS     | `/api/ws/fetch`      | Streamed fetch progress + result         |

Interactive docs (Swagger) live at `/docs`.

## Tests

```bash
cd playground/backend
pip install -e ".[dev]"
pytest            # parsing + schema tests (no network/browser needed)
```

## Project layout

```
playground/
├── docs/                 PRD, ARCHITECTURE, ROADMAP, UI_UX
├── backend/              FastAPI service (Clean Architecture)
│   ├── app/{core,domain,schemas,interfaces,infrastructure,usecases,api}
│   ├── tests/
│   ├── pyproject.toml · requirements.txt
│   └── Dockerfile.backend
├── frontend/             Reflex service
│   ├── scrapling_playground/{state,components,pages}
│   ├── rxconfig.py · requirements.txt
│   └── Dockerfile.frontend
├── docker-compose.yml
├── .env.example
└── README.md
```

## Notes & limitations

- The playground performs **live outbound requests** to whatever URL you enter —
  run it only in environments where that is acceptable, and prefer the
  `PLAYGROUND_DEFAULT_PROXY` setting if you need egress control.
- v1 is stateless: request history lives client-side in the Reflex UI. Persistence,
  auth, and a spiders/crawl runner are on the [roadmap](./docs/ROADMAP.md).
