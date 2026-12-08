"""Step 04: executive PDF, dispute XLSX pack, DuckDB histograms, outbound scope safeguards."""
import io
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.engine.sample_ledger import build_reference_discrepancies
from app.reports.evidence import evidence_text
from app.reports.histograms import build_histograms
from app.reports.money_format import cents_to_decimal, cents_to_usd
from app.reports.pdf_report import build_html, render_pdf
from app.reports.selection import select_outbound
from app.reports.xlsx_pack import build_xlsx
from datetime import date

HELD_ID = "DSC-2026-0896"
AUTO_IDS = ["DSC-2026-0891", "DSC-2026-0892", "DSC-2026-0893", "DSC-2026-0894", "DSC-2026-0895"]
AUTO_TOTAL_CENTS = 5350 + 2550 + 2525 + 855 + 375  # 11,655 cents = $116.55


def _items():
    return build_reference_discrepancies()


# ---------- money formatting ----------
@pytest.mark.parametrize(
    "cents, expected",
    [(0, "$0.00"), (5, "$0.05"), (-150, "-$1.50"), (1234567, "$12,345.67")],
)
def test_cents_format_exactly(cents, expected):
    assert cents_to_usd(cents) == expected


def test_signed_format_marks_positive_variance():
    assert cents_to_usd(5350, signed=True) == "+$53.50"


@pytest.mark.parametrize("bad", [12.5, "1250", None, True])
def test_money_rejects_non_integer_cents(bad):
    with pytest.raises(TypeError):
        cents_to_usd(bad)
    with pytest.raises(TypeError):
        cents_to_decimal(bad)


# ---------- outbound scope safeguards ----------
def test_default_scope_is_all_disputable_and_excludes_held():
    scope = select_outbound(_items())
    assert [d.id for d in scope.included] == AUTO_IDS
    assert [d.id for d in scope.held] == [HELD_ID]


def test_requesting_a_held_claim_never_includes_it():
    scope = select_outbound(_items(), ids=[HELD_ID, AUTO_IDS[0]])
    assert [d.id for d in scope.included] == [AUTO_IDS[0]]


def test_unknown_ids_are_reported_not_silently_dropped():
    scope = select_outbound(_items(), ids=["DSC-NOPE", AUTO_IDS[1]])
    assert scope.unknown_ids == ["DSC-NOPE"]
    assert [d.id for d in scope.included] == [AUTO_IDS[1]]


# ---------- histograms reconcile to the integer total ----------
def test_histogram_buckets_sum_to_the_scope_total_in_integer_cents():
    scope = select_outbound(_items())
    hist = build_histograms(scope.included)
    assert sum(b["claims"] for b in hist["variance_by_size"]) == len(scope.included)
    assert sum(b["cents"] for b in hist["variance_by_size"]) == AUTO_TOTAL_CENTS
    assert all(isinstance(b["cents"], int) for b in hist["variance_by_size"])


def test_scan_histogram_counts_each_claim_once_with_integer_percent():
    scope = select_outbound(_items())
    hist = build_histograms(scope.included)
    assert sum(b["claims"] for b in hist["scan_match_rate"]) == len(scope.included)
    assert all(isinstance(d["match_pct"], int) for d in hist["scan_detail"])


# ---------- XLSX pack (OOXML) ----------
def _workbook(ids=None):
    scope = select_outbound(_items(), ids)
    hist = build_histograms(scope.included)
    data = build_xlsx(scope, hist, "Hearth & Cast Cookware Co.", "Week 48")
    return load_workbook(io.BytesIO(data)), scope


def test_xlsx_has_expected_sheets_and_one_row_per_included_claim():
    wb, scope = _workbook()
    assert wb.sheetnames == ["Summary", "Disputes", "Evidence", "Histograms"]
    disputes = wb["Disputes"]
    assert disputes.max_row - 1 == len(scope.included)
    assert [disputes.cell(row=r, column=1).value for r in range(2, disputes.max_row + 1)] == AUTO_IDS


def test_xlsx_amounts_are_exact_and_match_integer_cents():
    wb, scope = _workbook()
    disputes = wb["Disputes"]
    for row, d in zip(range(2, disputes.max_row + 1), scope.included):
        cents_cell = disputes.cell(row=row, column=5).value
        usd_cell = disputes.cell(row=row, column=6).value
        assert cents_cell == d.variance_cents and isinstance(cents_cell, int)
        assert Decimal(str(usd_cell)) == Decimal(d.variance_cents) / Decimal(100)


def test_xlsx_summary_uses_formulas_over_the_claims_sheet():
    wb, _ = _workbook()
    summary = wb["Summary"]
    assert summary["B6"].value == "=SUM(Disputes!F:F)"
    assert summary["B7"].value == "=SUM(Disputes!E:E)"
    assert summary["B5"].value == len(AUTO_IDS)
    assert summary["B8"].value == 1  # the held claim is counted as excluded, not included


def test_xlsx_held_claim_is_absent_from_disputes_sheet():
    wb, _ = _workbook(ids=[HELD_ID])
    assert wb["Disputes"].max_row == 1  # header only


# ---------- evidence text ----------
def test_evidence_uses_stored_narrative_when_present():
    item = _items()[0]
    text, source = evidence_text(item)
    assert source == "stored" and text == item.drafted_dispute_narrative.strip()


def test_evidence_template_is_used_when_no_narrative_is_stored():
    item = _items()[0].model_copy(update={"drafted_dispute_narrative": ""})
    text, source = evidence_text(item)
    assert source == "template"
    assert "$68.30" in text and "$14.80" in text and "+$53.50" in text


# ---------- PDF ----------
def test_pdf_renders_with_totals_held_section_and_no_emoji():
    scope = select_outbound(_items())
    hist = build_histograms(scope.included)
    html = build_html(scope, hist, "Hearth & Cast Cookware Co.", "Week 48", date(2026, 11, 29))
    assert "$116.55" in html
    assert "Held for box fix, not filed" in html
    assert all(not (0x1F300 <= ord(ch) <= 0x1FAFF or 0x2600 <= ord(ch) <= 0x27BF) for ch in html)
    pdf = render_pdf(html)
    assert pdf.startswith(b"%PDF-") and len(pdf) > 5000


# ---------- API ----------
def test_report_routes_serve_office_and_pdf_types_with_scope_applied():
    from app.main import app

    client = TestClient(app)
    xlsx = client.get("/api/v1/reports/disputes.xlsx")
    assert xlsx.status_code == 200
    assert xlsx.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    assert "attachment" in xlsx.headers["content-disposition"]

    pdf = client.get("/api/v1/reports/audit-pack.pdf", params={"ids": [AUTO_IDS[0]]})
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
    assert pdf.headers["content-type"] == "application/pdf"

    hist = client.get("/api/v1/reports/histograms", params={"ids": [AUTO_IDS[0], HELD_ID]}).json()
    assert hist["claim_count"] == 1
