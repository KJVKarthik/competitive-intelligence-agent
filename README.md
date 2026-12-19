# MarketIntel AI

Evidence-grounded e-commerce competitive intelligence platform. Includes a relational observation store, price and review analysis, multi-signal opportunity detection, alerts, evidence-grounded questions, reports, and an optional structured LLM provider.

> The default demo runs without paid services and labels all generated observations as simulated. Live mode accepts verified imports or a configured authorized feed; it does not invent observations.

## Requirements

- Python 3.11+
- Node.js 20+
- npm 10+

## Run locally

From the project root, open two terminals.

```bash
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API docs are at http://localhost:8000/docs and health is at http://localhost:8000/health.

On a fresh teammate's machine, run `python3 -m venv .venv` first. For a reproducible frontend install use `npm ci` inside `frontend/`. The first server startup creates and seeds the local SQLite database automatically.

## Configuration

For a hosted public preview, `render.yaml` declares a free Docker web service using a fixed synthetic catalog. Demo scans, questions, alerts and reports run through the backend. Catalog editing and external imports remain available on a local or token-protected deployment. A free instance uses temporary storage; its observations and history reset when it restarts.

Copy `.env.example` to `.env` in the project root. The defaults are ready for the local demo. Set `DATA_MODE=live` to use verified records. Set `DATABASE_URL` to an authorized Supabase PostgreSQL connection after applying both migrations. Optional `LLM_API_KEY`, `LLM_MODEL`, `BRAVE_API_KEY`, `PERMITTED_FEED_URL`, and `PERMITTED_FEED_TOKEN` enable external adapters. Keep these values server-side. `APP_ACCESS_TOKEN` protects API routes when set.

The full frontend uses `GET /api/v1/workspace`. Other key operations are `/products`, `/competitors`, `/import`, `/scans`, `/ask`, `/alerts/{id}`, `/reports`, `/sources/search`, `/settings` and `/evidence/{id}`. See Swagger for schemas and methods.

## Tests

```bash
source .venv/bin/activate
pytest backend/tests -q
cd frontend && npm run build
```

## Architecture

- `backend/`: API routes, settings, schemas, and services.
- `frontend/`: responsive business-intelligence dashboard.
- `database/migrations/`: relational schema and Supabase access restrictions.
- `data/sample/`: clearly labelled example import payload.
- `docs/`: architecture, API contracts, team responsibilities, and progress.

See [development progress](docs/DEVELOPMENT_PROGRESS.md), [demo and deployment guide](docs/DEMO_AND_DEPLOYMENT.md), and [team responsibilities](docs/TEAM_RESPONSIBILITIES.md).
