# Reqvia

<p align="center">
  <strong>Turn everyday customer requests into clearer stocking decisions.</strong><br/>
  A multilingual, voice-first demand intelligence platform for kirana and neighbourhood grocery stores.
</p>

<p align="center">
  <em>Listen to customers. Capture what they ask for. Spot repeated demand. Make better-informed stock decisions.</em>
</p>

---

## The problem

Small neighbourhood retailers hear valuable demand signals every day: a customer asks for a product that is unavailable, requests a particular brand, or comes back looking for the same item. Those signals are usually scattered across conversations and memory.

Without a simple way to record and review them, retailers can miss recurring demand and have little evidence to guide replenishment decisions.

## The solution

**Reqvia turns customer requests into a store-specific demand picture.**

A retailer or staff member can record a request by voice or text, review the transcript, and save it to the store. Reqvia extracts a product label, groups similar requests, compares recent activity with the previous week, and surfaces transparent demand-priority signals.

The goal is not to replace a retailer's judgement with a black-box forecast. It is to make customer demand easier to see and act on.

## What makes Reqvia different

- **Built around unmet demand:** captures what customers ask for, not just what a store has already sold.
- **Voice-first, with a manual fallback:** supports speech-provider adapters while keeping typed entry available.
- **Human review stays in the loop:** uncertain transcripts and product extraction can be flagged for correction before decisions are made.
- **Store-specific by design:** authenticated requests and database policies scope records to the retailer's store.
- **Explainable signals:** demand counts, 7-day comparisons, review flags, and a readable priority heuristic make it easier to understand why an item is surfaced.
- **Grounded assistant:** answers demand questions from the authenticated store's saved request history rather than inventing market statistics.

## Product workflow

1. **Capture** — record a customer's request through audio transcription or manual text entry.
2. **Review** — inspect and correct the transcript when needed.
3. **Extract** — identify a canonical product name, brand, pack size, and category where supported by the current alias-based extractor.
4. **Save securely** — associate the request with the authenticated user's store.
5. **Understand demand** — group similar requests and compare the latest 7 days with the preceding 7 days.
6. **Ask a question** — query the store's demand summary and inspect the evidence returned by the assistant.

## Architecture

```mermaid
flowchart TD
    A[Customer request] --> B[Voice transcription or manual entry]
    B --> C[Transcript review and correction]
    C --> D[Product extraction and normalization]
    D --> E[Authenticated FastAPI service]
    E --> F[(Supabase PostgreSQL)]
    F --> G[Store-scoped demand aggregation]
    G --> H[Demand dashboard and evidence]
    G --> I[Grounded demand assistant]
    E --> J[Prometheus metrics]
```

### Technology

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS, Recharts |
| API | Python 3.11+, FastAPI, Pydantic |
| Authentication & data | Supabase Auth, PostgreSQL REST, Row Level Security |
| Speech adapters | Browser speech recognition, Sarvam Saaras, Groq Whisper (API-key dependent) |
| Observability | Prometheus-compatible `/metrics` endpoint |
| Testing | Pytest |

## Current capabilities

| Capability | Implementation |
|---|---|
| Customer request capture | Voice transcription endpoint and manual text entry |
| Transcript review | Review flags and correction endpoint |
| Product extraction | Deterministic alias-based extraction for common grocery products and brands |
| Store isolation | Verified identity/membership checks and store-scoped database access |
| Demand intelligence | Actual saved requests, product grouping, 7-day comparison, priority score |
| Demand assistant | Deterministic answers grounded in the store's demand summary |
| Monitoring | HTTP request count and latency metrics |

## Demo walkthrough

For a clear product demo:

1. Sign in and complete store onboarding.
2. Capture a few realistic customer requests using voice or manual entry.
3. Review and correct any uncertain transcript.
4. Open demand intelligence to see repeated product requests and recent-vs-previous 7-day activity.
5. Ask the assistant which products are rising, recently requested, or need transcript review.
6. Show that a new account with no saved requests starts with an honest empty state—not fabricated dashboard numbers.

**Demo integrity:** demand analytics are calculated from saved request records. A fresh database will not show meaningful demand until requests have been captured.

## Run locally

### Prerequisites

- Python 3.11+
- Node.js and npm
- A Supabase project for authenticated persistence

### 1. Configure Supabase

In the Supabase SQL Editor, run these scripts in order:

1. `docs/schema.sql`
2. `docs/migrations/002_reqvia_intelligence.sql`

The schema defines stores, user profiles, products, demand groups, customer requests, and Row Level Security policies. The migration aligns the request-storage contract and adds the store-onboarding function.

### 2. Start the backend

From the repository root:

```bash
cd backend
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell (use this instead of the command above)
# .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
```

Set the Supabase values in `backend/.env`:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_ANON_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
```

Then start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

The service exposes interactive API documentation at `/docs` when running locally.

### 3. Start the frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm install
```

Create `frontend/.env` with:

```env
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=your_supabase_project_url
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
```

Start the development server:

```bash
npm run dev
```

Keep the Supabase service-role key on the backend only. Never place it in a `VITE_*` variable or expose it to browser code.

## Optional speech providers

Manual entry remains available without third-party speech credentials.

Configure one or both provider keys in `backend/.env` if you want to test server-side transcription:

```env
SARVAM_API_KEY=your_sarvam_api_key
GROQ_API_KEY=your_groq_api_key
# Optional; defaults to whisper-large-v3-turbo
GROQ_STT_MODEL=whisper-large-v3-turbo
```

Provider access, quotas, pricing, language support, and transcription quality depend on the provider account and model. Benchmark providers on the same representative audio samples before selecting one for a live demo. Do not interpret the adapter's confidence value as a calibrated probability of transcript correctness.

## API surface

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
| `GET` | `/metrics` | Prometheus exposition metrics |

Authenticated endpoints require a valid user identity and store membership.

## Tests

From the repository root:

```bash
cd backend
pytest -q
```

## Honest scope and next steps

Reqvia is an active prototype. The current implementation deliberately favours transparent, testable behaviour over unsupported claims.

- Product extraction currently uses deterministic aliases and rules; it is not an embedding-based or large-language-model product-matching system.
- Demand grouping is based on normalized product text and aliases; ambiguous product variants may need human correction.
- The priority score is a heuristic derived from recorded request counts and recent activity. It is not a trained demand forecast, an inventory optimizer, or a guarantee that an item should be ordered.
- The assistant is deterministic and rule-based. Its answers are grounded in the store's saved demand summary; it is not a general-purpose LLM agent.
- Speech confidence is a review signal, not a calibrated measure of correctness.
- Reliable trend comparisons require enough correctly timestamped request history.
- Production deployment, provider benchmarking, and real-store evaluation must be completed and verified before being claimed.

### Planned validation

- Evaluate transcription quality on representative English, Hindi, Kannada, and code-mixed retail audio.
- Measure product extraction accuracy against a labelled set of real customer requests.
- Test store isolation with multiple authenticated test accounts.
- Compare demand signals with retailer feedback and actual replenishment outcomes.
- Validate the full hosted deployment and monitor API reliability under realistic usage.

---

## Project status

Reqvia is being developed as a practical retail decision-support tool: small enough for neighbourhood stores to use, transparent enough for retailers to question, and structured to improve as real request data is collected.

**Built with a simple principle: every customer request is a signal worth capturing.**
