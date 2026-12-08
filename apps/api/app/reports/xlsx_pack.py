"""Dispute XLSX pack (OOXML). Amounts are written as exact Decimal dollars next to the integer cents."""
from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.reports.evidence import evidence_text
from app.reports.money_format import cents_to_decimal
from app.reports.selection import OutboundScope
from app.schemas.audit import AuditDiscrepancy

SPRUCE = "0B4F3F"
HEADER_FONT = Font(name="Calibri", bold=True, color="FFFFFF")
HEADER_FILL = PatternFill("solid", fgColor=SPRUCE)
USD_FORMAT = '"$"#,##0.00;-"$"#,##0.00'


def _header(ws, columns: list[tuple[str, int]]) -> None:
    for col_idx, (title, width) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=col_idx, value=title)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 22


def build_xlsx(scope: OutboundScope, histograms: dict, tenant: str, period: str) -> bytes:
    wb = Workbook()

    # Summary: the total is a SUM over the claims sheet, so it stays consistent if rows change.
    summary = wb.active
    summary.title = "Summary"
    summary["A1"] = "Dispute pack"
    summary["A1"].font = Font(name="Calibri", bold=True, size=14, color=SPRUCE)
    summary["A2"] = tenant
    summary["A3"] = period
    summary["A5"] = "Itemized claims in this pack"
    summary["B5"] = len(scope.included)
    summary["A6"] = "Recoverable, itemized (USD)"
    summary["B6"] = "=SUM(Disputes!F:F)"
    summary["B6"].number_format = USD_FORMAT
    summary["A7"] = "Recoverable, itemized (integer cents)"
    summary["B7"] = "=SUM(Disputes!E:E)"
    summary["A8"] = "Held for box fix, not in this pack"
    summary["B8"] = len(scope.held)
    summary["A10"] = (
        "Amounts are integer cents calculated by the exact-cent engine. The AI writer did not perform any arithmetic. "
        "Batch-level estimates from the weekly ledger are excluded from this pack."
    )
    summary["A10"].alignment = Alignment(wrap_text=True, vertical="top")
    summary.column_dimensions["A"].width = 40
    summary.column_dimensions["B"].width = 22

    disputes = wb.create_sheet("Disputes")
    _header(
        disputes,
        [
            ("Claim ID", 18),
            ("Rule", 10),
            ("Rule name", 44),
            ("Pillar", 16),
            ("Variance (cents)", 16),
            ("Variance (USD)", 16),
            ("Expected (USD)", 15),
            ("Billed (USD)", 15),
            ("Vendor", 12),
            ("Invoice", 18),
            ("Tracking", 22),
            ("Days to cutoff", 14),
            ("Confidence", 12),
            ("Routing", 14),
        ],
    )
    for row_idx, d in enumerate(scope.included, start=2):
        rec = d.carrier_record
        disputes.cell(row=row_idx, column=1, value=d.id)
        disputes.cell(row=row_idx, column=2, value=d.rule_id)
        disputes.cell(row=row_idx, column=3, value=d.rule_name)
        disputes.cell(row=row_idx, column=4, value=d.pillar)
        disputes.cell(row=row_idx, column=5, value=int(d.variance_cents))
        c = disputes.cell(row=row_idx, column=6, value=cents_to_decimal(d.variance_cents))
        c.number_format = USD_FORMAT
        c = disputes.cell(row=row_idx, column=7, value=cents_to_decimal(rec.expected_cents))
        c.number_format = USD_FORMAT
        c = disputes.cell(row=row_idx, column=8, value=cents_to_decimal(rec.billed_cents))
        c.number_format = USD_FORMAT
        disputes.cell(row=row_idx, column=9, value=rec.vendor)
        disputes.cell(row=row_idx, column=10, value=rec.invoice_number)
        disputes.cell(row=row_idx, column=11, value=d.tracking_number)
        disputes.cell(row=row_idx, column=12, value=int(rec.days_until_dispute_cutoff))
        disputes.cell(row=row_idx, column=13, value=float(d.confidence_score))
        disputes.cell(row=row_idx, column=14, value=d.routing)

    evidence = wb.create_sheet("Evidence")
    _header(
        evidence,
        [
            ("Claim ID", 18),
            ("Diagnosis", 60),
            ("Tariff basis", 50),
            ("OMS order", 14),
            ("OMS status", 12),
            ("Carton", 18),
            ("CASS/DPV deliverable", 20),
            ("RDI", 12),
            ("Evidence text", 90),
            ("Text source", 12),
        ],
    )
    for row_idx, d in enumerate(scope.included, start=2):
        text, source = evidence_text(d)
        wms = d.wms_truth
        values = [
            d.id,
            d.diagnosis_summary,
            d.tariff_citation,
            wms.oms_order_id,
            wms.oms_status,
            wms.carton_code,
            "yes" if wms.cass_dpv_deliverable else "no",
            wms.rdi_classification,
            text,
            source,
        ]
        for col_idx, value in enumerate(values, start=1):
            cell = evidence.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    hist = wb.create_sheet("Histograms")
    hist["A1"] = histograms["window"]
    hist["A1"].font = Font(bold=True, color=SPRUCE)
    hist["A3"], hist["B3"], hist["C3"] = "Variance size", "Claims", "Total (USD)"
    for col in ("A3", "B3", "C3"):
        hist[col].font = HEADER_FONT
        hist[col].fill = HEADER_FILL
    for i, bucket in enumerate(histograms["variance_by_size"], start=4):
        hist.cell(row=i, column=1, value=bucket["bucket"])
        hist.cell(row=i, column=2, value=bucket["claims"])
        c = hist.cell(row=i, column=3, value=cents_to_decimal(bucket["cents"]))
        c.number_format = USD_FORMAT
    start = 4 + len(histograms["variance_by_size"]) + 1
    hist.cell(row=start, column=1, value="Scan match rate").font = HEADER_FONT
    hist.cell(row=start, column=1).fill = HEADER_FILL
    hist.cell(row=start, column=2, value="Claims").font = HEADER_FONT
    hist.cell(row=start, column=2).fill = HEADER_FILL
    for i, bucket in enumerate(histograms["scan_match_rate"], start=start + 1):
        hist.cell(row=i, column=1, value=bucket["bucket"])
        hist.cell(row=i, column=2, value=bucket["claims"])
    hist.column_dimensions["A"].width = 26
    hist.column_dimensions["B"].width = 12
    hist.column_dimensions["C"].width = 16

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
