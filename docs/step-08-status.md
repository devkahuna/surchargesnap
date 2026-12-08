# Step 08 status: offline hardening (tenancy, encryption at rest, metering, CFO summary)

Scope chosen by the user: the offline parts only. PostgreSQL is not part of this step. Stripe and KMS need production keys.

## Built (apps/api)
- **Tenancy** (`app/core/tenancy.py`):
  - `X-Tenant-Key` is resolved to a tenant through `TENANT_API_KEYS`. Keys are compared in constant time.
  - In production, a missing key config returns 503 and a missing or unknown key returns 401.
  - Outside production with no keys, requests use `dev-tenant`.
  - Tenant IDs are validated, so they cannot escape the tenant directory.
- **Per-tenant storage** for the stores that carry customer-specific writes: the filing queue (`data/warehouse/tenants/<tenant>/filings.json`), the contract vault, the write-back log, and billing usage.
- **Encryption at rest** (`app/core/crypto.py`):
  - A key-provider interface. The local provider is Fernet, with the key from `LOCAL_DATA_KEY`.
  - In development, a key is generated once at `~/.config/surchargesnap/dev_data.key` with mode 600.
  - Production refuses to run without `LOCAL_DATA_KEY`. Setting `KMS_MASTER_KEY_ARN` fails closed, because no KMS client exists here.
  - Encrypted: contract PDFs (`.pdf.enc`) and the write-back log (`writeback_log.json.enc`, which holds customer addresses).
- **Write-back hardening:** `apply` re-runs every gate on the fields it receives, so an altered proposal is refused.
- **Metering** (`app/billing/metering.py`):
  - The fee is basis points of each settled credit, with integer half-up rounding.
  - It is recorded once per settled claim, through a mock Stripe meter. Live Stripe fails closed.
  - The rate defaults to 0, so nothing is metered until a rate is set.
- **CFO summary** (`GET /api/v1/portal/summary`): tenant-scoped counts, credited and outstanding cents, contracts, write-backs, and billing. `POST /api/v1/billing/meter` runs metering.

## Verification
- `tests/test_hardening.py`: 22 tests covering tenant resolution in dev and production, missing and unknown keys, cross-tenant isolation (filings, submit, contract confirmation, metering), invalid tenant IDs, encryption round trip, wrong key, dev key file mode, production key requirement, invalid key format, KMS fail-closed, PDF not plaintext on disk, integer fee rounding, once-only metering, partial credit not metered, live Stripe fail-closed, and the summary and meter routes.
- `tests/conftest.py`: every test writes tenant data and the dev key into tmp_path.
- Earlier suites were updated for the tenant argument. Behavior is unchanged.
- `apps/api` total: 137 passed. The live API serves the new routes under `dev-tenant`. The live warehouse has no tenant files from this work.

## Not done (open, and the user should decide)
- **PostgreSQL and row-level security.** Not started, per the Parquet and DuckDB decision. Multi-tenant RLS belongs with the database move.
- **Shared warehouses.** The ingest store (charge lines), the truth store, and the audit ledger are still shared across tenants. The copilot and the 3PL reconciliation read the shared charge lines. Partition these before a second customer is onboarded. Until then, a second tenant could see the first tenant's charge lines.
- **Stripe and KMS.** The mock meter and the local key provider are in place. Live Stripe needs `STRIPE_SECRET_KEY` and a wired client. KMS needs a real client.
- **Verified-credit rate.** The fee rate is not set. A commercial decision is needed before `VERIFIED_CREDIT_FEE_BPS` is non-zero.
- **Dev key location.** The dev key sits inside the workspace home directory, so workspace snapshots can include it. Use `LOCAL_DATA_KEY` for anything that holds real data.
- **Frontend.** The tenant key is not yet sent from the web app. In development this does not matter, because there are no keys and the dev tenant is used. In production the web app must send `X-Tenant-Key` server-side, through a proxy, never from the browser bundle.
- **CFO portal UI.** The portal is an API summary only. The multi-brand console is not built.
