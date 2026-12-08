"""Filing queue. Every claim passes the same gates before it can be filed. Money is integer cents."""
from __future__ import annotations

import json
from datetime import UTC, datetime

from pydantic import BaseModel

from app.core.tenancy import tenant_file
from app.engine.sample_ledger import build_reference_discrepancies
from app.filing.portal import FilingRequest, PortalNotConfigured, adapter_for

FILINGS_NAME = "filings.json"



class Filing(BaseModel):
    claim_id: str
    carrier: str
    reference: str
    amount_cents: int
    status: str  # queued | submitted | credited | partial | denied | needs_manual | failed
    idempotency_key: str
    portal_ref: str | None = None
    credited_cents: int = 0
    created_at: str
    updated_at: str
    note: str = ""


class RefusedClaim(BaseModel):
    claim_id: str
    reason: str


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _path(tenant: str):
    return tenant_file(tenant, FILINGS_NAME)


def _load(tenant: str) -> dict[str, dict]:
    path = _path(tenant)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _save(tenant: str, data: dict[str, dict]) -> None:
    _path(tenant).write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_filings(tenant: str) -> list[Filing]:
    return [Filing(**v) for v in _load(tenant).values()]


def _gate(claim_id: str) -> tuple[object | None, str | None]:
    """Return (discrepancy, None) when the claim may be filed, or (None, reason) when it may not."""
    items = {d.id: d for d in build_reference_discrepancies()}
    d = items.get(claim_id)
    if d is None:
        return None, "unknown claim"
    if d.routing == "packaging_lab":
        return None, "held: packaging lab routing is never filed with a carrier"
    if d.routing not in {"auto_dispute", "review_queue"}:
        return None, f"routing '{d.routing}' is not disputable"
    if d.carrier_record.days_until_dispute_cutoff <= 0:
        return None, "dispute window has closed"
    if d.variance_cents <= 0:
        return None, "no positive variance to recover"
    return d, None


def enqueue(tenant: str, claim_ids: list[str]) -> tuple[list[Filing], list[RefusedClaim]]:
    """Queue claims for filing. Idempotent: a claim already open or filed is returned, not re-queued."""
    data = _load(tenant)
    queued: list[Filing] = []
    refused: list[RefusedClaim] = []
    for claim_id in dict.fromkeys(claim_ids):  # de-duplicate, keep order
        existing = data.get(claim_id)
        if existing and existing["status"] not in {"failed"}:
            queued.append(Filing(**existing))
            continue
        d, reason = _gate(claim_id)
        if reason:
            refused.append(RefusedClaim(claim_id=claim_id, reason=reason))
            continue
        vendor = d.carrier_record.vendor
        carrier_ok = vendor in {"UPS", "FedEx"}
        now = _now()
        filing = Filing(
            claim_id=claim_id,
            carrier=vendor,
            reference=d.tracking_number,
            amount_cents=d.variance_cents,
            status="queued" if carrier_ok else "needs_manual",
            idempotency_key=f"{claim_id}:{d.variance_cents}",
            created_at=now,
            updated_at=now,
            note="" if carrier_ok else f"no portal adapter for {vendor}; file manually",
        )
        data[claim_id] = filing.model_dump()
        queued.append(filing)
    _save(tenant, data)
    return queued, refused


def submit(tenant: str, claim_id: str) -> Filing:
    data = _load(tenant)
    if claim_id not in data:
        raise KeyError(claim_id)
    record = data[claim_id]
    if record["status"] != "queued":
        return Filing(**record)  # never submit twice
    req = FilingRequest(
        claim_id=claim_id,
        carrier=record["carrier"],
        reference=record["reference"],
        amount_cents=record["amount_cents"],
        idempotency_key=record["idempotency_key"],
    )
    try:
        portal_ref = adapter_for(record["carrier"]).submit(req)
    except PortalNotConfigured as exc:
        record.update(status="failed", note=str(exc), updated_at=_now())
    else:
        record.update(status="submitted", portal_ref=portal_ref, updated_at=_now())
    data[claim_id] = record
    _save(tenant, data)
    return Filing(**record)


class CreditMemo(BaseModel):
    credit_ref: str
    portal_ref: str | None = None  # the confirmation the carrier quoted
    claim_id: str | None = None    # or our claim ID
    amount_cents: int


class CreditResult(BaseModel):
    credit_ref: str
    matched_claim_id: str | None
    outcome: str  # settled | partial | over_credit | unmatched
    expected_cents: int | None = None
    credited_cents: int
    note: str = ""


def reconcile_credits(tenant: str, memos: list[CreditMemo]) -> list[CreditResult]:
    """Match credit memos to submitted filings by portal reference or claim ID. Exact integer comparison, no tolerance."""
    data = _load(tenant)
    by_portal = {v["portal_ref"]: k for k, v in data.items() if v.get("portal_ref")}
    results: list[CreditResult] = []
    for memo in memos:
        claim_id = memo.claim_id or (by_portal.get(memo.portal_ref) if memo.portal_ref else None)
        record = data.get(claim_id) if claim_id else None
        if record is None or record["status"] not in {"submitted", "partial"}:
            results.append(CreditResult(credit_ref=memo.credit_ref, matched_claim_id=None, outcome="unmatched", credited_cents=memo.amount_cents, note="no open submitted filing matches this credit"))
            continue
        total = record["credited_cents"] + memo.amount_cents
        expected = record["amount_cents"]
        if total < expected:
            outcome, status = "partial", "partial"
        elif total == expected:
            outcome, status = "settled", "credited"
        else:
            outcome, status = "over_credit", "partial"
        record.update(credited_cents=total, status=status, updated_at=_now())
        data[record["claim_id"]] = record
        results.append(CreditResult(credit_ref=memo.credit_ref, matched_claim_id=record["claim_id"], outcome=outcome, expected_cents=expected, credited_cents=total, note="" if outcome != "over_credit" else "credited more than the filed amount; check the memo"))
    _save(tenant, data)
    return results
