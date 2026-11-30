# Reqvia Architecture

## Product goal
Convert in-store customer requests into store-specific, explainable demand signals that help small retailers decide what to monitor and potentially stock.

## Runtime flow
Browser audio/manual input -> FastAPI -> optional Sarvam/Groq STT -> transcript review -> deterministic product extraction -> Supabase request persistence -> per-store demand aggregation -> retailer dashboard.

## Components
- **Speech:** server-side Sarvam Saaras v4 and Groq Whisper adapters; API keys stay in backend environment. Manual input is always available.
- **Extraction:** deterministic brand/product alias rules; low-confidence unknown products enter review.
- **Storage:** Supabase Auth identity is verified; backend resolves the store membership and writes only with that store_id. SQL RLS policies enforce store isolation for user-scoped access.
- **Analytics:** groups canonical product labels from actual request history. Reports 7-day vs previous 7-day counts, review count and a transparent heuristic score. Empty stores show no-data, never fabricated sample metrics.
- **Monitoring:** Prometheus HTTP counters and latency histogram at `/metrics`.

## Security
- Frontend contains only Supabase anon key.
- Service-role key and speech-provider keys are backend-only secrets.
- Every request/analytics endpoint requires verified identity and store membership.
- Request update and list operations filter by store_id.
- Audio uploads are limited to 10 MB and supported MIME types; audio is processed in memory and not persisted by this API.

## Current limitations
- No semantic embeddings, trained forecasting or inventory/ERP integration yet.
- Sarvam/Groq adapters require real keys and account quota; tests should use mocked HTTP responses or no-key paths.
- Provider confidence is not calibrated.
- A multi-store adversarial RLS test and hosted deployment smoke test are still required before calling the product production-ready.
