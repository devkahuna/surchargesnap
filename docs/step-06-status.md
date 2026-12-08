# Step 06 status: filing queue, mock portal submission, and credit-memo reconciliation

## Scope built (apps/api)
- `app/filing/queue.py`: the filing queue. Each claim passes four gates before it can be queued:
  - the claim exists in the audit ledger;
  - it is not held (`packaging_lab` routing is never filed);
  - its dispute window is still open (`days_until_dispute_cutoff > 0`);
  - it has a positive variance in integer cents.
  - Claims for carriers with no adapter (ShipBob 3PL) are queued as `needs_manual`.
- `app/filing/portal.py`: portal adapters. Only `MockPortal` exists. `PORTAL_MODE` is `"mock"`. Any other mode raises `PortalNotConfigured`, so a submit fails closed. The mock returns a deterministic reference (`MOCK-UPS-…`, `MOCK-FEDEX-…`) for each idempotency key.
- Credit-memo reconciliation: matches a memo by portal reference or claim ID. Comparison is exact integer cents with no tolerance. Outcomes: `settled`, `partial` (several memos can add up), `over_credit` (flagged, not accepted), `unmatched`.
- Routes (under `/api/v1`):
  - `GET /filings`
  - `POST /filings` (requires `confirmed: true`)
  - `POST /filings/{claim_id}/submit`
  - `POST /credit-memos/reconcile`

## Safeguards
- Enqueueing is idempotent: a claim that is already open or filed is returned, not queued again.
- A submitted filing is never submitted again.
- Held claims are refused at the gate, and refused claims are reported with a reason.
- Live mode fails closed. The filing is marked `failed` with a note, and no portal is contacted.

## Verification
- `tests/test_filing.py`: 14 tests covering the confirmation requirement, the exact integer variance, the held-claim exclusion, unknown and closed-window refusal, the ShipBob manual path, idempotency, submit-once, live-mode fail-closed, exact and partial and over-credit and unmatched reconciliation, and the routes.
- `apps/api` total: 91 passed. The live `data/warehouse/filings.json` was not created or changed.

## Not built in this step (open)
- **No Playwright browser worker.** The portal adapter is the boundary where a Playwright worker would plug in. Nothing drives a browser yet.
- **No vision DOM self-healing.** It needs a model, which stays out of the sandbox.
- **No live UPS or FedEx portal access.** It needs merchant credentials and an approved account. The filer must not run against a carrier portal without that approval.
- **The triage UI does not call `/filings` yet.** Its filing button still shows the preview toast, and no request reaches a carrier.
- **Credit memos are supplied by the caller.** There is no import of carrier credit files yet.
- **Filing state is a JSON file.** It is stored at `data/warehouse/filings.json`, not in Parquet/DuckDB, and not in PostgreSQL.

## Triage UI wiring (added after the first pass)
- The triage Confirm button now calls `POST /api/v1/filings` with the checked claim IDs and `confirmed: true`. The preview toast is gone.
- The banner reports the server's answer: how many claims were queued and their total, how many need manual filing, and any refusals with the first reason.
- Confirm only queues. It never calls `/submit`, so nothing reaches a carrier.
- The browser check (Playwright) sent one POST with the five checked IDs and no other non-GET requests. There were no page errors.
- The QA click wrote five records to the live `data/warehouse/filings.json`. I removed that file afterwards, so the live queue starts empty again.
- Known issue: the bottom-right banner overlaps part of the filing scope line on desktop.
