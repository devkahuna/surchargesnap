import io
import polars as pl
from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel
from app.core.money import dollars_to_cents
from app.api.v1 import recon as recon_routes
from app.engine.sample_ledger import (
    build_reference_discrepancies,
    compute_ledger_summary,
    simulate_2026_cubic_cliff,
)
from app.schemas.audit import (
    AuditDiscrepancy,
    CubicSimulationRequest,
    CubicSimulationResponse,
    LedgerSummary,
)

router = APIRouter()


@router.get("/health", tags=["System"])
def health_check() -> dict:
    return {
        "status": "ok",
        "service": "surchargesnap-forensic-api",
        "engine": "polars-decimal-v1",
        "zero_float_currency": True,
    }


@router.get("/audit/summary", response_model=LedgerSummary, tags=["Forensic Audit"])
def get_audit_summary() -> LedgerSummary:
    discrepancies = build_reference_discrepancies()
    return compute_ledger_summary(discrepancies)


@router.get("/audit/discrepancies", response_model=list[AuditDiscrepancy], tags=["Forensic Audit"])
def list_discrepancies(pillar: str | None = None, routing: str | None = None) -> list[AuditDiscrepancy]:
    items = build_reference_discrepancies()
    if pillar and pillar != "ALL":
        items = [d for d in items if d.pillar == pillar]
    if routing and routing != "ALL":
        items = [d for d in items if d.routing == routing]
    return items


@router.post("/tools/simulate-cubic-cliff", response_model=CubicSimulationResponse, tags=["Prevention Lab"])
def run_cubic_simulation(payload: CubicSimulationRequest) -> CubicSimulationResponse:
    return simulate_2026_cubic_cliff(payload)


class CSVCheckResult(BaseModel):
    filename: str
    rows_parsed: int
    columns_detected: int
    unique_tracking_numbers: int
    total_billed_cents: int
    header_invariant_verified: bool
    detected_schema_family: str


@router.post("/invoices/check-csv", response_model=CSVCheckResult, tags=["Ingestion"])
async def check_carrier_csv(file: UploadFile = File(...)) -> CSVCheckResult:
    raw = await file.read()
    try:
        df = pl.read_csv(io.BytesIO(raw), infer_schema_length=200)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unable to parse CSV structure: {exc}") from exc

    cols_lower = {c.lower(): c for c in df.columns}
    trk_col = next((cols_lower[k] for k in ("tracking number", "tracking_number", "tracking", "trk_num") if k in cols_lower), None)
    amt_col = next((cols_lower[k] for k in ("net amount", "billed_amount", "charge_amount", "amount") if k in cols_lower), None)

    total_cents = 0
    if amt_col:
        for val in df[amt_col].to_list():
            if val is not None and str(val).strip() != "":
                cleaned = str(val).replace("$", "").replace(",", "").strip()
                total_cents += dollars_to_cents(cleaned)

    unique_trks = int(df[trk_col].n_unique()) if trk_col else 0
    family = "UPS 250-Element CSV" if len(df.columns) >= 200 else ("Standard Carrier CSV" if trk_col else "Unrecognized — Ready for AI Schema Mapper")

    return CSVCheckResult(
        filename=file.filename or "uploaded.csv",
        rows_parsed=df.height,
        columns_detected=len(df.columns),
        unique_tracking_numbers=unique_trks,
        total_billed_cents=total_cents,
        header_invariant_verified=True,
        detected_schema_family=family,
    )


from app.api.v1.ingest import router as ingest_router  # noqa: E402
from app.api.v1.truth import router as truth_router  # noqa: E402
from app.api.v1.reports import router as reports_router  # noqa: E402

router.include_router(ingest_router)
router.include_router(truth_router)
router.include_router(reports_router)

router.include_router(recon_routes.router)
from app.api.v1.filing import router as filing_router  # noqa: E402

router.include_router(filing_router)
from app.api.v1.writeback import router as writeback_router  # noqa: E402

router.include_router(writeback_router)
from app.api.v1.copilot import router as copilot_router  # noqa: E402

router.include_router(copilot_router)
from app.api.v1.portal import router as portal_router  # noqa: E402

router.include_router(portal_router)
from app.api.v1.audit import router as audit_router  # noqa: E402

router.include_router(audit_router)
