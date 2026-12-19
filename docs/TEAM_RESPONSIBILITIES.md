# Team responsibilities and module contracts

| Member | Ownership | Primary boundary |
|---|---|---|
| 1 | Frontend | `frontend/src`; consumes documented JSON APIs |
| 2 | Backend | FastAPI routes, schemas, validation, service orchestration |
| 3 | Collection & matching | Source adapters and normalized product-match results |
| 4 | AI intelligence | Structured, evidence-linked interpretations and recommendations |
| 5 | Database | Supabase schema, migrations, indexes, access policies |
| 6 | Integration & QA | End-to-end tests, deployment, demo workflow, release checks |

## API contract

- `GET /health`: service readiness.
- `GET /api/v1/dashboard`: labelled demo metrics, price trend, and insight cards.
- `GET /api/v1/workspace`: unified comparison, review, insight, alert, trend and scan data.
- `POST /api/v1/import`: validated normalized observations and reviews; `/scans` runs the active collection adapter.
- `POST /api/v1/competitors` and `/products`: register catalog entries; `PATCH /{id}` pauses or resumes.
- `POST /api/v1/ask`: evidence-grounded analysis, with explicitly requested optional model synthesis.
- `GET` and `POST /api/v1/reports`: inspect saved briefings and generate a new briefing.
- `PATCH /api/v1/alerts/{id}`: acknowledge or reopen an alert.
- OpenAPI contract: `GET /openapi.json`; interactive docs: `/docs`.

Shared rules: schema changes require migration review; API changes update OpenAPI consumers; every factual intelligence object in later phases must reference source URL, observation time, and evidence identifiers.
