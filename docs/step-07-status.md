# Step 07 status: closed-loop address write-back and the fixed-query copilot

## Built (apps/api)
- `app/writeback/address.py`: address write-back to Shopify.
  - `propose` runs these gates: a ground-truth record exists; the order is fulfilled; the shipped address is CASS/DPV deliverable; the submitted current address matches the shipped address; the proposed change is unit-only (Suite, Ste, Unit, Apt, #). Street name and number, city, state, and ZIP must match exactly. A same-address proposal is refused.
  - `apply` needs `confirmed: true`. It re-runs every gate on the fields it receives, so a client cannot alter a validated proposal. The write is idempotent.
  - The Shopify writer is a mock. It records the write in `data/warehouse/writeback_log.json` and sends nothing. Live mode fails closed.
- `app/copilot/intents.py`: a fixed-query copilot over the charge-line warehouse. Four allowlisted intents: spend by source family, top charge codes, invoice totals, and largest lines. SQL text is fixed. User input only selects an intent and is never interpolated into SQL. Money is summed in integer cents inside DuckDB, and the `_usd` strings are formatted from those cents.
- Routes (under `/api/v1`):
  - `POST /writeback/address/propose`
  - `POST /writeback/address/apply`
  - `GET /copilot/ask?q=...` (server-sent events: `intent`, `row`, `done`, or `error`)

## Verification
- `tests/test_closedloop.py`: 22 tests covering the unit-only rule (accepted and refused cases), the truth-record gates (cancelled, not deliverable, unknown), the confirmation requirement, idempotent writes, the forged-proposal and unit-swap rejections, fail-closed live mode, the routes, the fixed-SQL property, intent matching and refusal, and the SSE stream.
- `apps/api` total: 115 passed.
- Live copilot check: `spend by carrier` returned four families. Their cents sum to 29,255¢, which matches the ingest status total exactly.

## Not built (open)
- **No UI.** Neither the address write-back nor the copilot has a surface in the web app.
- **No model-generated SQL.** The copilot answers only its four intents. Natural-language SQL needs a provider key, which is set in production, not here.
- **No live Shopify write.** Live mode fails closed until credentials and the OAuth flow are configured. The write itself is not verified against Shopify.
- **Write-back is not triggered by filing.** The Shopify customer-address fix is proposed through the API only. Nothing connects it to the audit queue yet.
- **Customer ID is supplied by the caller.** The truth records do not carry a Shopify customer ID.
- **Storage is files.** The write-back log is JSON, and the truth store is Parquet. This follows the Parquet and DuckDB decision.
