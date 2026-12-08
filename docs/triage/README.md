# Forensic triage redesign: before and after

Screenshots (1440×900 and 390 px):
- `before-desktop-1440x900.png`, `before-mobile-390.png`
- `after-desktop-1440x900.png`, `after-mobile-390.png`
- `after-filed-toast.png`: confirmation after a test filing

## What changed and why

1. **The queue is on the first screen.** Title is "Forensic triage". A context line shows the tenant, audit period, and invoice verification (4/5 verified, 1 mismatch). The duplicate "Open Cubic Cliff Lab" header button is removed; the sidebar link is the single entry point. The sidebar is narrowed from 248 px to 236 px so the ledger has more room.
2. **The summary has a hierarchy.** The recoverable pipeline is the one dark-spruce hero card. Spend audited and the monthly prevention estimate are smaller, and each states its period. Phones show the two supporting cards side by side.
3. **The deadline appears once, next to the queue:** "19 FedEx adjustments worth $612.40 expire in 4 days." with a "View expiring" filter. The count and amount come from the summary. The "4 days" is the soonest itemized expiry.
4. **Rows lead with the discrepancy.** The rule name is the primary line. The rule ID, carrier, and tracking number sit on a quiet mono line. Expected, billed, and variance are right-aligned with tabular figures. Variance is the emphasized figure: vermilion for overcharges, amber for held claims. The routing chip includes the confidence score. The J/K hint sits beside the ledger.
5. **Filing scope is explicit.** Each ready row has a checkbox, and held rows are locked. The bar states the count and total before any action: "Filing 5 itemized claims $116.55". "Review filing" opens a confirmation that repeats the count and total, and Escape cancels. The scope bar also notes the background batch that is not itemized here.
6. **Identity.** The page uses the landing page's tokens: warm canvas, spruce accent, Plus Jakarta headings, JetBrains Mono for references and figures, and vermilion only for overcharges. Filters and headings are sentence case.

## Accessibility and keyboard

- J/K or arrow keys move the selection, Enter inspects, and Space toggles inclusion.
- Rows are focusable, and a 2 px spruce focus ring is distinct from the selection tint.
- Filters use `aria-pressed`. The confirmation is a labelled `alertdialog`.

## Verification (automated browser checks)

- 6 rows fully visible at 1440×900 with the deadline on the first screen.
- No horizontal overflow at 1440 or 390 px.
- J/J/K moves the selection correctly. Tab focus shows the ring. Enter selects the row.
- The held row checkbox is disabled.
- The expiring filter shows 2 rows. Unchecking a row drops the scope to 4, and re-checking restores 5.
- Escape cancels the confirmation. Confirm shows the toast.
- No non-GET requests were made, so filing sends nothing to a carrier.
- No page errors.

## Open issues for the owner

- **Filing scope changed.** The old button filed "118 claims ($3,900.40)" but only toggled the 5 itemized rows. The new action files only the itemized, checked claims ($116.55). Confirm this is the intended scope.
- **Backend figures are partly synthetic.** In `sample_ledger.py`, the summary adds fixed offsets: 468,535¢ to the recoverable pipeline (about 97% of the $4,801.90 headline) and 378,385¢ to the auto-ready total. The expiring count of 19 is hardcoded. The UI now labels the itemized part, but the headline needs real line items before it is shown to customers.
- **Filing is still a preview.** The confirmation queues nothing. Carrier and 3PL submission is not implemented.
