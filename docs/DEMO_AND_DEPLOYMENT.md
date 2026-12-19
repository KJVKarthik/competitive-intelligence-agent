# Hackathon walkthrough

## 4-minute demo

1. Open the Overview and show the simulated-data badge, five distinct matched variants and two competitors. Explain that every displayed price and review is intentionally synthetic in this scenario.
2. Open Product Comparison. Explain same-variant matching, the deterministic regular-price gap and separate conditional bank offer.
3. Open Price Intelligence and run a demo scan. The first new scan introduces a substantial iPhone 15 price reduction on Flipkart; look for the new alert and show the two price observations.
4. Open Customer Sentiment. Filter negative marketplace themes. Inspect delivery complaints and their timestamps. The sentiment rule uses ratings; theme extraction uses keyword matches.
5. Open Market Opportunities. Explain how a lower priced competitor's marketplace-wide delivery complaints combine into a delivery-differentiation hypothesis. Open evidence to show price and review observations. Explain confidence as a qualitative heuristic.
6. Ask "What opportunities should we investigate?" and show the evidence-grounded response. With an explicitly authorized LLM key, enable model synthesis and compare its structured interpretation.
7. Generate a report, inspect it and download the Markdown briefing.

## Data and integration boundaries

- Default demo data is synthetic, reproducible and persisted in SQLite. The seed creates 70 price observations and 50 reviews across 10 listings; scans advance the simulated observation date.
- Live mode starts with the tracked catalog and no invented prices or reviews. Add observations through `POST /api/v1/import` or a configured, authorized normalized JSON feed. `data/sample/import-example.json` is synthetic and intended exclusively for demo mode.
- Amazon India currently documents Creators API as the successor to PA-API. Flipkart documents registered-affiliate product APIs. Verify your account's license and data retention permissions before connecting either service to a competitive intelligence project. See [Amazon documentation](https://affiliate-program.amazon.in/creatorsapi/docs/en-us/paapiv5-deprecation) and [Flipkart documentation](https://affiliate.flipkart.com/api-docs/af_overview.html).
- Optional [Brave Search](https://api-dashboard.search.brave.com/documentation/services/web-search) is a source-discovery tool. Search snippets are leads; they are not automatically accepted as observations.
- The optional LLM integration follows [structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat). The server verifies returned evidence identifiers against supplied records. Model claims should be checked against the linked evidence; the baseline runs without an API key.

## Configure Supabase

1. In a dedicated Supabase project, run the two SQL migrations in `database/migrations` in filename order, using its SQL editor or migration workflow.
2. Copy the PostgreSQL connection string from the project's Connect dialog. Use its SSL-required direct or session pooler connection string as `DATABASE_URL` in the backend `.env`. Keep it private. Apply the RLS migration before using an exposed Supabase schema. See [Supabase API security](https://supabase.com/docs/guides/api/securing-your-api).
3. Start with `DATA_MODE=demo` on the dedicated database to validate the demo, or use `DATA_MODE=live` for a clean observation set. The selected mode filters data and records provenance.
4. Restart the backend; inspect `/api/v1/settings` for the active database type and run the smoke test.

## Deployment preparation

An optional multi-stage Dockerfile builds React and serves the frontend and API from one origin. Docker is not required for development. The build/run commands below are for a future authorized deployment; no public service is provisioned.

```bash
docker build -t marketintel-ai .
docker run --rm -p 127.0.0.1:8000:8000 --env-file .env -e APP_ENV=production -e APP_SERVE_FRONTEND=true marketintel-ai
```

Set a strong `APP_ACCESS_TOKEN` before using production mode. Enter it in Settings on the dashboard. Use HTTPS and a private deployment with controlled access. Store persistent observations in Supabase or mount a dedicated SQLite data volume for a single-instance demo. Never put database or provider keys in Vite variables.

## Judge questions

- Product matching: canonical brand/model identifier + exact RAM/storage, with independent marketplace listing IDs.
- Price comparison: integer paise storage, deterministic arithmetic, explicit availability and conditional offers.
- Agent architecture: collection → relational history → change and theme analysis → multi-signal strategic rules → evidence-grounded model synthesis (optional) → alert, dashboard, report.
- Reliability: transaction-based ingestion, unique observation/review IDs, explicit source/timestamp and separate demo/live data modes.
- Current dependencies: verified marketplace access, Supabase credentials and an authorized LLM account are needed to demonstrate actual provider requests.
