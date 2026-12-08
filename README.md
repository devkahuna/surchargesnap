# SurchargeSnap

Carrier and 3PL invoice audit for mid-market e-commerce merchants. It ingests carrier and 3PL invoices, checks each charge against the tariff and the merchant's contracts, and prepares evidence-backed claims. A person confirms each claim before anything is filed.

> **Status: pre-launch.** The audit engine runs on uploaded files for two rules (AUD-07 and AUD-09). Most other rules still depend on a hardcoded reference ledger. Shopify and carrier filing run in mock mode. See [What works today](#what-works-today) and [docs/next-build-plan.md](docs/next-build-plan.md).

## Repository layout

```text
surchargesnap/
├── apps/
│   ├── api/                  FastAPI service (Python 3.12+; tested on 3.13)
│   │   ├── app/
│   │   │   ├── ai/           Schema mapper (DeepSeek primary, OpenAI backup) and evidence drafting
│   │   │   ├── api/v1/       REST routes, mounted under /api/v1
│   │   │   ├── audit/        Audit run over ingested charge lines
│   │   │   ├── billing/      Verified-credit metering (mock Stripe meter)
│   │   │   ├── contracts/    Contract vault: encrypted PDFs, compiled terms, confirmation
│   │   │   ├── core/         Settings, tenancy, encryption, integer-cent money and 2026 DIM math
│   │   │   ├── engine/       Reference ledger (demo fixture) and cubic-cliff simulator
│   │   │   ├── filing/       Filing queue and portal adapters (mock only)
│   │   │   ├── ingest/       Parsers, schema mapping, stitching, Parquet store
│   │   │   ├── recon/        AUD-07 and AUD-09 rules, 3PL reconciliation
│   │   │   ├── reports/      Audit-pack PDF, dispute workbook, histograms
│   │   │   ├── truth/        Ground-truth connectors: Shopify and ShipStation (mock mode)
│   │   │   └── writeback/    Address write-back log (encrypted, gated)
│   │   ├── tests/            Pytest suite
│   │   ├── requirements.txt  Pinned dependencies used by the Docker image
│   │   └── Dockerfile        Production image (built from the repo root)
│   └── web/                  Next.js 15 (App Router, TypeScript, Tailwind v4)
│       ├── src/app/          Landing page and the /app audit workspace
│       ├── Dockerfile        Production image (Next.js standalone output)
│       └── fly.toml          Fly.io app config for the web app
├── data/
│   └── samples/              Sample carrier, FedEx, and 3PL files used for ingestion tests
├── docs/                     Step status reports, investor deck source, next-build plan
├── fly.toml                  Fly.io app config for the API (build context is the repo root)
├── .dockerignore             Keeps the API build context small
├── .env.example              Every environment variable, with safe defaults
├── Makefile                  Common developer commands
└── README.md
```

## Requirements

- Python 3.12 or newer
- Node.js 20 or newer, with npm
- WeasyPrint's system libraries (Pango and HarfBuzz). On Debian or Ubuntu: `sudo apt-get install libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libharfbuzz-subset0 libfontconfig1`

## Quick start (local)

```bash
# 1. Configuration. Leave the keys blank to run offline in development.
cp .env.example .env

# 2. API: create a virtualenv, install, and run on port 8000
cd apps/api
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cd ../..
make api                      # http://localhost:8000/docs

# 3. Web app, in a second terminal (port 3000). It proxies /api/v1 to the API.
cd apps/web && npm ci && cd ../..
make web                      # http://localhost:3000

# 4. Tests
make test                     # with the API virtualenv active (uses pytest from PATH)
```

The API and web app run in development mode by default. Development mode uses a built-in dev tenant and a local dev encryption key in `~/.config/surchargesnap/`. Production mode uses neither (see [Security](#security)).

## Configuration

Every variable is listed in `.env.example`. The API reads the root `.env` from any working directory. The most important ones:

| Variable | Purpose | Default |
|---|---|---|
| `APP_ENV` | `development` or `production`. Production requires tenant keys and `LOCAL_DATA_KEY`. | `development` |
| `TENANT_API_KEYS` | `key:tenant` pairs, comma-separated. Every request needs `X-Tenant-Key`. | blank |
| `LOCAL_DATA_KEY` | Fernet key for encryption at rest. Generate one with the command in `.env.example`. | blank |
| `LLM_MODEL` | Primary AI model, `provider:model`. | `deepseek:deepseek-flash` |
| `LLM_FALLBACK_MODEL` | Backup model, used only if the primary call fails. | `openai:gpt-6-luna` |
| `DEEPSEEK_API_KEY`, `OPENAI_API_KEY` | Provider keys. A blank key keeps that model offline. | blank |
| `VERIFIED_CREDIT_FEE_BPS` | Metered fee in basis points. `0` means nothing is metered. | `0` |
| `SHOPIFY_*`, `SHIPSTATION_*` | OMS and WMS connectors. Blank credentials mean mock mode. | blank |

### AI providers

The schema mapper turns unfamiliar carrier and 3PL layouts into validated field mappings. Known layouts never call a model. The primary model runs first, and the backup runs only if the primary call fails. If neither key is set, unknown layouts are held for review. Keys are read only from the environment, and error messages name only the provider and the exception type.

## What works today

| Area | State |
|---|---|
| Ingestion of UPS, FedEx, EDI 210, generic CSV, and 3PL XLSX files | Works. Parsed to canonical charge lines in integer cents. |
| Audit run (`GET /api/v1/audit/run`) | AUD-07 (dim divisor) and AUD-09 (3PL pick, pack, receiving) run on uploaded data with a confirmed contract. AUD-01 to AUD-05 and AUD-08 are listed as blocked, with the input each one needs. |
| Triage, executive PDF, and dispute workbook | Use the hardcoded reference ledger (`engine/sample_ledger.py`). The figures are demo fixtures, not computed results. |
| Contract vault | Works. Encrypted PDFs, compiled terms, and a human confirmation step. |
| Filing | Mock portals only. Each filing needs explicit confirmation (`confirmed: true`). Held claims are never filed. |
| Shopify and ShipStation | Mock mode. Real OAuth needs credentials and a development store. |
| Tenancy | Per-tenant contracts, filings, write-backs, and billing. Charge lines and the truth store are still shared. |
| Billing | Mock Stripe meter. Nothing is metered until `VERIFIED_CREDIT_FEE_BPS` is set. |

Per-tenant partitioning of charge lines, login, and a live Shopify connection are the next blockers. [docs/next-build-plan.md](docs/next-build-plan.md) has the full list.

## API overview

Interactive docs are at `/docs` on the running API. The main routes, all under `/api/v1`:

| Group | Routes |
|---|---|
| System | `GET /health` |
| Ingestion | `POST /ingest/files`, `GET /ingest/status`, `GET /ingest/shipments`, `GET /ingest/ledger`, `DELETE /ingest/store` |
| Audit | `GET /audit/run`, `GET /audit/summary`, `GET /audit/discrepancies` |
| Ground truth | `GET /truth/connections`, `POST /truth/csv`, `GET /truth/records`, `POST /truth/sync/{provider}` |
| 3PL and contracts | `GET /recon/3pl`, `GET/POST /contracts`, `POST /contracts/{id}/confirm` |
| Filing | `GET/POST /filings`, `POST /filings/{claim_id}/submit`, `POST /credit-memos/reconcile` |
| Write-back | `POST /writeback/address/propose`, `POST /writeback/address/apply` |
| Reports | `GET /reports/audit-pack.pdf`, `GET /reports/disputes.xlsx`, `GET /reports/histograms` |
| Other | `GET /copilot/ask`, `GET /portal/summary`, `POST /billing/meter`, `POST /tools/simulate-cubic-cliff` |

## Tests

```bash
cd apps/api && pytest -q
```

The suite runs offline. It uses a temporary tenant root and a temporary dev key. It stubs the AI models with PydanticAI's `TestModel` and `FunctionModel`, so no test calls a live provider or a live carrier.

## Deploying to Fly.io

The API and the web app deploy as two Fly apps in one organization. The web server reaches the API over Fly's private network, so the API is not exposed to browsers directly.

These steps have not been run against a live Fly account. Check the `fly` CLI help for your version before you run them.

The image itself has been built and smoke-tested locally: it starts, answers `/api/v1/health`, writes to a root-owned Docker volume through the API, drops to uid 10001, and renders `reports/audit-pack.pdf` (31 KB, valid PDF). What has *not* been exercised is anything Fly-specific — `fly deploy`, volumes, machines, and secrets.

The API's `fly.toml` is at the **repo root**, not in `apps/api`. That is deliberate: the image copies both `apps/api` and `data/samples`, so its build context is the repo root, and `fly launch` / `fly deploy` only look for a Dockerfile at the build root. Run both commands from the repo root. The web app's config stays in `apps/web`, because its build context is that directory.

### 1. Create the API app and its data volume

```bash
fly auth login
fly apps create surchargesnap          # change the name if it is taken, and update fly.toml at the repo root to match
fly volumes create surchargesnap_data --size 3 --region jnb -a surchargesnap
```

The API stores tenant files, Parquet, and the encrypted vault on that volume. The app must run as **one machine**, because a volume attaches to a single machine and the file store has no cross-process locking. Do not scale it horizontally.

### 2. Set secrets (never put these in `fly.toml`)

```bash
# Generate the encryption key once, and store it somewhere safe. Losing it means losing the encrypted data.
KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

fly secrets set -a surchargesnap \
  LOCAL_DATA_KEY="$KEY" \
  TENANT_API_KEYS="<long-random-key>:<tenant-id>" \
  DEEPSEEK_API_KEY="<key>" \
  OPENAI_API_KEY="<key>"
```

Add `SHOPIFY_*` secrets only when the Shopify connection is ready for live use.

### 3. Deploy the API

Run from the repository root, so the build context includes `data/samples`:

```bash
fly deploy
```

`fly.toml` at the root supplies the app name, the region, the volume mount, and `[build].dockerfile = "apps/api/Dockerfile"`. `.dockerignore` keeps the context small — without it, `apps/api/.venv`, `apps/web/node_modules`, and `data/inbox` would be uploaded to the builder.

Do not run `fly launch` from the repo root expecting runtime detection: it scans the repo root, which has no `Dockerfile` or `package.json`, so it stops with "Could not find a Dockerfile, nor detect a runtime or framework". With `fly.toml` at the root it now adopts that config instead, but `fly deploy` is the supported path.

Check `https://surchargesnap.fly.dev/api/v1/health`. It should return `"status": "ok"`. With `APP_ENV=production`, the other routes return 503 until `TENANT_API_KEYS` and `LOCAL_DATA_KEY` are set. That is intended, so set the secrets in step 2 before the first deploy you intend to use.

The image runs as uid 10001 (`app`), but Fly mounts the volume as root. `apps/api/docker-entrypoint.sh` starts as root, chowns `/app/data/warehouse`, then drops to `app` through `gosu`. Without that, the first write to the volume fails with `PermissionError`.

### 4. Deploy the web app

Run from `apps/web`:

```bash
cd apps/web
fly apps create surchargesnap-web
fly deploy --config fly.toml
```

The web image reads `API_INTERNAL_URL` at build time, so changing it means redeploying the web app. `apps/web/fly.toml` points it at the API's **public** URL (`https://surchargesnap.fly.dev`), not at `http://surchargesnap.internal:8080`. Two things make the private path fail today:

- `surchargesnap.internal` resolves to the machine's IPv6 address, but uvicorn runs with `--host 0.0.0.0`, which binds IPv4 only. A direct 6PN connection is refused (`ECONNREFUSED`).
- A trial organization stops idle machines after 5 minutes. Fly's edge proxy wakes one on a public request; a private 6PN connection does not wake anything, so the call fails (`ENOTFOUND`, then `ECONNREFUSED` once the machine starts).

The public URL goes edge → machine, so a sleeping API still wakes. To move to the private path later, add a payment method so machines stay up, restart uvicorn with `--host ::` in `apps/api/Dockerfile`, and set `API_INTERNAL_URL` back to `http://surchargesnap.internal:8080`.

**Known gap before the web app serves real merchants:** the browser does not send `X-Tenant-Key`, so in production the proxied `/api/v1` calls return 401 or 503. Add a server-side proxy that attaches the tenant key, and never put the key in the browser bundle. This is blocker A3 in the build plan.

### 5. Custom domain

Two Fly apps cannot share a hostname. The recommended split is the web app on the apex and the API on a subdomain:

| Hostname | App | Why |
|---|---|---|
| `surchargesnap.xyz` and `www.surchargesnap.xyz` | `surchargesnap-web` | what merchants open |
| `api.surchargesnap.xyz` | `surchargesnap` | OAuth callbacks and any direct API client |

If you only want one certificate, point the domain at the web app alone: it proxies `/api/v1` server-side, so the product works and the API can stay on `surchargesnap.fly.dev`.

**In Fly**, per app (the CLI prints the exact records for *your* domain, so read its output):

```bash
fly ips list -a surchargesnap-web        # note the dedicated IPv4 and the IPv6
fly certs add surchargesnap.xyz -a surchargesnap-web
fly certs add www.surchargesnap.xyz -a surchargesnap-web
fly certs show surchargesnap.xyz -a surchargesnap-web   # prints the DNS records to create
```

New apps get dedicated IPv4 and IPv6 addresses; if `fly ips list` is empty, allocate them (`fly ips allocate-v6 -a <app>`, `fly ips allocate-v4 --dedicated -a <app>`). Dedicated IPv4 addresses are billed monthly, IPv6 and certificates are free — delete addresses you are not using.

**At the registrar** (Spaceship: Domain → Nameservers/Advanced DNS):

1. Delete the parking/launchpad records Spaceship created (usually an `A @` to a parking IP and a `CNAME www`).
2. Add what `fly certs show` lists. Typically:
   - `A  @` → the web app's dedicated IPv4
   - `AAAA  @` → the web app's IPv6
   - `CNAME  www` → `surchargesnap-web.fly.dev`
   - `CNAME  _acme-challenge` → the value Fly prints (Let's Encrypt validation)
3. Repeat for `api` with the API app's addresses, then watch the certificate go `Issued`:

```bash
fly certs list -a surchargesnap-web
```

**Then update the two places that carry a hostname:**

- API: set `TRUTH_REDIRECT_BASE = "https://api.surchargesnap.xyz/api/v1"` in the root `fly.toml`, `fly deploy`.
- Web: set `[build.args] API_INTERNAL_URL = "https://api.surchargesnap.xyz"` in `apps/web/fly.toml` and `fly deploy` from `apps/web`. It is a build arg, so a rebuild is required.

Do not use a proxying DNS service in front of Fly for these records; keep them DNS-only so Fly terminates TLS and sees the client address.

### 6. Things to know

- **Volume size.** Start at 3 GB. Watch usage with `fly volumes list`, and extend it before it fills.
- **Volume ownership.** Fly mounts volumes as root. The container entrypoint chowns the mount before dropping to `app`, so do not add a `USER` line back to the Dockerfile without replacing that mechanism.
- **Backups.** Snapshot the volume (`fly volumes snapshots list`) and keep an offline copy of `LOCAL_DATA_KEY`. Without the key, the encrypted vault cannot be read.
- **Region.** `jnb` (Johannesburg) is the nearest Fly region to Ilorin. Change `primary_region` in both `fly.toml` files if you prefer another.
- **Build access.** The web build downloads Google Fonts through `next/font`. The Fly builder needs internet access for that.

## Security

- **Production fails closed.** Without tenant keys or `LOCAL_DATA_KEY`, tenant routes return 503. Live Stripe and KMS settings also fail closed, because those clients are not built yet.
- **Tenant isolation.** Filings, write-backs, contracts, and billing are scoped to the tenant that owns them. Charge lines and the truth store are not yet partitioned. Do not onboard a second customer until they are.
- **Human confirmation.** Filing requires `confirmed: true`. Live carrier submission is disabled, and held claims are never filed.
- **Encryption at rest.** The write-back log and contract PDFs are encrypted with Fernet.
- **Secrets.** `.env`, keys, and `data/warehouse/` are excluded from git by `.gitignore`. Never commit them.
- **CORS.** The API currently allows every origin. Restrict `allow_origins` before production traffic arrives.

## Documentation

- [docs/next-build-plan.md](docs/next-build-plan.md): what to fix, what blocks launch, and what to build next
- [docs/investor-deck/](docs/investor-deck/): deck source and PDF (draft, with open placeholders)
- `docs/step-*-status.md`: per-step build records. Counts in these files are as of each step.
- [docs/triage/README.md](docs/triage/README.md): triage notes

## License

Not yet chosen. Until a license is added, all rights are reserved.
