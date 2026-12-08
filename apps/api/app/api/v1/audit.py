from fastapi import APIRouter, Depends

from app.audit.run import AuditRun, run_audit
from app.core.tenancy import current_tenant

router = APIRouter()


@router.get("/audit/run", response_model=AuditRun, tags=["Audit"])
def get_audit_run(tenant: str = Depends(current_tenant)) -> AuditRun:
    """Runs the rules that the ingested data supports. Blocked rules are listed with the input they need."""
    return run_audit(tenant)
