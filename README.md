# Reqvia

Multilingual, voice-first customer-demand intelligence platform for grocery and *kirana* retailers in India.

## Repository Layout
- `frontend/`: React + Vite + TypeScript + Tailwind CSS + Recharts interactive foundation studio (Vercel-ready)
- `backend/`: Python + FastAPI + Pydantic API with provider-independent speech abstraction
- `docs/`: Architecture, Supabase PostgreSQL + RLS schema, speech evaluation plan, and setup/testing guides

## Quick Start (Local Foundation)

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. See [docs/setup-and-testing.md](docs/setup-and-testing.md) for full details.
