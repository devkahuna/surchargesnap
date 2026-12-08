# Step 03 status: Shopify and ShipStation ground truth, CASS/RDI classifier

Built as agreed: OAuth connectors against mock endpoints, plus the CSV drop fallback.

## What is in place (apps/api)
- `app/truth/schemas.py`: `TruthRecord` (order-level truth), `Classification`, connection and sync reports.
- `app/truth/connectors.py`:
  - **Shopify** uses OAuth 2.0. Live mode builds the real authorize URL, exchanges the code, and fetches orders. Mock mode routes consent through `/api/v1/truth/mock/shopify/authorize`.
  - **ShipStation** uses an API key pair, not OAuth. Live mode fetches orders with Basic auth. Mock mode returns fixtures.
  - Live mode is selected only when credentials are set in the environment.
- `app/truth/csv_drop.py`: CSV drop fallback. Row errors are reported with line numbers, and a bad row never blocks the rest of the file.
- `app/truth/classifier.py`: deterministic flags (`cancelled_order`, `undeliverable_address`, `cass_unverified`, `rdi_unverified`, `missing_dims`, `missing_ntep_weight`). No AI, no money math.
- `app/truth/store.py`: Parquet store, upserted by (source, order ID).
- `app/api/v1/truth.py`: `GET /truth/connections`, `GET /truth/oauth/shopify/start`, `GET /truth/oauth/shopify/callback`, `POST /truth/connect/shipstation`, `POST /truth/sync/{provider}`, `POST /truth/csv`, `GET /truth/records`, `GET /truth/classifications`.

## Verification
- `tests/test_truth.py`: 10 tests covering CSV validation, classifier flags, idempotent upsert, the Shopify mock OAuth round trip (replayed state rejected, sync blocked until connected), ShipStation connect and sync, and live-URL construction without any network call.
- `apps/api` total: 38 passed at the Step 03 gate (point-in-time count; the current suite is 69 passed).
- Live server: connections, OAuth start, and mock consent redirect all respond. The ingest warehouse is unchanged.

## Not verified / limits
- **Live Shopify and ShipStation calls are untested.** No credentials exist in this sandbox. The code is written against the public APIs, but it has never run against them.
- **CASS/DPV and RDI are not computed here.** The classifier reads the `cass_dpv_deliverable` and `rdi_classification` values that come from the source or the CSV. No USPS call is made.
- **Tokens are in memory only.** Encrypted storage belongs to the Step 08 KMS vault.
- **No UI for Step 03.** The surface is the API only.
