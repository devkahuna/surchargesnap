"""Step 04 routes: outbound executive PDF, dispute XLSX pack, DuckDB histograms."""
from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.engine.sample_ledger import build_reference_discrepancies
from app.reports.histograms import build_histograms
from app.reports.pdf_report import build_html, render_pdf
from app.reports.selection import select_outbound
from app.reports.xlsx_pack import build_xlsx

router = APIRouter(prefix="/reports", tags=["Reports"])

TENANT = "Hearth & Cast Cookware Co."
PERIOD = "Week 48 · Nov 16 – Nov 29, 2026"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/histograms")
def histograms(ids: list[str] | None = Query(default=None)) -> dict:
    items = build_reference_discrepancies()
    scope = select_outbound(items, ids)
    return build_histograms(scope.included)


@router.get("/disputes.xlsx")
def disputes_xlsx(ids: list[str] | None = Query(default=None)) -> Response:
    items = build_reference_discrepancies()
    scope = select_outbound(items, ids)
    hist = build_histograms(scope.included)
    body = build_xlsx(scope, hist, TENANT, PERIOD)
    return Response(
        content=body,
        media_type=XLSX_TYPE,
        headers={"Content-Disposition": 'attachment; filename="surchargesnap-dispute-pack.xlsx"'},
    )


@router.get("/audit-pack.pdf")
def audit_pack_pdf(ids: list[str] | None = Query(default=None)) -> Response:
    items = build_reference_discrepancies()
    scope = select_outbound(items, ids)
    hist = build_histograms(scope.included)
    html = build_html(scope, hist, TENANT, PERIOD, date.today())  # date kept for future use; not printed
    body = render_pdf(html)
    return Response(
        content=body,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="surchargesnap-executive-audit.pdf"'},
    )
