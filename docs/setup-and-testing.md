# Reqvia setup and verification

## Requirements
- Python 3.11+
- Node.js 20+
- A Supabase project for authentication and persistence
- Optional Sarvam or Groq API key for server-side audio transcription

## 1. Backend
```bash
cd /workspaces/Reqvia/backend
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
``

## 2. Frontend
```bash
cd /workspaces/Reqvia/frontend
npm install
cp .env.example .env
npm run dev
``
Open the Vite URL printed in the terminal.

## 3. Supabase (required for login and saved data)
1. Run `docs/schema.sql` in the Supabase SQL Editor.
2. Run `docs/migrations/002_reqvia_intelligence.sql` after the base schema.
3. Set backend `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_ANON_KEY`.
4. Set frontend `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`.
5. Never put service-role or speech-provider keys in frontend variables.

## 4. Optional speech providers
- Set `SARVAM_API_KEY` for Saaras v4 code-mixed transcription.
- Set `GROQ_API_KEY` for Groq Whisper transcription.
- The browser speech recognition option and manual text entry remain available as fallbacks. Browser speech availability depends on browser/device support.
- The frontend limits cloud-provider recordings to 25 seconds. The backend caps uploads at 10 MB.
- Speech provider calls may incur usage or account-plan charges. Verify current plan limits before enabling keys.

## 5. Verification
From `backend/`:
```bash
pytest -q
PYTHONPATH=. python -c "from app.main import app; print('Reqvia API import successful')"
``
From `frontend/`:
```bash
npm run build
``

## 6. Functional test sequence
1. Create a Supabase account and complete store onboarding.
2. Save manual customer requests for different products and pack sizes.
3. Correct one transcript and confirm the review status updates.
4. Open Demand Intelligence and verify counts match the requests you entered.
5. Ask Reqvia a question about rising demand; confirm the answer cites only stored data.
6. Create a second test account/store and verify its history and insights are isolated.
7. Add one speech provider key to the backend only, record a short clip, review the transcript, and save it.
8. Check `/metrics` for HTTP counters and latency histograms.

## Known boundaries
- The assistant is deterministic and evidence-grounded; it is not an LLM chat model.
- Product normalization uses a small curated alias list; unfamiliar phrases are flagged for review.
- Demand priority is a transparent heuristic, not a trained demand forecast.
- STT confidence is not calibrated across providers; Groq currently returns a conservative review signal.
- Deployment and cross-store security tests must be completed against the actual configured services before a production claim.
