# Step 04 status: executive PDF, dispute XLSX pack, DuckDB histograms

## Built (apps/api)
- `app/reports/selection.py`: outbound scope. Held (`packaging_lab`) claims never enter a pack, even when requested by ID. Unknown IDs are reported.
- `app/reports/money_format.py`: integer-cents formatting. Floats are rejected with `TypeError`.
- `app/reports/histograms.py`: DuckDB histograms over the claim set. Variance buckets are integer cents. Scan match rates are integer percent.
- `app/reports/evidence.py`: evidence text. Uses the stored narrative when present, otherwise a deterministic template. No AI call.
- `app/reports/xlsx_pack.py`: OOXML workbook with Summary, Disputes, Evidence, and Histograms sheets. Dollar cells are exact `Decimal` values beside integer cents. Summary totals are SUM formulas.
- `app/reports/pdf_report.py`: WeasyPrint executive audit. Brand palette, no emoji, draft note, held-claims section.
- `app/api/v1/reports.py`: `GET /reports/audit-pack.pdf`, `GET /reports/disputes.xlsx`, `GET /reports/histograms`. All accept repeated `ids` parameters.

## Built (apps/web)
- Triage scope bar: **Executive PDF** and **Dispute XLSX** links. Each carries exactly the checked claims. When nothing is checked, both links are disabled, because the API treats a missing `ids` parameter as "all disputable claims".

## Verification
- `tests/test_reports.py`: 22 tests covering money formatting, the held-claim safeguard, unknown IDs, histogram totals, XLSX sheets and exact amounts, the summary formulas, evidence text, the PDF, and the routes. Total `apps/api`: 60 passed.
- Browser: the PDF and XLSX downloads arrive with the right names. Unchecking all claims disables both links. No page errors.
- PDF rendered to images: 3 pages. Layout checked on pages 1 and 2.

## Known gaps and decisions needed
1. **Two different deadline numbers.** The triage deadline strip shows $612.40 expiring, from the summary, which includes the batch offset. The PDF shows $29.25 across the two itemized expiring claims. The PDF is the one to trust for customers. Choose whether the triage strip should also use itemized numbers.
2. **Narratives are sample text.** The stored narratives in the fixtures were not reviewed. The PDF is marked "Draft for review". Do not send these to carriers until each narrative is checked against evidence.
3. **The AI tariff evidence writer is offline.** Nothing calls a model. The stored narrative or the template is used.
4. **Scan histograms are thin.** They cover only the six featured claims, using their 90-day WMS scan counts. They are not full scan-event histograms, which need a scan-event source that does not exist yet.
5. **Production needs Pango** for WeasyPrint.
6. **No date is printed on the PDF.** The sandbox clock does not match the user's local date, so the report omits the stamp.
