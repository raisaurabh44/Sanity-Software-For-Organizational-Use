# Change log – smoke-test removal

The legacy Phase 1 smoke-test functionality has been removed from this release.

Removed:
- HTTP homepage and configured API-health smoke execution.
- Browser smoke runner and Chromium smoke-check script.
- Phase 1 manual smoke-run and deployment smoke-webhook API endpoints.
- Smoke-test execution controls and decision cards from the main dashboard.
- `SMOKE` as a Phase 2 suite type option.
- Browser allowlisting and Phase 1 browser-smoke documentation.

Retained:
- Application registration and shared application metadata.
- Phase 2 visual/Python functional UI and API test authoring and execution.
- Phase 2 module and application GO/NO-GO decisions.
- Phase 3 regression selection, OpenAPI test generation, build comparison and failure diagnostics.
- Shared test-run history used by Phase 2 and Phase 3.

The `/health` endpoint remains as an operational health endpoint for the Sanity Go/No-Go backend itself. It is not a target-application smoke test.
