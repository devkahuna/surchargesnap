from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.tenancy import current_tenant
from app.writeback import address

router = APIRouter()


class ProposeIn(BaseModel):
    oms_order_id: str
    shopify_customer_id: str
    current_address: str
    proposed_address: str


class ApplyIn(BaseModel):
    proposal: address.AddressProposal
    confirmed: bool = False


@router.post("/writeback/address/propose", response_model=address.AddressProposal, tags=["Write-back"])
def propose_address(body: ProposeIn, tenant: str = Depends(current_tenant)) -> address.AddressProposal:
    try:
        return address.propose(body.oms_order_id, body.shopify_customer_id, body.current_address, body.proposed_address)
    except address.WritebackRefused as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/writeback/address/apply", response_model=address.WritebackResult, tags=["Write-back"])
def apply_address(body: ApplyIn, tenant: str = Depends(current_tenant)) -> address.WritebackResult:
    try:
        return address.apply(tenant, body.proposal, body.confirmed)
    except address.WritebackRefused as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
