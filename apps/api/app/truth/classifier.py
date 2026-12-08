"""Deterministic truth classifier: CASS/DPV deliverability, RDI class, cancelled orders.

No AI and no arithmetic on money here. Every flag is a plain rule over the stored truth.
"""
from __future__ import annotations

from app.truth.schemas import Classification, TruthRecord

CANCELLED_STATUSES = {"cancelled", "voided"}


def classify(record: TruthRecord) -> Classification:
    cancelled = record.oms_status in CANCELLED_STATUSES
    flags: list[str] = []
    if cancelled:
        flags.append("cancelled_order")
    if record.cass_dpv_deliverable is False:
        flags.append("undeliverable_address")
    elif record.cass_dpv_deliverable is None:
        flags.append("cass_unverified")
    if record.rdi_classification == "unknown":
        flags.append("rdi_unverified")
    if record.dims_in is None:
        flags.append("missing_dims")
    if record.ntep_weight_lb is None:
        flags.append("missing_ntep_weight")
    return Classification(
        source=record.source,
        oms_order_id=record.oms_order_id,
        tracking_number=record.tracking_number,
        deliverable=record.cass_dpv_deliverable,
        rdi_classification=record.rdi_classification,
        cancelled=cancelled,
        flags=flags,
    )
