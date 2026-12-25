# Stage-wise administrator security

## Access model
Each stage has a distinct administrator role. An administrator must use an individual username/password plus a rotating six-digit TOTP code from an authenticator app. Codes rotate every 30 seconds; accepted clock drift is ±30 seconds. Successful login creates a signed bearer session that expires after 15 minutes. Stage mutations and obligation changes are protected by role checks. The actor is taken from the authenticated account, not a form field.

| Workflow stage | Required role |
|---|---|
| User / Customer | USER_CUSTOMER_ADMIN |
| Originating System | ORIGINATING_SYSTEM_ADMIN |
| Rule Engine | RULE_ENGINE_ADMIN |
| Management System | MANAGEMENT_SYSTEM_ADMIN |
| Internal Risk Audit | INTERNAL_RISK_AUDIT_ADMIN |
| External Inspector / Auditor | EXTERNAL_AUDITOR_ADMIN |
| Legal Obligation Closure | LEGAL_COMPLIANCE_ADMIN |
| All stages / provisioning | SUPER_ADMIN |

## First-time setup (Windows PowerShell)
1. Copy `.env.example` to `.env`.
2. Set `AUTH_TOKEN_SECRET` to a newly generated random value of at least 32 characters. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Do not use the example value.
3. Activate the virtual environment and install requirements.
4. From the project root run `python scripts/bootstrap_super_admin.py`. This interactively creates the first super-admin and prints a one-time TOTP secret. Add that secret to an authenticator app. Do not store it in source control.
5. Start API and dashboard. Sign in from the dashboard sidebar.
6. The super-admin provisions stage admins using `POST /auth/admins` with a signed bearer token and JSON `{"username":"risk.admin","temporary_password":"Use-A-Unique-Long-Password","role":"INTERNAL_RISK_AUDIT_ADMIN"}`. The response returns that user's TOTP secret once. The administrator must add it to an authenticator app.

## Important
- Do not use one shared password or give every stage administrator SUPER_ADMIN. The super-admin is for account administration and exceptional full-stage access.
- A TOTP code is not a replacement for a password; both are required. Each user has a separate authenticator secret.
- Sessions are 15 minutes. Sign out on shared computers.
- Configure HTTPS/TLS, secure database backups, rate limiting/lockout, centralised secret storage, MFA recovery procedures, and production-grade identity management before production deployment. The current app does not implement password reset, account lockout, device binding or audited break-glass recovery.
- Existing governance databases need the `governance_users` table. On startup `create_all` creates new tables; for managed SQL Server environments, apply the equivalent migration in `sql/auth_security_migration.sql`.
