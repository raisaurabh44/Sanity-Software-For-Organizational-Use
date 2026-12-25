# Phase 3 — Intelligent Regression & Release Quality

## Features in this implementation
- Selective regression execution: critical cases, previously failed cases, and cases belonging to changed modules.
- OpenAPI JSON-based test generation for safe GET endpoints without path parameters.
- Baseline/candidate run comparison: new failures, recovered tests, persistent failures and newly added passing tests.
- Explainable rule-based failure diagnostics for common HTTP, timeout, connectivity, assertion and UI locator failures.
- Deployment webhook that authenticates with `WEBHOOK_TOKEN` and runs selected regression cases.
- Streamlit Phase 3 control center.

## Start

After extracting the Phase 3 package, activate the project's virtual environment and run:

```powershell
pip install -r requirements.txt
playwright install chromium
```

For SQLite after Phase 2:

```powershell
python scripts/migrate_sqlite_phase3.py
```

For an existing SQL Server database, back it up and run `sql/phase3_migration.sql`.

Start API:

```powershell
uvicorn sanity_app.main:app --reload
```

Start dashboard in another terminal:

```powershell
streamlit run dashboard_phase3.py
```

## API endpoints
- `POST /phase3/generate/openapi`
- `POST /phase3/regression/run/{application_id}`
- `POST /phase3/deployment/{application_id}` (requires `X-Webhook-Token`)
- `POST /phase3/compare`
- `POST /phase3/failure-analysis`
- `GET /phase3/history/{application_id}`

## OpenAPI generation payload
Supply a JSON OpenAPI document in the request body with `application_id`, `module_name`, `suite_name` and `document`. The generator currently creates read-only GET checks only, skips templated paths, and expects the configured application's base URL to serve the routes. Review generated cases and expected status codes before making them mandatory release gates.

## Regression selection
A test is selected if it is critical, failed in the most recent completed run, or belongs to a module named in `changed_modules`. If there is no prior run, critical and changed-module tests can still be selected. A deployment with no selected cases returns HTTP 400 rather than silently reporting GO.

## Security and limitations
- The current failure analysis is rule-based and explainable, not an LLM root-cause detector.
- The OpenAPI generator is deterministic, not generative AI. It does not infer business workflows or safely create/update/delete data.
- Deployment webhook uses the existing shared webhook token. Use a long random secret and HTTPS; rotate the example token before exposure.
- The deployment endpoint executes synchronously and can time out for large suites. Production should move execution to a queue/isolated workers.
- Python test execution remains arbitrary code execution and must be restricted to trusted, reviewed scripts. Use isolated containers, least privilege, network restrictions and resource limits in production.
- Build comparison requires both runs to contain `test_case_id` results. Only functional test results with case IDs are compared; legacy smoke-test results are not part of this workflow.
- Smart locator healing and LLM-backed generation/diagnosis are extension points, not claimed as completed capabilities in this build.
