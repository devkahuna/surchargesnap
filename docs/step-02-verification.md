# Step 02 verification: multi-carrier ingestion and self-healing schema mapper

Status: complete (owner decisions recorded below).

## Decisions
- **Storage:** Parquet with DuckDB queries replaces PostgreSQL for now. Revisit when production is due.
- **Reconciliation gate:** the planted mismatch lives in a separate demo fixture. The main sample is fully reconciled.

## Reconciliation (100% cent-exact)
- Main sample `data/samples/ups_billing_v61_sample.csv`: 5 of 5 invoices verified to the cent, 14 charge lines.
- Demo fixture `data/samples/ups_billing_mismatch_demo.csv`: `ULN-0563196947` lines sum to $36.50, summary says $38.00, delta -$150 cents. The test suite asserts the detection.
- Live warehouse rebuilt from the corrected samples: `verified` 5, `mismatched` 0.

## Speed gate (under 5 seconds)
Measured in-process (`ingest_file` plus `stitch`), with no HTTP upload:
- 4 sample files, 19 lines: about 100 to 120 ms.
- Synthetic UPS file, 15,000 rows (11,250 charge lines, the rest are TOTAL rows): parse 504 ms, stitch 84 ms, total 589 ms.
The HTTP upload path has not been timed.

## Tests
`apps/api`: 28 passed at the Step 02 gate (point-in-time count). The current suite is 69 passed (see docs/step-05-status.md). Tests use an isolated Parquet store and never touch the live warehouse.

## Dependencies
`pydantic-ai-slim[openai,anthropic,google]` is declared. The AI mapper stays offline unless a provider key and `LLM_MODEL` are set.
