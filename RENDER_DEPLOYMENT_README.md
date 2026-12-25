# Sanity Software — Render deployment preparation

## Selected target
- Render Cloud, Singapore region
- Microsoft SQL Server (external/company-managed SQL Server)
- Organization-only access (must be enforced using company SSO/VPN/IP allow-list or an authenticated access proxy)

## Current deployment readiness
The original package passes its 15 automated tests. This deployment descriptor is prepared, but the service is NOT live until:
1. The project is pushed to a Git repository connected to Render.
2. A reachable Microsoft SQL Server is provisioned by the organization and its connection URL is added as `DATABASE_URL`.
3. The API is placed behind the organization's access gateway (Render web services are internet-facing by default); do not treat an unlisted URL as private.
4. Organization approves production data handling, backups, secret custody, and network access.

## SQL Server connection string
Use SQLAlchemy's pyodbc driver form, e.g.:
`mssql+pyodbc://USER:PASSWORD@HOST:1433/DBNAME?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no`
URL-encode reserved characters in USER/PASSWORD. Do not paste credentials into Git or chat.

The Dockerfile currently installs Unix ODBC libraries but does not install Microsoft's ODBC Driver 18 repository package. The organization/devops engineer must add the official Microsoft package source and `msodbcsql18` package in the image before SQL Server connectivity can work. Confirm SQL Server network/firewall allows outbound Render connections and TLS certificate validation.

## Important app limitations requiring a production hardening pass
- `/applications`, `/runs` and parts of Phase 2/3 APIs are not protected by authentication dependencies in the current source; do not expose the API directly to the public internet.
- Existing session TOTP and 15-minute signed tokens protect the governance login, but do not amount to enterprise SSO or perimeter access control.
- Some Streamlit dashboards are separate processes. Deploy them as separately protected internal services or expose via an authenticated reverse proxy; do not launch publicly without access control.
- Artifact directory is ephemeral unless backed by object storage/persistent disk; use approved storage before production evidence uploads.
- Base.metadata.create_all creates tables automatically; use reviewed migrations for production change control.
- This package is a functional starting point, not a certified legal, audit or tamper-proof e-signature platform.

## Suggested deployment layout
1. Private API service / access proxy (protected by company VPN, SSO or allow-list).
2. UI service(s) reachable only through the organization gateway.
3. External SQL Server reachable through TLS and allow-listed egress.
4. Central secret manager and monitored backups.

## Health
`GET /health`
