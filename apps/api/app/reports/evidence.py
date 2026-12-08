"""Tariff evidence text for each claim.

The AI writer is offline in this sandbox (no provider key). Where a claim already carries a stored
narrative, that narrative is used. Otherwise a deterministic template is filled from the claim's own
fields. Neither path does arithmetic: amounts are passed in as formatted integer-cents strings.
"""
from __future__ import annotations

from app.reports.money_format import cents_to_usd
from app.schemas.audit import AuditDiscrepancy


def evidence_text(item: AuditDiscrepancy) -> tuple[str, str]:
    """Returns (text, source) where source is 'stored' or 'template'."""
    stored = (item.drafted_dispute_narrative or "").strip()
    if stored:
        return stored, "stored"
    rec = item.carrier_record
    wms = item.wms_truth
    text = (
        f"{item.rule_id} {item.rule_name}. {rec.vendor} invoice {rec.invoice_number} bills "
        f"{cents_to_usd(rec.billed_cents)} against an expected {cents_to_usd(rec.expected_cents)} for tracking "
        f"{item.tracking_number}. Variance {cents_to_usd(item.variance_cents, signed=True)}. "
        f"Tariff basis: {item.tariff_citation}. WMS order {wms.oms_order_id} is {wms.oms_status}; "
        f"carton {wms.carton_code}; CASS/DPV deliverable: {'yes' if wms.cass_dpv_deliverable else 'no'}; "
        f"RDI: {wms.rdi_classification}."
    )
    return text, "template"
