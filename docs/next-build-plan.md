# SurchargeSnap: what to fix, what it needs to work, and what to build next

Status as of the Step 08 offline hardening build. Test suite: 137 passing (`apps/api`). Web typecheck clean.

The investor deck is at `docs/investor-deck/SurchargeSnap-Investor-Deck-2026.pdf`. Its figures come from the sample ledger, the tests, and cited market sources. Bracketed placeholders still need your input.

---

## 1. Fix now (defects and honesty gaps)

These affect what we can claim, and some affect what users see.

| # | Issue | Where | Why it matters |
|---|---|---|---|
| 1 | **The audit ledger is hardcoded.** `build_reference_discrepancies()` returns fixed cases. The engine does not run AUD rules over ingested data. | `apps/api/app/engine/sample_ledger.py` | The biggest credibility gap. The triage page shows reference cases, not results computed from uploaded files. |
| 2 | **Batch estimates are fixed offsets.** The summary adds constants (+468,535, +378,385, +58,315) and a fixed 14,820-line and 118-claim count. | `compute_ledger_summary` | The $4,801.90 pipeline figure and the 113 background claims are not measured. Do not show them to investors as results. |
| 3 | **Deadline discrepancy is unresolved.** The triage strip shows $612.40 expiring (includes batch offset). The PDF shows $29.25 (itemized only). | Triage strip vs executive PDF | Two numbers for one question. Pick one definition and label it. |
| 4 | **Triage banner covers the scope line** on desktop (bottom-right toast). | `apps/web/src/app/app/page.tsx` | Visible layout defect. Move the toast or stack it above the filing bar. |
| 5 | **ScrollShowcase is unverified** on desktop and mobile. The video pop-out versus scroll-3D choice is still open. | Landing page | The landing page is the brand source of truth, so it needs a visual check. |
| 6 | **Contract compiler patterns are narrow.** They match one fixture's wording. Scanned PDFs are flagged for review, not read. | `apps/api/app/contracts/compiler.py` | Real SOWs will fail or mis-extract. Each new phrasing needs a test. |
| 7 | **Shared warehouses are not tenant-partitioned.** Charge lines, the truth store, and the audit ledger are shared. The copilot and 3PL reconciliation read shared charge lines. | `app/ingest/store.py`, `app/truth/store.py` | A second customer would see the first customer's data. Block onboarding until this is fixed. |
| 8 | **The dev encryption key sits in the home directory** (`~/.config/surchargesnap/dev_data.key`), so workspace snapshots can include it. | `app/core/crypto.py` | Acceptable for development only. Use `LOCAL_DATA_KEY` for anything real. |
| 9 | **The web app does not send a tenant key.** In production, `X-Tenant-Key` must come from a server-side proxy, never the browser bundle. | Web app | Production will return 401 or 503 without this. |
| 10 | **Stale or point-in-time counts** in older docs. Step 02 and Step 03 counts were correct when written but read as current. | `docs/step-02-verification.md`, `docs/step-03-status.md` | Labelled now. Keep the current count in one place (for example, a README badge). |

---

## 2. What the app needs before it is functional for paying merchants

Grouped by blocker. Items in group A stop any real customer from using the product.

### A. Blockers

1. **A real audit run from uploaded files.** A user uploads UPS, FedEx, or 3PL files, the engine applies AUD-01 to AUD-09 to the stored lines, and the discrepancies appear in triage. This replaces the reference ledger (fix item 1).
2. **Per-tenant data.** Charge lines, truth records, and the ledger partitioned by tenant, with tests for cross-tenant reads (fix item 7).
3. **Login.** Today there are tenant keys only. A merchant needs an account, sessions, and a way to create or rotate keys. Keys in a browser bundle are not acceptable.
4. **Live OMS connection.** Shopify OAuth on a real development store, with real credentials and token storage. Mock mode only today.
5. **Live carrier path.** Decide how claims reach UPS and FedEx. Options are the carriers' own claims or billing APIs, or assisted manual filing with the queue as the system of record. The Playwright worker and vision self-healing are not built, and portal automation carries terms-of-service and account risk. Get written approval before any automated filing.

### B. Needed for production

6. **Database.** PostgreSQL with row-level security, or a documented decision to stay on Parquet and DuckDB until a defined scale. Migrate the filing queue, write-back log, and contract vault first.
7. **Key management.** A real KMS client behind the existing key-provider interface. `KMS_MASTER_KEY_ARN` currently fails closed.
8. **Billing.** A live Stripe client behind the mock meter. A decision on the verified-credit rate (`VERIFIED_CREDIT_FEE_BPS` is 0). Invoice and tax handling.
9. **Deployment.** Hosting, environment separation (dev, staging, production), secrets management, backups for Parquet and the vault, and health checks.
10. **Observability.** Structured logs, error tracking, request IDs, and an audit trail for every filing and write-back.
11. **Data handling.** PII retention rules, deletion requests, and a data processing agreement for merchants. Address data is PII.
12. **Legal review.** Carrier terms, claim-window rules, and any statements we make about recovery amounts.

### C. Product surfaces that exist only as API

13. AUD-09 3PL findings have no UI.
14. Contract review (split-screen with bounding boxes) and the confirmation step have no UI.
15. The filing queue and credit reconciliation have no status view.
16. The copilot (four fixed queries) has no chat UI.
17. The CFO summary has no page.

---

## 3. Suggested next builds, in priority order

1. **Make the engine real** (item A1). Load ingested lines, run AUD-01 to AUD-09 per tenant, and write discrepancies to a store. Delete `build_reference_discrepancies` from the live path and keep it only as a demo fixture. Acceptance: upload the sample files and get the same six reference claims computed, not hardcoded. Start with AUD-09, which is already built.
2. **Partition the data and add login** (A2, A3). Without these, nothing else can be shown to a second customer.
3. **Shopify on a development store** (A4). One real OAuth round trip, one real order read, one real address write-back on a test customer. Keep the write-back gates and the fail-closed behavior.
4. **Surface what exists.** Build the AUD-09 and contract-review screens and a filing status page. Most of the engine is already built, so this is the fastest way to make the product visible.
5. **Decide the carrier path** (A5). Write a one-page decision with options, risks, and a recommendation. Pilot with one merchant and manual submission before any automation.
6. **Database move** (B6). Do it when the second customer is onboarded or production is scheduled, whichever comes first.
7. **Make the numbers defensible.** Replace the batch offsets with measured computation or remove them (fix items 2 and 3). Add a short methodology page that states what each number counts.
8. **Harden the landing and triage UI.** Fix the banner overlap (fix item 4), resolve the ScrollShowcase question (fix item 5), and run the Playwright checks on mobile and desktop.

---

## 4. Decisions needed from you

| Decision | Options | Recommendation |
|---|---|---|
| Carrier filing path | Carrier APIs; assisted manual filing; portal automation | Assisted manual filing first, with the queue as system of record |
| Verified-credit rate | Set a percentage in basis points | Decide before any customer is billed. Leave at 0 until then. |
| Deadline definition | Include batch estimate, or itemized only | Itemized only, with the batch shown separately and labelled as an estimate |
| Database timing | Now, at second customer, at production | At second customer, with the migration plan in this document |
| Video versus scroll-3D on the landing page | Pop-out video (needs rendering) or scroll-driven 3D | Scroll-driven 3D, unless video assets are available |
| Deck placeholders | Team, raise amount, use-of-funds split, contact | Fill in before the deck is shared. Team slide needs real names and background. |

---

## 5. Deck items that need your input

The deck (`docs/investor-deck/`) is marked as a draft. Bracketed items remain:

- Team names and backgrounds (slide 11)
- Raise amount, instrument, valuation, and use-of-funds percentages (slide 12)
- Contact name and email (slide 13)
- Verified-credit fee rate (slide 6)
- SAM and SOM (slide 7). Size bottom-up. The current market figures are global and cited.
- Competitive categories (slide 8). Benchmark named vendors before external use.
- Pilot customer and pipeline data (slide 9). The deck currently states a target, not traction.

Do not show traction claims to investors until a real customer's invoices have been audited through the product.
