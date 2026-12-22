# Architecture

Strikebell is one Python process. It checks prices in the background, stores them in SQLite, and serves a dashboard to your browser. It uses only the Python standard library, and the dashboard is plain HTML, CSS and JavaScript with no build step.

```mermaid
flowchart LR
  subgraph PC[Your PC]
    UI["Dashboard<br>web/"] <-->|JSON| S[server.py]
    S --> A[actions.py]
    A --> W[watcher.py]
    W --> AL[alerts.py]
    W --> DB[(SQLite<br>storage.py)]
    AL --> DB
    W --> N[notify.py]
  end
  W --> SRC["sources/"]
  SRC --> Y[Yahoo Finance]
  SRC --> C[Coinbase]
  SRC --> P[Product pages]
```

## Modules

| File | Responsibility |
|---|---|
| `__main__.py` | Command line. Creates the database, starts the watcher thread and the web server. |
| `config.py` | Paths, port and check intervals, with environment overrides. |
| `sources/base.py` | The `Quote` every source returns, the shared HTTP client, and `WatchError`. |
| `sources/markets.py` | Stock and crypto prices and history. |
| `sources/products.py` | Reads price and stock status out of a product page. |
| `sources/__init__.py` | Validates what the user typed and picks the right source. |
| `watcher.py` | Decides what is due, fetches it, records the result. |
| `alerts.py` | Decides when an alert fires. |
| `notify.py` | Windows notifications. |
| `storage.py` | Database schema and the read queries behind the dashboard. |
| `actions.py` | What the dashboard can change: add, remove, set an alert, check now. |
| `server.py` | HTTP routes, static files and request checks. |

## One check, start to finish

The watcher thread wakes every 15 seconds and picks the items that are due. Up to four are fetched at once.

```mermaid
sequenceDiagram
  participant W as watcher
  participant S as sources
  participant D as SQLite
  participant A as alerts
  participant N as notify
  W->>D: Which items are due?
  W->>S: get_quote(kind, query)
  S-->>W: Quote (price, currency, in_stock)
  Note over W,A: one lock and one transaction
  W->>D: Update the item, add a price point
  W->>A: run_alerts(item)
  A->>D: Save alert state and log the event
  W->>N: Show the messages
```

If a fetch fails, the item keeps its last known price and shows the error. The other items are not affected.

## How alerts avoid repeating

Each alert is either armed or waiting. It fires only when it is armed and its condition is true.

```mermaid
stateDiagram-v2
  Armed --> Waiting: condition met, notify once
  Waiting --> Armed: price moves 0.5% back past the target,<br>or the product sells out
```

Without the 0.5% gap, a price hovering at the target would send a notification on every check. If a page stops publishing its stock status, a restock alert keeps its state and does not guess.

## Reading product pages

`products.py` looks in three places, in this order:

1. **JSON-LD** product data, which many shops publish for search engines
2. **Meta tags**, such as `product:price:amount`
3. **Microdata**, such as `itemprop="price"`

When a product has several variants, it takes the cheapest one that is not sold out. There are no per-shop rules, so a shop redesign rarely breaks it. The cost is that shops which publish none of these cannot be read.

## Data model

```mermaid
erDiagram
  items ||--o{ points : "price history"
  items ||--o{ alerts : "targets"
  items ||--o{ events : "alert log"
  items {
    text kind "stock, crypto or product"
    text query "ticker or link"
    real price
    int in_stock "empty when unknown"
    text error "last failure"
  }
  points {
    real t
    real price
  }
  alerts {
    text type "below, above or restock"
    real target
    int armed
  }
  events {
    real t
    text message
  }
```

A price point is stored when the price changes, and at least once an hour while checks succeed. Charts are thinned to 400 points before they reach the browser. Removing an item removes its history, alerts and log entries.

## HTTP API

The API serves the dashboard and may change between versions.

| Route | Purpose |
|---|---|
| `GET /api/state` | All items, their alerts and the last 20 events |
| `GET /api/history?id=1&days=30` | Price points for one chart |
| `POST /api/add` | `{"kind": "stock", "query": "AAPL"}` |
| `POST /api/alert` | `{"id": 1, "type": "below", "target": 300}` |
| `POST /api/alert/delete` | `{"id": 1}` |
| `POST /api/delete` | `{"id": 1}` |
| `POST /api/check` | Check everything now, with body `{}` |

## Security

The dashboard has no password, so it must stay unreachable from anywhere else.

- The server listens on `127.0.0.1` only.
- Requests must carry a `localhost` or `127.0.0.1` host header, which blocks DNS rebinding.
- Changes require a JSON content type, so another website cannot submit a form to it.
- A content security policy allows scripts from the app only, and page text is inserted as text, never as HTML.
- Notification text reaches PowerShell as an environment variable, never as part of the script.

## Privacy

The app must never send data anywhere except to the price sources. All outside requests go through `fetch` in `sources/base.py`, and `tests/test_privacy.py` fails if a new address or another network path appears. [PRIVACY.md](PRIVACY.md) is the promise made to users.

## Decisions and their costs

| Decision | Why | Cost |
|---|---|---|
| Standard library only | Nothing to install or keep updated | More code for HTTP and HTML parsing |
| SQLite in one file | Easy to back up or delete | One PC at a time |
| Polling | None of the sources needs an account or key | A price can move and return between checks |
| The dashboard asks for updates every 15 seconds | Simpler than a live connection | Up to 15 seconds behind |

## Adding a price source

1. Write a function in `sources/` that takes a query and returns a `Quote`. Raise `WatchError` with a message the user can act on.
2. Register it in `get_quote`, `get_history` and `normalize` in `sources/__init__.py`.
3. Add its check interval to `INTERVAL` in `config.py`.
4. Add it to the menu in `web/index.html` and to `HINTS` and `KINDS` in `web/app.js`.
5. Add the new address to `PRIVACY.md` and to `ALLOWED_HOSTS` in `tests/test_privacy.py`, so users know who is contacted.
6. Add a test in `tests/`.
