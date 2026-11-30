# Deployment checklist

## Before deploying
1. Create/configure Supabase and run `docs/schema.sql`, then `docs/migrations/002_reqvia_intelligence.sql`.
2. Verify login, store onboarding and store-scoped request CRUD locally.
3. Set backend secrets in the hosting provider dashboard; do not commit actual keys.
4. Set `CORS_ORIGINS` to the exact deployed frontend origin(s).

## Backend (Render-compatible)
The root `render.yaml` describes a Python web service rooted at `backend/`. Create the service from the repository and add the requested secret environment variables in the hosting dashboard. The health check is `/api/health`.

## Frontend (Vercel)
- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variables: `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
- Keep the Supabase service-role key and speech-provider keys out of Vercel frontend variables.

## Post-deployment verification
- Open `/api/health` and confirm Supabase is configured and connected.
- Sign up two separate test accounts and create a different store for each.
- Confirm each account can only view its own request history and analytics.
- Test manual capture, correction, and analytics with several requests.
- Test Sarvam/Groq only after setting their backend API keys; provider outages must leave manual entry usable.
- Check `/metrics` for Prometheus counters and latency histograms.
- Run a labelled audio benchmark before making language-accuracy claims.

Deployment is not complete until these checks pass on the deployed services.
