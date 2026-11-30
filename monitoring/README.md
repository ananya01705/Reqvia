# Reqvia observability

The API exposes Prometheus metrics at `/metrics`. The optional Compose
`observability` profile starts Prometheus and Grafana and provisions the
Prometheus data source and Reqvia overview dashboard automatically.

From the repository root:

```bash
docker compose --profile observability up --build
```

Open:
- Reqvia API: http://localhost:8000/api/health
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

Grafana's local-development default is username `admin` and password
`reqvia-local-only`. Change these before using the stack beyond a local
development machine by setting `GRAFANA_ADMIN_USER` and
`GRAFANA_ADMIN_PASSWORD` in the shell or a root `.env` file. Do not
commit credentials.

Prometheus scrapes the API over the Compose network at `backend:8000`.
The dashboard currently visualizes request rate, 5xx rate, route-level
request rate, p95 latency and response rates by status.

This is local observability, not production alerting or a security audit.
The API metrics currently contain process-lifetime counters/histograms and
do not yet measure database pool health, speech-provider latency, or
business-level request capture outcomes.
