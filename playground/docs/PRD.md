# Product Requirements Document — Scrapling Testing Playground

> **Phase 1 deliverable — Project Manager & System Architect**

## 1. Vision

The **Scrapling Testing Playground** is a self-hostable web application that lets
developers interactively test, benchmark, and document the behaviour of the
[`scrapling`](https://github.com/D4Vinci/Scrapling) library without writing a
throw-away Python script every time. It exposes every Scrapling fetcher and the
parsing engine behind a clean web UI, captures rich performance/anti-bot metrics,
and presents the raw + parsed results side by side.

The system is split into two containerised services that talk over a documented
HTTP/WebSocket contract:

| Service   | Tech                | Responsibility                                  |
|-----------|---------------------|-------------------------------------------------|
| `backend` | FastAPI (async)     | Wrap Scrapling, run fetch/parse/benchmark tasks |
| `frontend`| Reflex (pure Python)| UI, state management, calls the backend         |

## 2. Target users

- **Library users** evaluating whether Scrapling fits their scraping project.
- **Scraper developers** prototyping selectors and fetcher configs interactively.
- **QA / contributors** producing reproducible bug reports and regression cases.

## 3. Core features

### F1 — HTTP Request Simulation
Build a request against any of the four fetcher families and execute it:
- `basic`   → `Fetcher` (sync, curl_cffi)
- `async`   → `AsyncFetcher` (async, curl_cffi)
- `dynamic` → `DynamicFetcher` (Chromium / Playwright)
- `stealthy`→ `StealthyFetcher` (modified-Chromium, anti-bot)

Configurable: HTTP method, URL, query params, headers, cookies, request body
(form / JSON), proxy, TLS impersonation, timeout, redirects.

### F2 — Stealthy / Dynamic Fetching test bench
Toggle and observe Scrapling's browser-automation knobs:
`headless`, `network_idle`, `disable_resources`, `block_ads`, `block_webrtc`,
`solve_cloudflare`, `google_search`, `wait_selector` (+ state), `wait`,
`timeout`, `humanize`, `geoip`. Surface whether an anti-bot challenge was
detected/bypassed.

### F3 — Response Parsing & Logic Playground
Apply an ordered list of extraction rules to a fetched response (or pasted HTML):
- CSS selectors (`.css` / `.css_first`)
- XPath (`.xpath` / `.xpath_first`)
- Text / regex (`.re`, `.re_first`)
- Smart Element Tracking (`adaptive=True`, `auto_save`, `identifier`, `percentage`)
- `find_all` / `find` by tag + attributes

Each rule returns its matched value(s), match count, and timing.

### F4 — Performance Benchmarking
Run the same request N times across one or more fetchers and report:
min / max / mean / median / p95 latency, payload size, success rate, and a
comparison table. Mirrors the spirit of the repo's `benchmarks.py`.

### F5 — Response / Result View
Unified result panel: HTTP status + reason, final URL, redirect history,
response & request headers, cookies, payload size, elapsed time, anti-bot
status, raw HTML (syntax-highlighted), and the parsed extraction results.

### F6 — Dashboard
Worker/health status, live host CPU & memory, Scrapling version + which optional
extras (`fetchers`) are installed, and a rolling log of recent tasks.

## 4. Non-functional requirements

| # | Requirement                                                                 |
|---|-----------------------------------------------------------------------------|
|N1 | Heavy/blocking work (browser automation, curl_cffi) MUST NOT block the event loop — run in a worker pool / async. |
|N2 | All inbound & outbound payloads validated with **Pydantic v2**.            |
|N3 | Structured `logging` everywhere — never `print()`.                          |
|N4 | Every Scrapling failure (timeout, proxy fail, anti-bot block, bad selector) is caught and returned to the UI as a typed error, never a 500 stack trace. |
|N5 | Full **PEP 484** type hints across the Python codebase.                      |
|N6 | Stateless backend — a task is fully described by its request payload.       |
|N7 | One-command bring-up via `docker compose up`.                               |

## 5. Out of scope (v1)

- Persistent datastore / user accounts / auth.
- Scheduling & distributed crawling (the Scrapling spiders framework).
- Saving sessions server-side (the UI keeps history client-side in Reflex state).

## 6. Success metrics

- A user can fetch a URL with any fetcher and see parsed output in < 5 clicks.
- A benchmark across 2 fetchers × 5 runs renders a comparison table.
- Every documented error class renders a friendly, actionable message.
