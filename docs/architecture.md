# Reqvia — Technical Architecture

> **Status Legend**
> - **Implemented (Foundation):** Present in this repository right now and runnable locally.
> - **Planned (Next Phases):** Designed and documented here, to be built in subsequent milestones.

---

## 1. Product Overview

**Reqvia** is a multilingual, voice-first customer-demand intelligence platform built for grocery and *kirana* retailers in India (with an architecture designed to expand to other retail categories later).

### Core Workflow
1. **Customer Ask:** A shopper asks for an item that is out of stock or not carried.
2. **Voice Capture:** The shopkeeper taps record on their phone/browser to capture the request.
3. **Speech-to-Text (STT):** Audio is transcribed via a provider-independent speech layer.
4. **Product Extraction:** Product name, brand, pack size/unit, and quantity are extracted from the transcript.
5. **Demand Grouping:** Similar requests (e.g., *"Aashirvaad atta 5kg"*, *"Ashirwad wheat flour 5 kilo"*) are normalized and grouped.
6. **Stocking Insights:** The shopkeeper sees ranked demand trends to decide what to stock next.

---

## 2. High-Level System Architecture

```
+-----------------------------------+       HTTPS / JSON       +-----------------------------------+
|  Frontend (React + Vite + TS)     | <----------------------> |  Backend (Python + FastAPI)       |
|  - Tailwind CSS + Recharts        |                          |  - Pydantic validation            |
|  - Deployed on Vercel             |                          |  - Speech Provider Abstraction    |
|  - Supabase Auth (Anon Key ONLY)  |                          |  - Extraction & Grouping Engine   |
+-----------------+-----------------+                          +-----------------+-----------------+
                  |                                                              |
                  | Supabase Auth JWT                                            | Service Role / Postgres
                  v                                                              v
        +----------------------------------------------------------------------------------+
        |  Supabase Platform (PostgreSQL + Auth + Storage)                                 |
        |  - Row Level Security (RLS) isolates every store's private data                  |
        +----------------------------------------------------------------------------------+
```

### Confirmed Capabilities vs. Assumptions
- **Confirmed (in this foundation):**
  - FastAPI backend scaffold with Pydantic v2 schemas, CORS, `/api/health`, `/api/speech/providers`, `/api/speech/simulate`, `/api/demand/summary`.
  - React + Vite + TypeScript + Tailwind CSS + Recharts interactive foundation studio.
  - Complete PostgreSQL + RLS SQL schema in `docs/schema.sql`.
- **Assumptions / Planned:**
  - Live Supabase project credentials, Vercel deployment, and Python hosting (e.g., Render / Railway / Fly.io) are not yet provisioned.
  - External STT providers (OpenAI Whisper, AI4Bharat, Bhashini) require evaluation and API/compute setup before production integration.

---

## 3. Component Breakdown

### 3.1 Frontend / Backend Communication
- **Implemented (Foundation):**
  - The React app reads `VITE_API_BASE_URL` (defaulting to `http://localhost:8000` locally).
  - Requests use standard `fetch` with JSON payloads; FastAPI enables CORS for configured origins (`CORS_ORIGINS`).
  - If the backend is offline, the interactive UI gracefully indicates disconnected status and allows local sandbox preview.
- **Planned:**
  - Authenticated requests will attach the user's Supabase JWT (`Authorization: Bearer <access_token>`) so FastAPI can verify the caller's `user_id` and `store_id`.

### 3.2 Supabase Integration
- **Implemented (Foundation):**
  - Environment variable placeholders (`VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` on frontend; `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL` on backend).
  - Complete relational schema + RLS policies in `docs/schema.sql`.
- **Security Rule:**
  - **NEVER** put `SUPABASE_SERVICE_ROLE_KEY` in `frontend/` code or `VITE_*` variables. Only the public `anon` key belongs in the browser.
- **Planned:**
  - Supabase Auth email/phone OTP login for shopkeepers.
  - Supabase Storage private bucket (`voice-recordings`) for optional audio retention with signed URLs.

### 3.3 Speech-Provider Abstraction
- **Implemented (Foundation):**
  - `backend/app/services/speech_base.py` defines an abstract `SpeechProvider` interface (`transcribe`, `detect_language`, `health_check`).
  - Includes a zero-cost `MockLocalSpeechProvider` for offline testing and stub adapters for `OpenAI Whisper`, `AI4Bharat`, and `Bhashini`.
- **Planned:**
  - Benchmarking all three providers on identical English, Hindi, Kannada, and code-mixed audio samples (see [speech-evaluation-plan.md](./speech-evaluation-plan.md)).

### 3.4 Product Extraction Pipeline
- **Implemented (Foundation):**
  - Rule-based preview extractor in `backend/app/services/extraction.py` demonstrating normalization of product name, quantity/unit, and category from sample transcripts.
- **Planned:**
  - Multilingual entity extraction (handling transliterated Indian brands and units like *pao*, *kilo*, *packet*, *litre*) using lightweight NLP or LLM-assisted fallback with strict Pydantic output validation.

### 3.5 Demand-Grouping Pipeline
- **Implemented (Foundation):**
  - Sample grouped demand summary endpoint (`/api/demand/summary`) powering the Recharts dashboard.
- **Planned:**
  - Fuzzy + phonetic/embedding normalization per `store_id` so spelling/pronunciation variants map to one canonical `products` entry and increment `demand_groups`.

### 3.6 Authentication & Store Isolation
- **Planned:**
  - Every shopkeeper authenticates via Supabase Auth (`auth.users`), linked to `user_profiles` and `stores`.
  - PostgreSQL Row Level Security (RLS) ensures `store_id` from the authenticated user's profile matches the row's `store_id`. Store A can never read or write Store B's requests or demand insights.

### 3.7 Deployment Architecture
- **Frontend:** Vercel (static Vite build from `frontend/dist`, SPA routing via `frontend/vercel.json`).
- **Backend:** Separate Python-compatible host (Render free/starter web service, Railway, or Fly.io) running `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
- **Database:** Supabase managed PostgreSQL (Free tier supports 500 MB database, 50,000 monthly active users).

### 3.8 Monitoring Architecture (Later Phase)
- **Planned:**
  - Expose `/metrics` on FastAPI using `prometheus-client` (tracking request latency, STT provider error rates, extraction confidence distribution).
  - Scrape with Prometheus and visualize in Grafana dashboards.
  - Not installed in this foundation phase to keep dependencies minimal.
