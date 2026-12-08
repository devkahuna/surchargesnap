# Inputs I need from you

Companion to `docs/next-build-plan.md`. It lists what you have to supply — files, decisions,
accounts, approvals — to move each build step, in the plan's priority order. Everything marked
**blocking** stops that step; everything else can wait.

Two rules for anything you hand over:

- Real merchant data (invoices, addresses, orders) is PII. Put it in `data/inbox/` (gitignored),
  never in the repo tree proper.
- Secrets go in `.env` at the repo root only, never in this document, a deck, or a chat message.

---

## 1. For the next build: make the audit engine real

The engine today computes **AUD-07** (carrier billed the published 139 DIM divisor when your
contract grants a lower one) and **AUD-09** (3PL pick/pack and receiving above the SOW rate) from
uploaded files. Those two are real, not hardcoded. Everything else in triage, the PDF, and filing
still reads the hardcoded reference ledger.

AUD-07 and AUD-09 only fire when a **confirmed, compiled contract** carries the matching rate, so
contracts are the first thing to supply.

### 1.1 Contract PDFs — blocking for any finding at all

`POST /api/v1/contracts`, then `POST /api/v1/contracts/{id}/confirm` (a human confirms; the engine
only uses confirmed contracts).

- **2–3 real contracts or SOWs**, redacted, one per carrier/3PL you want to audit.
- **PDFs with a text layer.** Scanned/image-only PDFs are flagged `needs_review`, not read — the
  vision path isn't wired. If yours are scans, tell me and I'll price the OCR/vision step separately.
- The compiler currently matches specific phrasings, so expect your real documents to fail until we
  generalise it. That is the work, not a bug — but it needs your documents to work against:

| Term | Phrasing it looks for today | Used by |
|---|---|---|
| Vendor | `Vendor: <name>` | AUD-07 carrier match |
| Effective date | `Effective date: YYYY-MM-DD` | record only |
| DIM divisor | `DIM divisor of <2–4 digits>` | AUD-07 |
| Per-lb rate | `per-lb rate … $X.XX per lb` | AUD-07 valuation |
| Pick & pack fee | `pick and pack fee: $X.XX` | AUD-09 |
| Pallet receiving fee | `Pallet receiving fee: $X.XX per pallet` | AUD-09 |
| GSR refund waiver | `GSR … refund … waived` | future rule |

If your contracts say this differently (they will), give me the documents and I'll widen the
patterns and add a test per phrasing.

### 1.2 A real invoice set — recommended

`POST /api/v1/ingest/files` accepts CSV, XLSX, and EDI 210. Required columns (aliases in
[`mapping.py`](../apps/api/app/ingest/mapping.py) cover common variants):

| Canonical | Examples of accepted headers |
|---|---|
| invoice number | `Invoice Number`, `Invoice #`, `Invoice No` |
| tracking number | `Tracking Number`, `Tracking`, `Trk_Num`, `Express or Ground Tracking ID` |
| charge code | `Charge Category`, `Charge Code`, `Fee Type`, `Charge Type` |
| amount | `Net Amount`, `Net Charge Amount`, `Billed_Amount`, `Charge_Amount` |

Optional but valuable: `invoice date`, `charge description`, `billed weight`, `scanned dims`
(`18x14x10`). UPS billing exports and FedEx FBO exports are recognised by header signature; anything
else needs one alias hit or an AI-proposed mapping.

The repo already has usable fixtures (`data/samples/ups_billing_v61_sample.csv`,
`fedex_fbo_sample.csv`, `edi210_sample.edi`, `shipbob_3pl_sample.xlsx`). One real redacted invoice
per carrier is enough to prove the parsers on real layouts.

### 1.3 Ground truth for the six blocked rules — blocking for rules beyond AUD-07/09

`POST /api/v1/truth/csv` (UTF-8 CSV). Required columns: `oms_order_id`, `oms_status`,
`shipped_address`. Optional: `tracking_number`, `sku_code`, `carton_code`, `length_in`, `width_in`,
`height_in`, `ntep_weight_lb`, `cass_dpv_deliverable` (yes/no), `rdi_classification`
(commercial/residential/unknown). `oms_status` must be `fulfilled`, `cancelled`, `voided`, or
`unknown`.

What each blocked rule needs, in plain terms:

| Rule | What it checks | What you must export |
|---|---|---|
| AUD-01 | Billed weight above actual carton weight | WMS packing records: tracking number, carton, dims, scale weight, scan time |
| AUD-02 | Same, using prior-scan dimension history | WMS dimensioner history per carton/barcode |
| AUD-03 | Address correction / residential surcharge on a valid address | CASS/DPV result per order (`cass_dpv_deliverable`, `rdi_classification`) |
| AUD-04 | Residential delivery indicator misclassification | WMS/OMS `rdi_classification` per order |
| AUD-05 | Billed line not on the manifest / label | Manifest and label records: tracking number, label created time, service |
| AUD-08 | 3PL billed for orders that never shipped or were cancelled | OMS `oms_status` per order, plus the order ids the 3PL invoiced |

Also needed to firm up AUD-07: the caveat today is *"Actual weight is not ingested"*, so each
AUD-07 finding asks a human to confirm the billed weight is dimensional. Add **actual scale weight
per tracking number** and that caveat goes away.

### 1.4 One decision blocks the numbers you show

The triage strip says **$612.40** expires (includes the batch estimate); the PDF says **$29.25**
(itemized only). Pick one:

- **Itemized only, batch shown separately and labelled an estimate** — the plan's recommendation.
- Or keep the batch estimate in the headline number.

Until you choose, any number on a page or in the deck is unverified.

---

## 2. Decisions that gate later steps

Answer these in one message; each unblocks a build.

| # | Decision | Options | Gates |
|---|---|---|---|
| 1 | Carrier filing path | Assisted manual filing (queue as system of record) · carrier claims/billing APIs · portal automation | Step 5, and whether I need carrier credentials |
| 2 | Verified-credit fee | Basis points (`VERIFIED_CREDIT_FEE_BPS`) | Billing, deck slide 6, any invoice |
| 3 | Deadline definition | See §1.4 | Triage strip, PDF, deck |
| 4 | Database timing | Now · at second customer · at production | Step 6 migration |
| 5 | Login approach | Managed (Clerk/Auth0/Supabase Auth) · self-built email+password · SSO for enterprise | Step 2, and what accounts I need |
| 6 | Landing page | Scroll-driven 3D · pop-out video (needs a rendered asset) | Step 8 |
| 7 | Do the six reference cases stay on the live triage page as a labelled demo, or leave it? | — | Triage redesign |

---

## 3. Accounts and credentials

Create the account, then put the values in `.env` at the repo root (`.env.example` already lists
every variable with safe defaults). Nothing here is needed for steps 1–2.

| What | Variables | Needed for | Notes |
|---|---|---|---|
| LLM keys | `DEEPSEEK_API_KEY`, `OPENAI_API_KEY` | AI schema mapping for unrecognised layouts, evidence drafting | Optional — blank keeps the AI offline. Also confirm `LLM_FALLBACK_MODEL=openai:gpt-6-luna` exists on your account; it is unverified. |
| Shopify app (dev store) | `SHOPIFY_SHOP_DOMAIN`, `SHOPIFY_CLIENT_ID`, `SHOPIFY_CLIENT_SECRET` | Step 3: real OAuth, order read | Scopes today: `read_orders`. For the address write-back we must also add `write_customers` and wire the live writer (it is mock-only and fails closed). |
| Public HTTPS callback | `TRUTH_REDIRECT_BASE` | Shopify OAuth | Must be an https URL registered in the Shopify app's allowed redirect URLs. Either give me a staging host or approve running a local tunnel (cloudflared/ngrok). |
| ShipStation (optional) | `SHIPSTATION_API_KEY`, `SHIPSTATION_API_SECRET` | Second OMS source, weight/dims | Mock mode today |
| Carrier accounts | TBD by decision 1 | Live claims | UPS/FedEx developer accounts, client id/secret, account numbers. Requires written approval — see §4. |
| Stripe | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | Billing | Reserved; setting them fails closed because no live client exists yet. Test-mode keys first. |
| AWS KMS | `KMS_MASTER_KEY_ARN` (+ IAM credentials) | Key management | Reserved; fails closed today. |
| Postgres | connection string | Step 6 | Neon/Supabase/RDS all fine; needs the `pgvector`-free row-level-security path. |
| Fly.io | `FLY_API_TOKEN`, org slug | Deployment | `flyctl` is not installed here and there is no account. |
| Domain / DNS | hostname(s) for web + API | Deployment, Shopify callback | |
| Error tracking (optional) | Sentry DSN or similar | Observability | |

Merchant-side secrets I can generate for you once you choose: `LOCAL_DATA_KEY` (Fernet) and
`TENANT_API_KEYS` (`key:tenant` pairs, comma-separated).

---

## 4. Written approvals and legal

These are standing constraints; I won't relax them without a new instruction from you.

1. **Carrier filing.** No automated submission to any live portal without your written approval and
   a configured, human-approved account. Live mode fails closed by design.
2. **Claim language.** Any external statement about recovery amounts needs legal review of carrier
   terms and claim-window rules.
3. **PII handling.** Address and order data are PII. I need your retention/deletion rules and a DPA
   template before a real merchant's data is loaded.
4. **Deck claims.** No traction numbers until a real customer's invoices have been audited through
   the product.

---

## 5. Deck inputs

From §5 of the plan, all still bracketed:

- Team names and backgrounds (team slide)
- Raise amount, instrument, valuation, use-of-funds split
- Contact name and email
- Verified-credit fee rate (depends on decision 2)
- SAM/SOM built bottom-up with your assumptions; the current figures are global and cited
- Competitor set to benchmark by name
- Pilot customer and pipeline data, if any
- Brand video asset, only if you pick the video landing option

---

## 6. What I can start with no input from you

So you know what isn't blocked:

- Per-tenant partitioning of charge lines, truth store, and audit ledger, with cross-tenant tests
  (step 2) — needs decision 5 only for the login half.
- Removing the hardcoded ledger and batch offsets from the live path, keeping the reference cases as
  a labelled fixture (steps 1 and 7, minus any number you must choose).
- UI surfaces for AUD-09 findings, contract review with confirmation, filing status, CFO summary
  (step 4).
- The triage banner overlap fix and the Playwright desktop/mobile pass (step 8).
- The one-page carrier-path options memo (step 5) — the decision stays yours.

---

## Short version — the five things that unblock the most

1. **Two or three real contracts/SOWs as text-layer PDFs** (unblocks every finding).
2. **One real redacted invoice per carrier** (unblocks trusting the parsers).
3. **A WMS/OMS/address export per the §1.3 column list** (unblocks AUD-01 to AUD-05 and AUD-08).
4. **Answers to decisions 1–5** (unblocks carrier path, billing, deadlines, database, login).
5. **Shopify app credentials plus an https callback URL** (unblocks the only live integration).
