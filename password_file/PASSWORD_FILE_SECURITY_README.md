# Administrator password register – secure handling

This folder contains a blank administrator-access register template. It intentionally
contains NO working usernames, passwords, TOTP seeds, recovery codes, or default
credentials.

## Important security rule
Do not type real passwords, authenticator seeds, recovery codes, or API secrets into
the CSV. Store those secrets in an organisation-approved password manager / secrets
vault. Put only the vault item reference in this register.

## Initial Super Admin
1. Copy `.env.example` to `.env`.
2. Set `AUTH_TOKEN_SECRET` to a unique random secret of at least 32 characters.
3. Run `python scripts/bootstrap_super_admin.py`.
4. Choose a unique username and a strong password (minimum 12 characters).
5. Add the one-time TOTP secret to an approved authenticator app or enterprise vault.
6. Record only the vault item references in `ADMIN_PASSWORDS_TEMPLATE.csv`.

## Stage administrators
A Super Admin provisions stage accounts through `POST /auth/admins`. The response
returns a TOTP secret once. Store it securely immediately. Do not share one account
between staff. Give each person only the role required for their stage.

Passwords are stored as PBKDF2-HMAC-SHA256 hashes in the database, not in readable
form. The application does not provide a recoverable plaintext password export.

## Never
- Commit `.env` or credential files to Git.
- Email passwords or TOTP seeds in plain text.
- Put working credentials inside the software ZIP.
- Give all stage administrators SUPER_ADMIN.
- Use the example token values in production.

For production, use an approved enterprise identity provider, HTTPS, central secrets
management, rate limiting, account lockout, MFA recovery and access review.
