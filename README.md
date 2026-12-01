# Reqvia

<p align="center">
  <img src="https://img.shields.io/badge/RETAIL-INTELLIGENCE-0F766E?style=for-the-badge" alt="Retail intelligence" />
  <img src="https://img.shields.io/badge/VOICE-FIRST-2563EB?style=for-the-badge" alt="Voice first" />
  <img src="https://img.shields.io/badge/STATUS-ACTIVE%20PROTOTYPE-D97706?style=for-the-badge" alt="Active prototype" />
</p>

<p align="center">
  <strong>Every customer request is a signal. Reqvia helps neighbourhood retailers capture it.</strong>
  <br />
  A multilingual, voice-first demand intelligence platform for kirana and grocery stores.
</p>

<p align="center">
  <a href="#why-reqvia">Why Reqvia</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#get-started">Get started</a> ·
  <a href="#validation">Validation</a>
</p>

---

## The problem

A customer walks into a neighbourhood store and asks for an item that is unavailable. Another customer asks for the same item later that day. These conversations contain useful demand signals, but they are easy to lose when they live only in memory, notebooks, or scattered messages.

Most basic inventory records show what a store sold. They do not necessarily capture what customers wanted but could not buy.

## The idea

**Reqvia turns those missed requests into a store-specific view of unmet demand.**

Retailers or staff can record a request using voice or text, review the transcript, and save it to their store. Reqvia groups similar product requests, compares recent activity with the preceding week, and surfaces transparent demand-priority signals.

The aim is decision support—not an automated ordering system. Retailers remain in control, and every insight should be traceable to recorded requests.

## Why Reqvia

| Capability | What it contributes |
|---|---|
| **Unmet-demand capture** | Records what customers ask for, including products that are not currently available |
| **Voice + manual entry** | Supports speech-provider adapters while keeping typed entry available as a fallback |
| **Human-in-the-loop review** | Flags uncertain transcripts and lets staff correct them before relying on extracted details |
| **Store-scoped records** | Authenticated identity and store membership are used to scope customer request data |
| **Explainable demand signals** | Shows request counts, recent-vs-previous 7-day activity, review flags, and a readable priority heuristic |
| **Evidence-grounded assistant** | Answers supported questions using the authenticated store's saved demand history |
| **Operational visibility** | Exposes API request and latency metrics for Prometheus and a provisioned Grafana dashboard |

## How it works

1. **Capture** — record a customer request through supported browser speech, server-side transcription, or manual text.
2. **Review** — inspect the transcript and correct it if speech recognition or extraction is uncertain.
3. **Extract** — identify a product label and supported attributes using the current deterministic alias-based extractor.
4. **Save** — persist the request against the authenticated user's store.
5. **Understand** — group normalized product requests and compare the latest 7 days with the preceding 7 days.
6. **Ask** — query the demand summary and inspect the evidence behind the answer.

## Architecture

```mermaid
flowchart TD
    A[Customer request] --> B[Voice or manual entry]
    B --> C[Speech transcription]
    C --> D[Transcript review and correction]
    D --> E[Product extraction and normalization]
    E --> F[Authenticated FastAPI API]
    F --> G[(Supabase / PostgreSQL)]
    G --> H[Store-scoped demand aggregation]
    H --> I[Demand dashboard]
    H --> J[Evidence-grounded assistant]
    F --> K[Prometheus metrics]
    K --> L[Grafana dashboard]
```

### Technology

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, Recharts |
| API | Python 3.11+, FastAPI, Pydantic |
| Authentication & persistence | Supabase Auth, PostgreSQL, Row Level Security |
| Speech adapters | Browser speech recognition, Sarvam Saaras, Groq Whisper |
| Observability | Prometheus, Grafana |
| Containers | Docker, Docker Compose |
| Quality | Pytest, TypeScript, Vite production build, GitHub Actions CI |

## Current capabilities

- Authenticated store onboarding and store-scoped customer request operations.
- Voice transcription endpoint with provider selection and a manual-entry fallback.
- Transcript correction and review-state handling.
- Deterministic product extraction for supported grocery names and aliases.
- Demand grouping from saved request history, with request/customer/quantity totals.
- Recent 7-day vs preceding 7-day comparisons and a transparent heuristic priority score.
- A deterministic assistant that answers supported questions from the store's demand summary.
- Health and speech-provider status endpoints.
- Prometheus HTTP request and latency metrics, with an optional Grafana dashboard.

## Get started

### Prerequisites

- Git
- Docker Desktop with Docker Compose **or** Python 3.11+ and Node.js 20+
- A Supabase project for authenticated persistence

### Option A — Docker Compose

From the repository root:

```bash
# Create local environment files from the templates
# Windows PowerShell:
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env.local

# macOS / Linux:
# cp backend/.env.example backend/.env
# cp frontend/.env.example frontend/.env.local

# Start the application
docker compose up --build
```

Add your Supabase project URL and the appropriate keys to the local environment files before signing in. Keep the Supabase service-role key on the backend only; never put it in a `VITE_*` variable or browser code.

Open:

- Frontend: http://localhost:5173
- API health: http://localhost:8000/api/health
- Interactive API docs: http://localhost:8000/docs

### Optional — Prometheus and Grafana

Start the observability profile from the repository root:

```bash
docker compose --profile observability up --build
```

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

For local development only, the Compose file has a fallback Grafana credential. Set `GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD` in your shell or a root-level, untracked `.env` file before starting the observability profile. Do not expose this local Grafana setup publicly or reuse its fallback password.

### Option B — Run without Docker

**1. Configure Supabase**

In the Supabase SQL Editor, apply the repository schema and migrations in the documented order:

1. `docs/schema.sql`
2. `docs/migrations/002_reqvia_intelligence.sql`
3. Any subsequent migration required by the current setup guide.

See [Setup and testing](docs/setup-and-testing.md) for the current database setup instructions.

**2. Start the backend**

From the repository root:

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# macOS / Linux (use this instead)
# source .venv/bin/activate

pip install -r requirements.txt
```

Create `.env` from `.env.example`, fill in the required Supabase settings, then run:

```bash
uvicorn app.main:app --reload --port 8000
```

**3. Start the frontend**

In a second terminal:

```bash
cd frontend
npm install
```

Create `.env.local` from `.env.example`, configure the Supabase public URL/key and API base URL, then run:

```bash
npm run dev
```

Keep private backend credentials out of frontend environment variables. Never commit real `.env` files or API keys.

## Speech providers

Manual text entry remains available without third-party speech credentials. Optional server-side providers can be configured in `backend/.env`:

```env
SARVAM_API_KEY=your_sarvam_api_key
GROQ_API_KEY=your_groq_api_key
# Optional; defaults to whisper-large-v3-turbo
GROQ_STT_MODEL=whisper-large-v3-turbo
```

Provider availability, language support, quotas, pricing, and transcription quality depend on the provider account and model. Benchmark providers on representative retail audio before selecting a default. The application's confidence value is a review signal; it is not a calibrated probability that a transcript is correct.

See [Speech provider setup](docs/speech-provider-setup.md) and the [speech evaluation plan](docs/speech-evaluation-plan.md).

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service and Supabase connection status |
| `GET` | `/api/speech/providers` | Available speech adapters and configuration status |
| `POST` | `/api/speech/transcribe` | Transcribe an authenticated audio upload |
| `POST` | `/api/speech/simulate` | Preview the text-based speech pipeline |
| `POST` | `/api/requests` | Save a customer request |
| `POST` | `/api/requests/process-transcript` | Extract and save a reviewed transcript |
| `GET` | `/api/requests` | List the authenticated store's requests |
| `PATCH` | `/api/requests/{id}/correct` | Correct a saved transcript |
| `GET` | `/api/demand/summary` | Retrieve store demand analytics |
| `GET` | `/api/demand/intelligence` | Retrieve demand intelligence |
| `POST` | `/api/assistant/query` | Ask a question about store demand |
| `POST` | `/api/onboarding/store` | Create a store for the authenticated user |
| `GET` | `/metrics` | Prometheus metrics |

Authenticated request and demand endpoints require a verified user identity and store membership.

## Validation

Run the backend tests:

```bash
cd backend
python -m pytest -v
```

Build the frontend:

```bash
cd frontend
npm install
npm run build
```

Validate the Docker configuration and start the full stack:

```bash
docker compose --profile observability config --quiet
docker compose --profile observability up --build -d
```

The repository includes a GitHub Actions workflow for backend tests and frontend production builds on pushes and pull requests.

## Honest scope and limitations

Reqvia is an active prototype. Its current implementation favours transparent, testable behaviour over unsupported claims.

- Product extraction currently uses deterministic aliases and rules; it is not an embedding-based or large-language-model product-matching system.
- Demand grouping is based on normalized product text and aliases. Ambiguous variants may require human correction.
- The priority score is a heuristic derived from recorded request counts and recent activity. It is not a trained demand forecast, inventory optimizer, or guarantee that an item should be ordered.
- The assistant is deterministic and rule-based. It answers supported questions from the store's saved demand summary; it is not a general-purpose LLM agent.
- Speech confidence is a review signal, not a calibrated measure of correctness.
- Reliable trend comparisons require enough correctly timestamped request history.
- Production security review, hosted deployment validation, provider benchmarking, and evaluation with real retailers remain necessary before production-readiness claims.

## Next validation milestones

- Benchmark transcription quality on representative English, Hindi, Kannada, and code-mixed retail audio.
- Measure product extraction accuracy against a labelled set of real customer requests.
- Test store isolation with multiple authenticated accounts and verify database Row Level Security policies.
- Compare demand signals with retailer feedback and actual replenishment outcomes.
- Validate hosted deployment, secret management, access controls, and monitoring under realistic usage.

## Repository guide

- `backend/` — FastAPI application, service layer, migrations, and tests
- `frontend/` — React + TypeScript application
- `docs/` — architecture, setup, database schema, deployment, and evaluation notes
- `monitoring/` — Prometheus configuration and provisioned Grafana dashboard
- `docker-compose.yml` — local application and optional observability stack

---

<p align="center">
  <strong>Reqvia — listen to demand that would otherwise go unnoticed.</strong>
  <br />
  Built for clearer conversations between neighbourhood retailers and the customers they serve.
</p>
