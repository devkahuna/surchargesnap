from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.contracts import vault
from app.core.tenancy import current_tenant
from app.recon.threepl import ThreePLReport, reconcile_live_3pl

router = APIRouter()

MAX_CONTRACT_BYTES = 10 * 1024 * 1024


@router.get("/recon/3pl", response_model=ThreePLReport, tags=["3PL Reconcile"])
def get_3pl_reconciliation(tenant: str = Depends(current_tenant)) -> ThreePLReport:
    return reconcile_live_3pl(tenant)


@router.get("/contracts", tags=["Contract Vault"])
def list_contracts(tenant: str = Depends(current_tenant)) -> list[dict]:
    return vault.list_contracts(tenant)


@router.post("/contracts", tags=["Contract Vault"])
async def upload_contract(file: UploadFile = File(...), tenant: str = Depends(current_tenant)) -> dict:
    data = await file.read(MAX_CONTRACT_BYTES + 1)
    if len(data) > MAX_CONTRACT_BYTES:
        raise HTTPException(status_code=413, detail="contract PDF is larger than 10 MB")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="file is not a PDF")
    return vault.save_contract(tenant, data, file.filename or "contract.pdf")


@router.post("/contracts/{contract_id}/confirm", tags=["Contract Vault"])
def confirm_contract(contract_id: str, tenant: str = Depends(current_tenant)) -> dict:
    try:
        record = vault.confirm_contract(tenant, contract_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if record is None:
        raise HTTPException(status_code=404, detail="contract not found")
    return record
