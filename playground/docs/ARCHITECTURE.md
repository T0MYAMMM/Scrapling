# Low-Level Architecture & API Contract

> **Phase 1 deliverable — System Architect**

## 1. System topology

```
┌──────────────────────────┐         HTTP / WebSocket          ┌──────────────────────────┐
│   frontend  (Reflex)      │  ───────────────────────────────▶ │   backend  (FastAPI)      │
│   :3000  UI + WS state    │ ◀───────────────────────────────  │   :8000  REST + WS        │
│                           │      JSON (Pydantic schemas)       │                           │
│  components / state /     │                                    │  api → usecases →         │
│  pages                    │                                    │  interfaces → infra       │
└──────────────────────────┘                                    │            │              │
                                                                 │            ▼              │
                                                                 │   ┌──────────────────┐    │
                                                                 │   │  scrapling core  │    │
                                                                 │   │ Fetcher/Dynamic/ │    │
                                                                 │   │ Stealthy/Parser  │    │
                                                                 │   └──────────────────┘    │
                                                                 └──────────────────────────┘
```

Both services run in the same Docker Compose network (`playground-net`). The
frontend reaches the backend through the service DNS name `backend:8000`.

## 2. Clean Architecture layers (backend)

```
backend/app/
├── core/              # Cross-cutting: settings, logging, exceptions
│   ├── config.py      #   pydantic-settings Settings
│   ├── logging.py     #   structured logger factory
│   └── exceptions.py  #   PlaygroundError hierarchy (typed errors → UI)
├── domain/            # Enterprise rules: pure entities & enums, no I/O
│   └── entities.py    #   FetcherType, ExtractionKind, dataclasses
├── schemas/           # Pydantic v2 DTOs (the API contract surface)
│   ├── fetch.py
│   ├── parse.py
│   ├── benchmark.py
│   └── system.py
├── interfaces/        # Abstract ports (Protocols / ABCs)
│   └── scraper.py     #   ScraperEngine port
├── infrastructure/    # Adapters that fulfil the ports — talk to Scrapling/OS
│   ├── scrapling_engine.py   # ScraperEngine impl wrapping Scrapling
│   ├── parsing.py            # apply extraction rules to a Selector/Response
│   └── system_monitor.py     # psutil-based host metrics
├── usecases/          # Application logic, orchestration, threadpool offload
│   ├── run_fetch.py
│   ├── run_parse.py
│   ├── run_benchmark.py
│   └── get_system_status.py
└── api/               # Delivery layer: FastAPI routers + DI wiring
    ├── deps.py
    └── routes/
        ├── fetch.py
        ├── parse.py
        ├── benchmark.py
        ├── system.py
        └── ws.py      # WebSocket streaming
```

**Dependency rule:** `api → usecases → interfaces ← infrastructure`, and
everything may depend on `domain`/`schemas`/`core`. Inner layers never import
outer layers. Scrapling is imported **only** inside `infrastructure`.

## 3. Concurrency model (N1)

- `Fetcher` / `DynamicFetcher` / `StealthyFetcher` are **synchronous** and CPU/IO
  heavy. They are offloaded with `anyio.to_thread.run_sync` so the FastAPI event
  loop stays responsive.
- `AsyncFetcher` and the `*Session.async_fetch` variants are awaited directly.
- Benchmarks fan out with a bounded `anyio` task group / semaphore.
- The engine is wrapped behind the `ScraperEngine` port so the threadpool detail
  lives in one place.

## 4. API contract

Base URL: `/api`. All bodies are JSON validated by Pydantic v2.

| Method | Path                  | Body            | Returns            | Purpose                         |
|--------|-----------------------|-----------------|--------------------|---------------------------------|
| GET    | `/api/health`         | —               | `HealthResponse`   | liveness                        |
| GET    | `/api/system/status`  | —               | `SystemStatus`     | version, extras, CPU/mem, worker|
| GET    | `/api/fetchers`       | —               | `FetcherCatalog`   | available fetchers + option meta|
| POST   | `/api/fetch`          | `FetchRequest`  | `FetchResult`      | run one fetch (+ inline parse)  |
| POST   | `/api/parse`          | `ParseRequest`  | `ParseResult`      | parse pasted HTML / prior result|
| POST   | `/api/benchmark`      | `BenchmarkRequest` | `BenchmarkResult`| N runs × M fetchers comparison  |
| WS     | `/api/ws/fetch`       | `FetchRequest`* | `WsEvent` stream   | progress + final result         |

`*` The WebSocket receives a `FetchRequest` JSON frame and streams back
`WsEvent` frames: `{"event": "log"|"progress"|"result"|"error", "data": ...}`.

### 4.1 Error envelope (N4)

Every handled failure returns HTTP 200 with `success=false` and a typed error so
the UI can render it cleanly (the UI never has to parse stack traces):

```json
{
  "success": false,
  "error": {
    "kind": "anti_bot_block | timeout | proxy_error | connection_error |
             invalid_selector | invalid_request | engine_unavailable | unknown",
    "message": "human readable, safe to display",
    "detail": "optional extra context"
  }
}
```

Truly unexpected errors map to FastAPI's exception handler → same envelope with
`kind="unknown"`.

## 5. Communication schema (FastAPI ⇄ Reflex)

- Reflex `State` event handlers call the backend with `httpx.AsyncClient`.
- The backend base URL is injected via the `BACKEND_URL` env var
  (`http://backend:8000` in compose, `http://localhost:8000` in local dev).
- Long fetches use the WebSocket route so the UI can show live log lines and a
  spinner; short calls use plain POST.
- The Pydantic schemas in `backend/app/schemas` are the single source of truth;
  the frontend mirrors the relevant field names in its `State` typed vars.

## 6. Directory map (repository root)

```
playground/
├── docs/                # PRD, ARCHITECTURE, ROADMAP, UI_UX  (Phase 1 & 2)
├── backend/             # FastAPI service                    (Phase 3)
│   ├── app/ ...
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile.backend
├── frontend/            # Reflex service                     (Phase 4)
│   ├── scrapling_playground/
│   ├── rxconfig.py
│   ├── requirements.txt
│   └── Dockerfile.frontend
├── docker-compose.yml   # orchestration                      (Phase 5)
├── .env.example
└── README.md
```
