# Phase 2 — Functional Sanity Testing

Adds module-wise suites, visual UI/API workflows, trusted Python/Pytest scripts, screenshots for UI cases, and application/module GO/NO-GO/CONDITIONAL GO.

## Start
Use the project virtual environment. Install/update packages with `pip install -r requirements.txt`, then run `playwright install chromium`.

Terminal 1: `uvicorn sanity_app.main:app --reload`
Terminal 2: `streamlit run dashboard_phase2.py`
API docs: `http://127.0.0.1:8000/docs`

Register applications in the Application Registry first. In Phase 2 create a suite per module, add test cases, then run all suites for that application.

## Existing SQL Server database
Back up your database, then execute `sql/phase2_migration.sql`. SQLAlchemy create_all creates new tables but does not add columns to existing SQL Server tables. Fresh SQLite databases are created from the ORM models automatically.

## Visual step examples
- navigate: `{"url":"/login"}`
- click: `{"selector":"button[type=submit]"}`
- fill: `{"selector":"#email","value":"qa@example.com"}`
- expect_visible: `{"selector":"#dashboard"}`
- expect_text: `{"selector":"h1","expected":"Welcome"}`
- API request: `{"method":"GET","url":"https://host/api/items"}`
- API status assertion: `{"expected":200}`
- JSON assertion: `{"json_path":"status","expected":"ok"}`

The API accepts multiple ordered steps per visual test case. The initial Streamlit builder currently saves one action per case; multi-row visual editing is a planned UI enhancement.

## Python scripts and security
Python test cases execute Pytest in a child process with a 45-second timeout. This is arbitrary code execution, not a hardened sandbox. Only trusted, reviewed administrator-authored scripts may be stored or run. Do not expose this capability to untrusted users or internet-facing tenants. Production requires isolated containers, restricted network access, non-privileged accounts, CPU/memory limits and approval controls.

## Current boundaries
- Login actions are supported through selectors, but credential vault, MFA and SSO integrations are not included.
- Runs are synchronous; production should move them to a job queue/worker.
- The legacy Phase 1 smoke-test runner has been removed. Phase 2 runs functional UI/API test cases.
- The dashboard visual authoring UI currently creates one action per case; the REST API supports multiple ordered steps.

Existing SQLite database: run `python scripts/migrate_sqlite_phase2.py` before restarting the API. Existing SQL Server database: execute `sql/phase2_migration.sql` after taking a backup.
