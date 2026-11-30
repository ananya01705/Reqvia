# Reqvia — Development Setup, Deployment & Testing Guide

## 1. Repository Structure

```
Reqvia/
├── backend/
│   ├── app/
│   │   ├── core/          # Settings & environment config
│   │   ├── schemas/       # Pydantic request/response models
│   │   ├── services/      # Speech abstraction, extraction, demand summary
│   │   └── main.py        # FastAPI entrypoint & routes
│   ├── tests/             # Pytest verification suite
│   ├── .env.example
│   └── requirements.txt
├── docs/
│   ├── architecture.md
│   ├── database-schema.md
│   ├── schema.sql
│   ├── speech-evaluation-plan.md
│   └── setup-and-testing.md
├── frontend/
│   ├── src/
│   │   ├── components/    # Interactive UI sections
│   │   ├── data/          # Sample foundation data & types
│   │   └── App.tsx
│   ├── .env.example
│   ├── package.json
│   └── vercel.json
└── README.md
```

---

## 2. Development Setup Checklist

### Backend (Python 3.11+)
1. Open terminal in `backend/`:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` (no paid API keys needed for the local foundation).
3. Start the API server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
4. Verify health check at `http://localhost:8000/api/health`.

### Frontend (Node 20+ / npm)
1. Open terminal in `frontend/`:
   ```bash
   npm install
   ```
2. Copy `.env.example` to `.env`:
   ```env
   VITE_API_BASE_URL=http://localhost:8000
   ```
3. Start the dev server:
   ```bash
   npm run dev
   ```
4. Open `http://localhost:5173`.

---

## 3. Environment Variables

### Backend (`backend/.env`)
| Variable | Required Now? | Purpose |
| :--- | :--- | :--- |
| `APP_ENV` | Optional (`local`) | Environment name |
| `CORS_ORIGINS` | Optional | Comma-separated allowed frontend URLs |
| `SPEECH_PROVIDER` | Optional (`mock`) | Active STT adapter (`mock`, `whisper`, `ai4bharat`, `bhashini`) |
| `SUPABASE_URL` | Later phase | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Later phase | Backend-only secret (NEVER put in frontend) |
| `DATABASE_URL` | Later phase | Direct Postgres connection string if needed |
| `OPENAI_API_KEY` | Later phase | Only if Whisper API is chosen |
| `BHASHINI_API_KEY` | Later phase | Only if Bhashini is chosen |

### Frontend (`frontend/.env`)
| Variable | Required Now? | Purpose |
| :--- | :--- | :--- |
| `VITE_API_BASE_URL` | Yes (`http://localhost:8000`) | FastAPI backend URL |
| `VITE_SUPABASE_URL` | Later phase | Supabase project URL |
| `VITE_SUPABASE_ANON_KEY` | Later phase | Public anon key (safe for browser with RLS) |

---

## 4. Deployment Plan (Free / Low-Cost)

1. **Frontend -> Vercel:**
   - Connect GitHub repo `ananya01705/Reqvia`, set Root Directory to `frontend`.
   - Build command: `npm run build`, Output directory: `dist`.
   - Set `VITE_API_BASE_URL` to your deployed FastAPI URL.
2. **Backend -> Render / Railway / Fly.io:**
   - Root Directory: `backend`.
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   - Set `CORS_ORIGINS` to your Vercel URL.
3. **Database -> Supabase Free Tier:**
   - Run `docs/schema.sql` in the Supabase SQL Editor.

---

## 5. Cost Risks & Guardrails

- **Paid STT APIs:** Whisper API charges per audio minute; accidental looping or unauthenticated endpoints can run up bills. Always enforce auth + audio duration limits (e.g., max 20s) before enabling paid STT.
- **Self-hosted AI4Bharat:** Running large PyTorch models requires GPU or high-RAM instances, which are NOT free. Prefer Bhashini free tier or gated/short-clip API usage first.
- **Vercel / Render Free Tiers:** Render free tier sleeps after 15 minutes of inactivity (first request takes ~30s cold start). Plan for a graceful loading state in the UI.
- **No Google Cloud Billing Required:** Nothing in this stack requires GCP billing.

---

## 6. Testing & Quality Checklist

- [ ] **Frontend Build:** `npm run build` completes with zero TypeScript or Vite errors.
- [ ] **Backend Startup:** `uvicorn app.main:app` boots cleanly.
- [ ] **API Health Check:** `GET /api/health` returns `200 OK` with provider status.
- [ ] **Pytest Suite:** `pytest` passes all unit/contract tests in `backend/tests/`.
- [ ] **Database Connectivity (Later Phase):** Backend connects to Supabase Postgres and executes a read query.
- [ ] **Auth & Store Isolation (Later Phase):** Store A JWT cannot read/write Store B rows (verified via RLS test).
- [ ] **Speech Provider Evaluation (Later Phase):** Run 15–30 sample clips across Whisper, AI4Bharat, and Bhashini.
- [ ] **Error Handling:** Frontend handles backend-offline and low-confidence transcript states gracefully.

## Wispr Flow MCP authorization discovery

Reqvia provides an authenticated diagnostic that attempts MCP initialization and, on an HTTP 401 challenge, probes protected-resource and authorization-server metadata endpoints. It does not initiate browser OAuth, register a client, acquire/store tokens, execute discovered tools, or forward customer transcripts. This is discovery only; don't claim a live integration until authorization is implemented and verified.

In backend/.env:
```env
WISPRFLOW_ENABLED=true
WISPRFLOW_MCP_URL=https://api.wisprflow.ai/connect/mcp
WISPRFLOW_ACCESS_TOKEN=
```

The optional bearer-token setting is for a credential explicitly issued for this backend integration, if supported by the provider. Do not reuse ChatGPT connector credentials or copy browser session tokens. OAuth login and token storage are not implemented in this scaffold.

Call GET /api/integrations/wisprflow while authenticated to view metadata discovery results and status.


## Experimental Wispr Flow OAuth PKCE scaffold

This branch adds start/callback/status/disconnect endpoints and PKCE/state handling. Configure `WISPRFLOW_OAUTH_CLIENT_METADATA_URL` and `WISPRFLOW_OAUTH_REDIRECT_URI` with a provider-supported public client metadata document and exact callback URL before testing. Pending state and tokens are stored in process memory only: tokens are lost on restart; do not deploy multi-worker or treat this as production-ready. Client metadata and provider compatibility remain to be verified. It does not forward transcripts or invoke MCP tools.
