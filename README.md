# Reqvia

**Multilingual retail demand intelligence for kirana and grocery retailers.**

Reqvia captures customer requests (voice or manual), extracts product details, groups repeated demand, and presents explainable stocking signals based on a store's own recorded requests.

## Product workflow
1. Capture a customer request through audio transcription or manual entry.
2. Review and correct the transcript before saving.
3. Extract a canonical product label and category.
4. Store the request under the authenticated retailer's store.
5. Analyze request frequency, recent-vs-previous 7-day demand, review flags and a transparent priority score.

## Stack
- Frontend: React, Vite, TypeScript, Tailwind, Recharts-ready UI
- Backend: Python 3.11+, FastAPI, Pydantic
- Data/auth: Supabase Auth + PostgreSQL REST + Row Level Security
- Speech adapters: Sarvam Saaras v4 and Groq Whisper API (optional); manual entry always available
- Monitoring: Prometheus-compatible `/metrics`

## Local setup
### Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```
### Frontend
```bash
cd frontend
npm install
# Set VITE_API_BASE_URL, VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in .env
npm run dev
```

## Supabase setup
1. Create a Supabase project.
2. Run the existing `docs/schema.sql` in SQL Editor.
3. Run `docs/migrations/002_reqvia_intelligence.sql` in SQL Editor.
4. Set backend `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_ANON_KEY`.
5. Set frontend `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`. Never expose the service-role key to frontend code.

## Optional speech providers
Set one or both keys in the backend environment:
- `SARVAM_API_KEY` for Sarvam Saaras v4 (code-mixed speech mode).
- `GROQ_API_KEY` for Groq's OpenAI-compatible audio transcription endpoint. Model defaults to `whisper-large-v3-turbo`; change with `GROQ_STT_MODEL` if needed.

The keys are never sent to the browser. Without either key, manual entry remains fully usable. Provider availability, quotas, pricing and model language accuracy must be verified against the provider account and benchmarked on the same local test clips before a competition demo. Do not claim measured accuracy without a labelled evaluation set.

## API
- `GET /api/health`
- `GET /api/speech/providers`
- `POST /api/speech/transcribe` (authenticated multipart upload)
- `POST /api/requests/process-transcript` (authenticated)
- `GET /api/requests` (authenticated, store-scoped)
- `PATCH /api/requests/{id}/correct` (authenticated)
- `GET /api/demand/intelligence` (authenticated, actual stored requests only)
- `GET /metrics` (Prometheus exposition)

## Important limitations
- Demand grouping is deterministic and currently uses canonical text aliases, not an embedding model.
- The demand score is a transparent heuristic, not a trained forecast or causal stocking recommendation.
- Trend compares the latest 7 days with the preceding 7 days; it needs correctly timestamped real request history.
- Speech confidence from provider adapters is a routing/review signal, not a calibrated probability of transcript correctness.
- Deployment requires configured Supabase credentials and a hosted backend/frontend. No deployment is claimed by this repository update.

## Tests
```bash
cd backend
pytest -q
```
