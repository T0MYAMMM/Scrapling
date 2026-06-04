# Development Roadmap

> **Phase 1 deliverable — Project Manager**

Milestones are vertical slices: each ends with something runnable.

## M0 — Foundations *(done in this delivery)*
- Repo layout under `playground/`, PRD, architecture, API contract, UI/UX spec.
- `docker-compose.yml`, `.env.example`, setup `README.md`.

## M1 — Backend core & HTTP fetching *(done)*
- Clean-architecture skeleton, settings, logging, typed exceptions.
- Pydantic v2 schemas for the whole contract.
- `ScraperEngine` port + Scrapling adapter (graceful import handling).
- `/health`, `/system/status`, `/fetchers`, `/fetch` (basic + async fetchers).
- Threadpool offload for sync fetchers (N1).

## M2 — Browser fetchers & parsing *(done)*
- `DynamicFetcher` / `StealthyFetcher` support with full option passthrough.
- `/parse` endpoint: CSS / XPath / text / regex / find_all / adaptive rules.
- Typed error mapping for timeouts, proxy fails, anti-bot blocks, bad selectors.

## M3 — Benchmarking & streaming *(done)*
- `/benchmark` endpoint with latency stats + comparison across fetchers.
- `/ws/fetch` WebSocket streaming progress + logs.

## M4 — Frontend *(done)*
- Reflex app: Dashboard, Request Builder, Parser Playground, Result View.
- `State` management, reusable components, loading states, error rendering.
- `Dockerfile.frontend`.

## M5 — DevOps & docs *(done)*
- `docker-compose.yml` wiring both services on one network.
- `Dockerfile.backend` with Playwright/Chromium deps for browser fetchers.
- End-to-end `README.md` (from-zero setup), `.env.example`.

## Future / backlog
- Persist task history (SQLite) and shareable result permalinks.
- Spiders-framework crawl runner page.
- Auth + multi-user, rate limiting, result export (HAR/JSON).
- CI: pytest + ruff + mypy gate for the playground package.
