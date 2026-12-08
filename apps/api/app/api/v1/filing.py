from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.tenancy import current_tenant
from app.filing import queue

router = APIRouter()


class EnqueueIn(BaseModel):
    claim_ids: list[str]
    confirmed: bool = False  # a person must check the scope before anything is queued


class EnqueueOut(BaseModel):
    queued: list[queue.Filing]
    refused: list[queue.RefusedClaim]


class CreditBatchIn(BaseModel):
    memos: list[queue.CreditMemo]


@router.get("/filings", response_model=list[queue.Filing], tags=["Filing"])
def get_filings(tenant: str = Depends(current_tenant)) -> list[queue.Filing]:
    return queue.list_filings(tenant)


@router.post("/filings", response_model=EnqueueOut, tags=["Filing"])
def post_filings(body: EnqueueIn, tenant: str = Depends(current_tenant)) -> EnqueueOut:
    if not body.confirmed:
        raise HTTPException(status_code=409, detail="filing needs explicit confirmation of the claim scope")
    if not body.claim_ids:
        raise HTTPException(status_code=400, detail="no claim IDs given")
    queued, refused = queue.enqueue(tenant, body.claim_ids)
    return EnqueueOut(queued=queued, refused=refused)


@router.post("/filings/{claim_id}/submit", response_model=queue.Filing, tags=["Filing"])
def post_submit(claim_id: str, tenant: str = Depends(current_tenant)) -> queue.Filing:
    try:
        return queue.submit(tenant, claim_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="no filing for this claim") from exc


@router.post("/credit-memos/reconcile", response_model=list[queue.CreditResult], tags=["Filing"])
def post_reconcile(body: CreditBatchIn, tenant: str = Depends(current_tenant)) -> list[queue.CreditResult]:
    return queue.reconcile_credits(tenant, body.memos)
