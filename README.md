# EntityChronicle MVP

**Track entities, detect signals, act on what matters.**

EntityChronicle is an intelligent news monitoring platform that watches for mentions of people, companies, and topics you care about — and surfaces both obvious and hidden connections before they become obvious to everyone else.

## Table of Contents

- [What It Does](#what-it-does)
- [How It Works](#how-it-works)
- [Features](#features)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [API Reference](#api-reference)
- [Development](#development)
- [Deployment](#deployment)
- [Tech Stack](#tech-stack)

---

## What It Does

Every organisation — a law firm monitoring litigation, an investment fund tracking portfolio companies, a PR team watching for crises — faces the same problem: information is scattered across thousands of news sources and the signal-to-noise ratio is terrible.

EntityChronicle solves this by letting you:

1. **Define what to watch** — Add entities (people, companies, topics) and attach structured *aspects* to each (e.g., "financial performance", "legal disputes", "regulatory actions")
2. **Let the system do the monitoring** — A background scheduler continuously pulls news from [NewsAPI](https://newsapi.org) and runs every article through the AI pipeline
3. **Catch indirect signals too** — Most competitors only detect direct mentions. EntityChronicle also finds articles that are *topically relevant* to an entity even when the entity name never appears — a company announcing record losses, for instance, is relevant to "financial performance" for any competitor in the same sector
4. **Get notified instantly** — Per-entity email or webhook delivery (Slack, Discord, Teams) with severity-based thresholds and automatic retries
5. **Explore the full picture** — A graph view shows how entities, articles, and aspects connect; a dashboard gives at-a-glance system health; full-text search spans everything

---

## How It Works

```
NewsAPI (or manual URL) → [Fetch] → [Entity Resolution] → [Direct?]
                                                       ↓
                         ┌─────────────────────────────┼─────────────────────────────┐
                         ↓                                                       ↓
                     [Direct]                                               [Indirect]
                  (entity name found)                                  (entity NOT found)
                         ↓                                                       ↓
               [Aspect Classifier]                                  [Indirect Detector]
            BGE embedding similarity                            BGE embedding similarity
            ≥ INDIRECT_THRESHOLD                                ≥ INDIRECT_THRESHOLD
                         ↓                                                       ↓
                    [AnalysisResult] ←───────────────────────────── [AnalysisResult]
                         ↓
               [Alert Generator]
            severity: info / warning / critical
                         ↓
              [Notification Dispatch]
          email (SMTP) or webhook (Slack/Discord/Teams)
```

1. **News Ingestion** — The scheduler polls NewsAPI at a configurable interval (default: 30 min) for each tracked entity name. Articles are deduplicated by URL and stored in SQLite.
2. **Entity Resolution** — Before running AI classification, the system checks whether the tracked entity name (or one of its aliases) appears verbatim in the article text. This determines the direct vs. indirect path.
3. **Direct Classification** — If the entity is explicitly mentioned, the article title and snippet are embedded using `BAAI/bge-small-en-v1.5` and cosine-similarity-scored against each active aspect's label + description + keywords.
4. **Indirect Detection** — If the entity is NOT mentioned, the same embedding pipeline is run against all aspects. Articles that score above `INDIRECT_THRESHOLD` (0.35) are flagged as potential indirect connections.
5. **Alert Generation** — Analysis results above `ALERT_THRESHOLD` (0.40) generate alerts. Severity (info / warning / critical) is assigned based on relevance score and keyword matching (e.g., "lawsuit", "sanctions" → critical).
6. **Notification Delivery** — Each alert is checked against the entity's notification settings. If the alert's severity meets the configured minimum threshold, the system dispatches via email (SMTP) or webhook. Failed deliveries retry up to 3 times with exponential backoff. Every dispatch attempt is logged.
7. **Manual Analysis** — Any URL or text snippet can be submitted via the API at any time for immediate classification, without waiting for the scheduler.

---

## Features

### Entities & Aspects
- Create, update, delete tracked entities (name + optional aliases)
- Attach multiple structured aspects per entity (label, description, keyword list)
- Toggle aspects active/inactive

### News Ingestion
- Scheduler polls NewsAPI automatically at configurable intervals
- Manual article submission via URL or raw text
- Deduplication by URL; storage of title, source, snippet, and timestamps

### AI Classification Pipeline
- **Direct classification** — Entity name appears in article → aspect scoring against explicitly tracked themes
- **Indirect detection** — Entity name absent → semantic similarity across all entity aspects (catches competitor announcements, sector-wide news, market-moving events that don't name your target)
- Sentence-transformer embeddings (BGE-small) for efficient local inference
- Scores calibrated with keyword-overlap reasoning

### Alerting & Notifications
- Severity tiers: info / warning / critical
- Per-entity notification settings with per-channel minimum severity threshold
- **Email** via SMTP (TLS), with plain-text and HTML variants, retry with exponential backoff
- **Webhooks** for Slack, Discord, Microsoft Teams (auto-formatted MessageCard payloads) or generic JSON POST
- Full delivery audit log per entity

### Dashboard
- System-wide stats: entities tracked, articles ingested, analyses run, alerts raised
- Severity breakdown (info / warning / critical counts)
- Recent alerts feed with entity and aspect context
- Recent analysis activity with relevance scores and AI reasoning snippets

### Entity Relationship Graph
- Interactive vis-network graph: nodes = entities + articles, edges = direct mentions or indirect connections
- Filter by entity, aspect, severity, and time range
- Click node → navigate to entity detail

### Search & Filter
- Full-text search across entities (name, aliases), articles (title, source, snippet), and alerts (title)
- Severity and read/unread filters on alerts
- Paginated results with configurable limits

### Batch Import
- CSV and JSON bulk import for entities and aspects
- JSON Schema validation
- Transactional insert with error reporting

### Docker Deployment
- `docker-compose.yml` with backend (FastAPI + uvicorn) and frontend (nginx serving React SPA)
- SQLite database persisted via named volume
- Health checks on both services
- All configuration via environment variables

---

## Architecture

```
entity-chronicle/
├── backend/                        # FastAPI application
│   ├── main.py                     # App entrypoint, router registration, lifespan
│   ├── config.py                  # All environment-driven configuration
│   ├── database.py                # Async SQLite (aiosqlite + SQLAlchemy 2)
│   ├── models.py                  # ORM models (Entity, Aspect, NewsItem, AnalysisResult, Alert,
│   │                             #   NotificationSettings, NotificationLog)
│   ├── schemas.py                 # Pydantic request/response models
│   ├── requirements.txt           # Python dependencies
│   ├── Dockerfile                 # Multi-stage production Docker build
│   ├── routers/                   # FastAPI route modules
│   │   ├── entities.py           # CRUD for entities
│   │   ├── aspects.py            # CRUD for entity aspects
│   │   ├── news.py               # Manual article submission + analysis
│   │   ├── alerts.py             # Alert list, mark-read, mark-all-read
│   │   ├── dashboard.py          # Aggregated stats + recent activity
│   │   ├── scheduler.py          # Scheduler status, manual trigger
│   │   ├── search.py             # Full-text search across all entities
│   │   ├── graph.py              # Entity-article graph nodes + edges
│   │   ├── imports.py            # CSV and JSON batch import
│   │   └── notifications.py      # Notification settings CRUD + test + logs
│   └── services/
│       ├── scheduler_service.py  # APScheduler job: fetch → classify → alert → notify
│       ├── news_fetcher.py        # NewsAPI client with graceful degradation
│       ├── aspect_classifier.py   # Direct classification via BGE embeddings
│       ├── indirect_detector.py   # Indirect detection via BGE embeddings
│       ├── alert_generator.py     # Severity assignment + alert title generation
│       ├── entity_resolver.py     # Alias-aware entity name matching
│       └── notification_service.py # SMTP email + webhook dispatch with retry
├── frontend/                      # React + Ionic mobile-first UI
│   ├── src/
│   │   ├── App.tsx               # Router setup, Ionic shell
│   │   ├── components/
│   │   │   └── Sidebar.tsx       # Navigation sidebar
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx  # System overview
│   │   │   ├── EntityList.tsx     # Entity browser
│   │   │   ├── EntityDetail.tsx   # Entity detail + tabs: Alerts / Aspects / News / Notify
│   │   │   ├── SearchPage.tsx     # Full-text search with filters
│   │   │   ├── ImportPage.tsx     # CSV/JSON bulk import
│   │   │   ├── EntityGraphPage.tsx # Interactive entity-article graph
│   │   │   └── SchedulerPage.tsx  # Scheduler control panel
│   │   ├── services/
│   │   │   └── api.ts            # Typed fetch wrapper for all backend endpoints
│   │   └── types/
│   │       └── index.ts          # Shared TypeScript interfaces
│   ├── package.json
│   └── capacitor.config.ts        # Mobile packaging (Capacitor + Android/iOS)
├── docker/
│   └── nginx.conf                 # SPA fallback + /api proxy to backend
├── docker-compose.yml             # Full stack: backend + nginx frontend
├── .env.example                   # All environment variable documentation
└── README.md
```

### Data Model

```
Entity  ──────< Aspect
  │
  └─────< Alert
              │
              └─────< NotificationLog

Entity  ──────< NewsItem ──────< AnalysisResult ──────> Entity
                │
                └─────────────────────> Aspect
```

- **Entity** — tracked person, company, or topic (with optional comma-separated aliases)
- **Aspect** — a defined interest area attached to an entity (label, description, keywords, active flag)
- **NewsItem** — a fetched article (title, source, URL, snippet, timestamps)
- **AnalysisResult** — outcome of running an article through the AI pipeline against an entity + aspect pair (relevance score, is_direct flag, AI confidence, reasoning)
- **Alert** — user-facing notification generated from an analysis result (title, severity, read/unread)
- **NotificationSettings** — per-entity delivery preferences (email + webhook channels, each with independent minimum-severity thresholds)
- **NotificationLog** — immutable audit trail of every dispatch attempt (status, attempts, last_error)

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 22+
- [NewsAPI key](https://newsapi.org) (free tier: 100 requests/day)
- Optional: OpenAI-compatible LLM endpoint for enhanced reasoning

### 1. Clone & Install Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Install Frontend

```bash
cd frontend
npm install
npm run build
```

### 3. Configure

```bash
cp .env.example .env
# Edit .env and set:
#   NEWSAPI_KEY=your_key_here
#   LLM_API_KEY=your_key_here          # optional
#   SMTP_HOST, SMTP_PORT, SMTP_USER…    # for email notifications
```

### 4. Run

**Development (recommended for local testing):**

```bash
# Terminal 1 — backend
cd backend
source .venv/bin/activate
uvicorn main:app --reload --port 8000

# Terminal 2 — frontend dev server
cd frontend
npm run dev
```

Open `http://localhost:5173` (frontend) and `http://localhost:8000/api/docs` (FastAPI Swagger docs).

**Docker (recommended for production):**

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost`
- API docs: `http://localhost/api/docs`

---

## Configuration

All configuration is via environment variables. See `.env.example` for the full list.

### Required

| Variable | Description |
|---|---|
| `NEWSAPI_KEY` | API key from [newsapi.org](https://newsapi.org) (free tier: 100 req/day) |

### Optional — LLM Enhancement

| Variable | Default | Description |
|---|---|---|
| `LLM_API_KEY` | `""` | OpenAI-compatible API key for enhanced reasoning |
| `LLM_MODEL` | `gpt-4o-mini` | Model name |
| `LLM_ENDPOINT` | `https://api.openai.com/v1` | API base URL |

### Optional — SMTP (Email Notifications)

| Variable | Default | Description |
|---|---|---|
| `SMTP_HOST` | `localhost` | SMTP server hostname |
| `SMTP_PORT` | `587` | SMTP port (typically 587 for TLS, 465 for SSL) |
| `SMTP_USER` | `""` | SMTP username |
| `SMTP_PASSWORD` | `""` | SMTP password (use an App Password for Gmail) |
| `SMTP_FROM` | `noreply@entitychronicle.local` | From address |
| `SMTP_USE_TLS` | `true` | Enable STARTTLS |

### Optional — Scheduler

| Variable | Default | Description |
|---|---|---|
| `SCHEDULER_ENABLED` | `true` | Start the background scheduler on boot |
| `NEWS_POLL_INTERVAL_MIN` | `30` | Minutes between news fetch cycles |

### Optional — AI Thresholds

| Variable | Default | Description |
|---|---|---|
| `INDIRECT_THRESHOLD` | `0.35` | Minimum cosine similarity for indirect detection |
| `ALERT_THRESHOLD` | `0.40` | Minimum relevance score to generate an alert |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Sentence-transformer model for embeddings |

---

## API Reference

All endpoints are prefixed with `/api`. Swagger UI available at `/api/docs`.

### Entities

| Method | Path | Description |
|---|---|---|
| `GET` | `/entities` | List all entities |
| `POST` | `/entities` | Create entity |
| `GET` | `/entities/{id}` | Get entity by ID |
| `PATCH` | `/entities/{id}` | Update entity |
| `DELETE` | `/entities/{id}` | Delete entity |

### Aspects

| Method | Path | Description |
|---|---|---|
| `GET` | `/entities/{id}/aspects` | List aspects for entity |
| `POST` | `/entities/{id}/aspects` | Create aspect |
| `PATCH` | `/aspects/{id}` | Update aspect |
| `DELETE` | `/aspects/{id}` | Delete aspect |

### News & Analysis

| Method | Path | Description |
|---|---|---|
| `POST` | `/news/analyze` | Submit URL or text for immediate analysis |
| `GET` | `/entities/{id}/analyses` | List analysis results for entity |

### Alerts

| Method | Path | Description |
|---|---|---|
| `GET` | `/entities/{id}/alerts` | List alerts (supports `unread_only`, `severity`, pagination) |
| `PATCH` | `/alerts/{id}/read` | Mark alert as read |
| `POST` | `/alerts/read-all` | Mark all alerts read for entity |

### Notifications

| Method | Path | Description |
|---|---|---|
| `GET` | `/entities/{id}/notifications` | Get notification settings |
| `POST` | `/entities/{id}/notifications` | Create or replace settings |
| `PATCH` | `/entities/{id}/notifications` | Partially update settings |
| `DELETE` | `/entities/{id}/notifications` | Remove settings |
| `POST` | `/entities/{id}/notifications/test-email` | Send test email |
| `POST` | `/entities/{id}/notifications/test-webhook` | Send test webhook |
| `GET` | `/entities/{id}/notification-logs` | Delivery audit log |

### Dashboard

| Method | Path | Description |
|---|---|---|
| `GET` | `/dashboard/stats` | System-wide counts + severity breakdown |
| `GET` | `/dashboard/recent-alerts` | Last 20 alerts across all entities |
| `GET` | `/dashboard/recent-activity` | Last 20 analysis results |

### Scheduler

| Method | Path | Description |
|---|---|---|
| `GET` | `/scheduler/status` | Scheduler state (active, last run, job list) |
| `POST` | `/scheduler/run-once` | Trigger one fetch cycle immediately |
| `POST` | `/scheduler/start` | Start the background scheduler |
| `POST` | `/scheduler/stop` | Stop the background scheduler |

### Graph

| Method | Path | Description |
|---|---|---|
| `GET` | `/graph/entity/{id}` | Nodes + edges for one entity |
| `GET` | `/graph/full` | Full graph (capped at 200 nodes) |

### Search & Import

| Method | Path | Description |
|---|---|---|
| `GET` | `/search` | Full-text search (`q`, `type`, `severity`, `entity_id`) |
| `POST` | `/import/csv` | Bulk import from CSV |
| `POST` | `/import/json` | Bulk import from JSON |

---

## Development

### Backend Tests

```bash
cd backend
source .venv/bin/activate
pytest test_e2e.py -v
```

### Frontend Type Check

```bash
cd frontend
npx tsc --noEmit
```

### Frontend Build

```bash
cd frontend
npm run build
```

### Running with Mobile (Capacitor)

```bash
cd frontend
npx cap sync android    # generates Android project from web build
npx cap open android    # opens Android Studio
```

---

## Deployment

### Docker Compose (Recommended)

```bash
cp .env.example .env
# Edit .env with your NEWSAPI_KEY, SMTP credentials, etc.

docker compose up --build -d
```

The `ec_db` named volume persists the SQLite database across restarts.

### Environment Variables in Production

Pass secrets via a `.env` file or your orchestration tool (Docker Secrets, K8s Secrets, etc.). The `docker-compose.yml` reads all variables from `.env` automatically.

### Nginx Reverse Proxy

If running behind an existing nginx reverse proxy, proxy `/api/` to `http://localhost:8000/api/` and serve the built React app from `/` using the `dist/` directory as root.

### Health Checks

- Backend: `GET /health` → `{"status": "ok"}` (used by Docker healthcheck and nginx `depends_on` condition)
- Docker: healthcheck runs `curl -f http://localhost:8000/health` every 30s

### Database

SQLite is stored at `backend/entity_chronicle.db`. In Docker it lives in the `ec_db` named volume. To inspect it directly:

```bash
docker exec -it ec_backend python3 -c "
import sqlite3, sys
conn = sqlite3.connect('/app/entity_chronicle.db')
cursor = conn.cursor()
cursor.execute(\"SELECT name FROM sqlite_master WHERE type='table'\")
print([r[0] for r in cursor.fetchall()])
"
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 19 + TypeScript + Vite |
| **Mobile** | Ionic React 8 + Capacitor 8 |
| **Graph** | vis-network 10 |
| **Backend** | FastAPI 0.115 + Python 3.12 + uvicorn |
| **Database** | SQLite + SQLAlchemy 2 (async via aiosqlite) |
| **AI Embeddings** | sentence-transformers + `BAAI/bge-small-en-v1.5` |
| **AI Reasoning** | OpenAI-compatible LLM API (optional, gpt-4o-mini default) |
| **Scheduler** | APScheduler 3 (AsyncIOScheduler) |
| **HTTP Client** | httpx (async) |
| **Email** | stdlib `smtplib` |
| **Reverse Proxy** | nginx:alpine |
| **Container** | Docker + Docker Compose |
