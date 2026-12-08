# Step 05 status: 3PL reconciliation (AUD-09) and the contract vault

## What is in place (apps/api)
- `app/contracts/pdf_text.py`: PDF text layer and per-character boxes via pypdfium2. Boxes are normalized, top-left origin. Page PNG rendering for citations.
- `app/contracts/compiler.py`: `DeterministicContractCompiler` implements `ContractCompilerProtocol`. It reads the text layer with regex and records a citation (page and bounding box) for each term. It makes no model call. A PDF with no text layer returns `status="needs_review"` and does not guess.
- `app/contracts/vault.py`: stores the original PDF and its compiled rules under `data/warehouse/contract_vault/`, keyed by a SHA-256 prefix.
- `app/recon/rules.py`:
  - `billable_lb`: integer ceiling division.
  - AUD-07 `dim_divisor_finding`: flags a billed divisor smaller than the contract divisor. A larger divisor is never flagged.
  - AUD-09 `threepl_findings`: flags Pick & Pack or Receiving lines billed above the contract rate. Matches on charge code and description. Integer cents throughout.
- `app/ai/interfaces.py`: `CompiledContractRules` now carries the pick-pack, receiving, per-lb, and status fields.

## Verification
- `tests/test_contracts_recon.py`: 9 tests covering the compiler's terms and citations, the no-text-layer path, integer billable weight, AUD-07 both ways, the 3PL sample ingest (invoice TOTAL excluded), AUD-09 flagging only the overbilled lines, and the vault round trip.
- Real sample: `shipbob_3pl_sample.xlsx` gives 3 charge lines (2525¢ and 310¢ Pick & Pack; 1200¢ Receiving). With the test fixture rates, AUD-09 flags SHPBOB-ORD-99281 (+525¢) and the receiving line (+200¢).
- `tests/test_aud09_wiring.py`: 8 tests covering the confirmation gate, reconciliation over warehouse lines, the upload and confirm routes, PDF validation, and proof that the audit ledger is unchanged.
- `apps/api` total: 77 passed.

## Test fixture caveat
The contract terms in the tests (pick-pack $20.00, receiving $10.00, DIM divisor 139, $0.85/lb) are fixture values I wrote. They are not terms from any real agreement. The real SOW rates are not in the workspace, so the AUD-09 dollar findings on the sample are illustrative until the user supplies the actual contract.

## Wiring (added after the first pass)
- `app/recon/threepl.py`: `reconcile_live_3pl()` reads the live Parquet warehouse, takes only `3pl_xlsx` lines, and runs AUD-09 against the first **confirmed** contract that has a 3PL rate. It is read-only.
- `app/contracts/vault.py`: a contract carries a `confirmed` flag, which defaults to false. `confirm_contract` refuses any contract whose terms did not compile. Re-uploading the same PDF keeps its confirmation.
- `app/api/v1/recon.py` (routes under `/api/v1`):
  - `GET /recon/3pl`
  - `GET /contracts`
  - `POST /contracts` (PDF only, 10 MB limit)
  - `POST /contracts/{id}/confirm`
- **Statuses:** `no_3pl_lines`, `no_confirmed_contract`, `checked`.

**Design decisions**
- AUD-09 is **not** added to `build_reference_discrepancies()`. The reference DSC-2026-0893 already covers SHPBOB-ORD-99281 as AUD-08, and adding it would double-count that line.
- AUD-09 returns its own `ThreePLReport`, not an `AuditDiscrepancy`. `AuditDiscrepancy` requires OMS order truth and a carrier-shaped record. A 3PL line has neither, and filling them would invent data.
- No contract rate applies until a person confirms it. The fixture rates in the tests are not real terms.

## Not yet done / limits
- **The live warehouse already holds the ShipBob sample** (3 `3pl_xlsx` lines, from the earlier ingest). `/recon/3pl` therefore reports `lines_checked: 3`. It reports `no_confirmed_contract` until a contract is uploaded and confirmed.
- **No UI.** The AUD-09 findings are API-only. The triage workspace does not show them yet.
- **No real SOW.** Until the signed contract is uploaded and confirmed, no AUD-09 dollar finding can appear.
- **"Multimodal" is not active.** Scanned contracts need a vision model, which stays out of the sandbox. They are flagged for review.
- **Regex coverage is narrow.** The patterns match this fixture's wording. Real contracts will vary, and each new phrasing needs a test.
- **Money is not verified against a real contract.** The user should check each compiled term against the signed PDF before any dispute uses it.
