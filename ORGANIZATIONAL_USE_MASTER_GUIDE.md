# Sanity Software for Organizational Use

## Package contents
- Phase 2 functional test management: visual/configuration and trusted Python test cases,
  UI/API execution, module and application GO/NO-GO decisions.
- Phase 3 deterministic OpenAPI test generation, regression selection, build comparison,
  rule-based failure analysis and deployment integration.
- Seven-stage governance workflow with stage gates, evidence, legal-obligation checkpoints,
  external audit evidence and compliance closure.
- Stage-scoped administrator roles, password + TOTP authentication, 15-minute signed sessions.
- SQL scripts, automated test suites, report generator, previous test reports and setup guides.
- `password_file/`: blank safe register template and password handling guide.

## Governance sequence
User / Customer -> Originating System -> Rule Engine -> Management System ->
Internal Risk Audit -> External Inspector / Auditor Report -> Legal Obligation & Compliance Closure.

Each stage requires its own assigned role or SUPER_ADMIN. Mandatory obligations and
evidence gates must be completed before approval. The rule evaluator is a configurable
Saurabh Pvt Ltd configurable rules module; external rule-system integrations are not included.

## Install
See `PDF_2_VS_Code_Installation_and_Operation_Guide.pdf` and `README.md`.

## Reports and test status
Existing report files are retained under `reports/`. At package assembly, the latest
available report records NO-GO: Streamlit was missing in the report-generation environment,
Phase 2 live UI/API and Phase 3 live regression/build comparison were NOT RUN, and SQL Server
connectivity was NOT RUN. Install dependencies and rerun tests in the target Windows
environment before any release decision. Do not treat this historic report as a fresh
test result.

## Production caution
The current code is a functional baseline, not a certified enterprise GRC system. Before
production: complete security review, protect every read endpoint and execution surface,
configure HTTPS, secrets management, rate limiting/lockout, backups, RBAC review,
centralised logs, database migrations and independent penetration testing. Legal rules
must be configured and approved by qualified legal/compliance owners.
