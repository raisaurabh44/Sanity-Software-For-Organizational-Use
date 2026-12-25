# Automated Functional Testing & GO/NO-GO Platform (Phases 2–3)

This package manages registered applications, module-level functional UI/API tests, regression selection, OpenAPI-based test generation, build comparison and rule-based failure diagnostics.

**The former Phase 1 smoke-test feature has been removed.** The package no longer contains the smoke runner, browser smoke checks, homepage/API health smoke execution, or the Phase 1 deployment smoke webhook. The application registry remains as the shared setup required by Phases 2 and 3.

## Requirements
- Windows 10/11
- Python 3.10+
- 8 GB RAM is sufficient for the lightweight local workflow
- SQL Server is supported; SQLite is the default for local setup

## Install on Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium
```

## Start the backend and dashboards

Terminal 1:
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn sanity_app.main:app --reload
```

Terminal 2 – application registry and execution history:
```powershell
.\.venv\Scripts\Activate.ps1
streamlit run dashboard.py
```

Terminal 3 – Phase 2 functional test authoring and execution:
```powershell
.\.venv\Scripts\Activate.ps1
streamlit run dashboard_phase2.py
```

Terminal 4 – Phase 3 regression and test intelligence:
```powershell
.\.venv\Scripts\Activate.ps1
streamlit run dashboard_phase3.py
```

Register your QA/UAT application in the Application Registry before creating test suites in Phase 2 or using Phase 3 workflows.

## Phase 2
See `README_PHASE2.md`. Supports visual JSON-action and trusted Python/Pytest test authoring, UI/API execution, module decisions and application-level GO/NO-GO. Python test scripts are not run in a hardened sandbox; accept only trusted scripts.

## Phase 3
See `README_PHASE3.md`. Supports selective regression, deterministic OpenAPI read-only GET test generation, build comparison, deployment-triggered regression workflow and rule-based failure diagnostics. It does not currently use an LLM for test generation or diagnosis.

## Automated test report

```powershell
python scripts/run_full_test_report.py
```

Reports are written to `reports/` in Markdown and JSON. Live Phase 2/3 workflows and SQL Server connectivity are reported as NOT RUN unless those integrations are explicitly configured and tested. GO is not declared when required checks remain NOT RUN.

## SQL migrations
- Base schema: `sql/schema.sql`
- Phase 2: `sql/phase2_migration.sql`
- Phase 3: `sql/phase3_migration.sql`

Back up an existing database before applying migrations. SQLite remains the default; set `DATABASE_URL` in `.env` to use SQL Server.

## Security
Use QA/UAT systems you are authorized to test. Keep credentials and `.env` private. Only trusted Python test scripts should be executed; use isolated workers/containers and access controls before production deployment.

## Governance workflow (new)
The separate Governance dashboard and API implement this controlled sequence:

1. **User / Customer** – requestor, customer, purpose and reference are recorded.
2. **Originating System** – source system owner validates the originating record and its traceability.
3. **Rule Engine** – configurable BRF-style rules evaluate the case. Critical failure rejects; non-critical failures return a conditional result for accountable review; no configured rules means human review is required.
4. **Management System** – authorised management approval and documented rationale.
5. **Internal Risk Audit** – risk findings, mitigations and evidence.
6. **External Inspector / Auditor** – independent report reference, findings and evidence.
7. **Legal Obligation & Compliance Closure** – close all mandatory legal/policy obligation records and attach verification evidence before final closure.

Every case automatically receives a mandatory legal-obligation mapping checkpoint for **each of the seven stages**. Add jurisdiction-specific obligations as separate records. A stage cannot be approved until its mandatory obligation checkpoints are closed. Stages are sequentially gated; rejected/returned cases do not silently advance. All stage changes, actors, notes and evidence references are written to an append-style audit event history. API routes are under `/governance`; interactive dashboard is `dashboard_governance.py`.

### Start Governance dashboard
With the API running, open another terminal and run:
```powershell
streamlit run dashboard_governance.py
```

### Rule Engine integration boundary
The included engine is a configurable, deterministic BRF-style rule evaluator. It is **not** a prebuilt connection to a proprietary “Laxium BRF” product. A real integration requires that system's approved API/SDK, authentication method, rule payload/response contract, and vendor permission. Until connected, use the built-in rule JSON and retain human review for unconfigured rules.

### Legal and audit boundary
The software records obligations, evidence, review decisions and audit trails; it does not determine which laws apply or provide legal advice. Compliance owners must configure applicable legislation, regulator requirements, contracts, retention periods and approval authorities for each operating jurisdiction. External inspector/auditor reports must be uploaded to an approved document repository and referenced here; this version stores evidence references/metadata, not a legally certified digital-signature or immutable WORM archive. Enforce role-based access, identity verification, electronic-signature controls, retention, backups and tamper-evident logging before production use.

### Governance API quick start
- `POST /governance/cases` – create a case and seed all seven workflow stages plus mandatory legal mapping checkpoints.
- `GET /governance/cases` and `GET /governance/cases/{id}` – list and inspect.
- `POST /governance/cases/{id}/stages/{stage_name}/transition` – record stage transition.
- `POST /governance/cases/{id}/obligations` – add a jurisdiction-specific obligation.
- `POST /governance/cases/{id}/obligations/{obligation_id}/close` – close with actor and evidence.
- `GET /governance/cases/{id}/report` – retrieve consolidated report and audit trail.

For SQL Server deployments, apply `sql/governance_migration.sql` after backing up the database. For a fresh local SQLite database, SQLAlchemy creates the new tables at API startup.


## Stage administrator access
See `README_STAGE_SECURITY.md` for password + rotating authenticator code setup, stage roles, super-admin provisioning, and security limitations.
