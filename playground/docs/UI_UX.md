# UI/UX Design — Reflex Frontend

> **Phase 2 deliverable — UI/UX Designer**

## 1. Design language

- **Framework:** Reflex (pure Python → React under the hood).
- **Theme:** dark, developer-tool aesthetic; accent colour `iris`; radius `large`.
- **Layout:** persistent left sidebar (navigation + worker status) + main content.
- **Typography:** monospace for URLs / code / results, sans for chrome.

## 2. Navigation / page map

```
Sidebar
 ├─ ◆ Dashboard          (/)
 ├─ ◆ Request Builder    (/builder)
 ├─ ◆ Parser Playground  (/parser)
 └─ ◆ Benchmark          (/benchmark)
 + footer: Scrapling vX.Y.Z · worker ●online
```

## 3. Wireframes (text)

### 3.1 Dashboard `/`
```
┌───────────────────────────────────────────────────────────────────────────┐
│  Scrapling Testing Playground                                  ● Worker OK  │
├───────────────────────────────────────────────────────────────────────────┤
│  ┌── Worker ─────────┐ ┌── CPU ──────────┐ ┌── Memory ───────┐             │
│  │ status: online    │ │  [▓▓▓▓░░░] 41%   │ │ [▓▓▓▓▓░] 63%    │             │
│  │ scrapling 0.4.8   │ │  4 cores         │ │ 6.2 / 16 GB     │             │
│  │ fetchers: ✓ ✓ ✓ ✓ │ └─────────────────┘ └─────────────────┘             │
│  └───────────────────┘                                                      │
│  ┌── Available fetchers ───────────────────────────────────────────────┐   │
│  │ basic    curl_cffi          GET/POST/PUT/DELETE        ● ready       │   │
│  │ async    curl_cffi async    GET/POST/PUT/DELETE        ● ready       │   │
│  │ dynamic  Chromium           browser automation         ● ready       │   │
│  │ stealthy modified-Chromium  anti-bot bypass            ● ready       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│  ┌── Recent tasks (client history) ───────────────────────────────────┐    │
│  │ 200  GET  https://example.com   stealthy  812ms  14.2KB             │    │
│  └────────────────────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Request Builder `/builder`
```
┌── Request ────────────────────────────────┐ ┌── Result ───────────────────┐
│ Fetcher  [ basic | async | dynamic | …  ▾]│ │ 200 OK   final: …/  812ms   │
│ Method   [GET ▾]   URL [https://……      ] │ │ size 14.2KB  anti-bot: pass │
│ ── Tabs: Headers | Params | Body | Cookies│ │ ── Tabs: Parsed | HTML |    │
│   key            value           [+ add]  │ │     Headers | Cookies | Hist│
│   User-Agent     Mozilla/5.0…    [x]      │ │ ┌─────────────────────────┐ │
│ ── Proxy  [http://user:pass@host:port  ]  │ │ │ {parsed json / raw html}│ │
│ ── Browser options (dynamic/stealthy) ──  │ │ └─────────────────────────┘ │
│   ☑ headless     ☑ network_idle           │ └─────────────────────────────┘
│   ☐ solve_cloudflare  ☐ block_ads         │
│   wait_selector [ #content        ] state │
│   timeout(ms) [30000]  wait(ms) [0]       │
│ ── Extraction rules (optional inline) ──  │
│   name  kind[css▾]  query        first☑   │
│   title  css  h1::text            ☑  [x]  │
│                            [ + add rule ] │
│                        [  ▶ Send request ]│
└───────────────────────────────────────────┘
```

### 3.3 Parser Playground `/parser`
```
┌── Source HTML ─────────────────────┐ ┌── Extraction rules ───────────────┐
│ ( paste HTML  OR  use last result )│ │ name kind[css|xpath|text|regex|   │
│ [ <html> ……………………………… ]            │ │      find_all] query  attr first  │
│                                    │ │ price css .price::text   ☑        │
│ ☐ adaptive (smart tracking)        │ │ links css a@href   first☐         │
│ identifier […]  percentage [40]    │ │              [ + add ] [ ▶ Parse ]│
└────────────────────────────────────┘ └───────────────────────────────────┘
┌── Results ───────────────────────────────────────────────────────────────┐
│ price → ["$19.99"]            1 match    0.4ms                            │
│ links → ["/a","/b","/c"]      3 matches  0.9ms                            │
└──────────────────────────────────────────────────────────────────────────┘
```

### 3.4 Benchmark `/benchmark`
```
┌── Config ──────────────────────────────────────────────────────────────┐
│ URL [https://……]   runs [5]   fetchers ☑basic ☑async ☑dynamic ☐stealthy│
│                                                        [ ▶ Run benchmark]│
├── Results ──────────────────────────────────────────────────────────────┤
│ fetcher   runs  ok   mean    median   p95    min    max   avg-size       │
│ basic      5    5/5   120ms   118ms   140ms  101ms  150ms  14.1KB        │
│ async      5    5/5   115ms   110ms   139ms   99ms  148ms  14.1KB        │
│ dynamic    5    5/5   840ms   820ms   980ms  780ms  990ms  61.0KB        │
└──────────────────────────────────────────────────────────────────────────┘
```

## 4. Reflex component inventory (reusable)

| Component (`components/…`)      | Purpose                                            |
|---------------------------------|----------------------------------------------------|
| `layout.page_shell(...)`        | Sidebar + header + content slot                    |
| `layout.sidebar()`              | Nav links + worker status footer                   |
| `widgets.stat_card(...)`        | Labelled metric card (dashboard)                   |
| `widgets.metric_bar(...)`       | Progress bar for CPU/memory                         |
| `widgets.status_badge(...)`     | Coloured pill (status code, anti-bot, worker)      |
| `widgets.kv_editor(...)`        | Add/remove key-value rows (headers, params, …)     |
| `widgets.rule_editor(...)`      | Add/remove extraction-rule rows                    |
| `widgets.code_block(...)`       | Mono panel for HTML/JSON results                   |
| `widgets.error_panel(...)`      | Typed-error renderer (kind + message + detail)     |

## 5. State management flow

A single `PlaygroundState` (Reflex `rx.State`) holds the app state; large pages
use sub-states (`BuilderState`, `ParserState`, `BenchmarkState`,
`DashboardState`) that inherit shared helpers.

```
user edits form  ──▶  typed State vars (url, method, headers_rows, options…)
        │
   click "Send"  ──▶  @rx.event async handler set_loading(True)
        │                    │
        │              build FetchRequest dict from State
        │                    │
        ▼              httpx POST {BACKEND_URL}/api/fetch
   spinner shown            │
        │              response JSON → FetchResult
        ▼                    │
   set_loading(False) ◀──────┘ populate result vars
        │
   if success → Result view tabs;  if not → error_panel(error.kind, …)
   append summary to recent-tasks history (client side)
```

Key state principles:
- Every form field is a typed Reflex var (`str`, `int`, `bool`, `list[dict]`).
- Network calls are `async` event handlers → never block the UI thread.
- `is_loading` drives spinners + disables the submit button (debounce N6).
- Errors are first-class: `error_kind`, `error_message`, `error_detail` vars.
- Recent-task history is kept in `list[RecentTask]` client-side (PRD §5).

## 6. Loading & feedback states

- Submit button shows `rx.spinner` + “Running…” while `is_loading`.
- Dashboard polls `/system/status` every few seconds via `rx.moment`/background task.
- Empty states ("No result yet — send a request") on each result panel.
- Color semantics: 2xx green, 3xx amber, 4xx/5xx red, anti-bot pass=green/block=red.
