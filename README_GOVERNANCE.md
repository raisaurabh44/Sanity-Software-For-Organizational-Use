# Governance Workflow Module

**Flow:** User/Customer → Originating System → Rule Engine → Management System → Internal Risk Audit → External Inspector/Auditor Report → Legal Obligation & Compliance Closure.

## Stage controls
- Seven fixed sequential stages with one accountable owner role each.
- Every case starts with all seven stage records and a mandatory legal-obligation mapping checkpoint for every stage.
- A stage can be approved only after its own mandatory obligations have been verified closed.
- A later stage cannot start until the previous stage is approved.
- Risk audit, external audit and legal closure require evidence references.
- Rule engine requires configured rules; critical failure rejects, non-critical failure is marked conditional for accountable review, and an empty rule set requires human review.
- Final compliance closure is blocked while any mandatory obligation remains open.
- Every action is recorded in the governance audit event table.

## Dashboard
`streamlit run dashboard_governance.py`

## API
See `/docs` after starting `uvicorn sanity_app.main:app --reload`.

## Important integration notes
The BRF evaluator is a generic configurable rules adapter, not a live Laxium BRF connector. Connect only after receiving the authorised vendor API contract and credentials. This module is a workflow/evidence register, not a legal opinion, regulator certification, or tamper-proof e-signature platform. Configure the legal obligation register with qualified compliance/legal owners for each jurisdiction.
