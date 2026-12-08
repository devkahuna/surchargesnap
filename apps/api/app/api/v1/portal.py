"""CFO partner portal API: read-only summary and metering, scoped to the caller's tenant. Money is integer cents."""
from fastapi import APIRouter, Depends

from app.billing import metering
from app.contracts import vault
from app.core.tenancy import current_tenant
from app.filing import queue
from app.writeback import address

router = APIRouter()


@router.get("/portal/summary", tags=["CFO Portal"])
def portal_summary(tenant: str = Depends(current_tenant)) -> dict:
    filings = queue.list_filings(tenant)
    by_status: dict[str, int] = {}
    for f in filings:
        by_status[f.status] = by_status.get(f.status, 0) + 1
    submitted = [f for f in filings if f.status in {"submitted", "partial"}]
    contracts = vault.list_contracts(tenant)
    writebacks = address._load(tenant)
    return {
        "tenant": tenant,
        "filings_by_status": by_status,
        "credited_cents": sum(f.credited_cents for f in filings),
        "outstanding_cents": sum(max(0, f.amount_cents - f.credited_cents) for f in submitted),
        "needs_manual": by_status.get("needs_manual", 0),
        "failed": by_status.get("failed", 0),
        "contracts": {"total": len(contracts), "confirmed": sum(1 for c in contracts if c.get("confirmed"))},
        "writebacks_applied": sum(1 for w in writebacks.values() if w["status"] == "applied"),
        "billing": metering.usage_summary(tenant),
    }


@router.post("/billing/meter", tags=["CFO Portal"])
def meter(tenant: str = Depends(current_tenant)) -> dict:
    return metering.meter_settled(tenant)
