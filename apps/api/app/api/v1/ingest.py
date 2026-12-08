from fastapi import APIRouter, File, UploadFile

from app.ingest import store
from app.ingest.pipeline import ingest_file
from app.ingest.schemas import FileIngestResult, IngestBatchReport, IngestStatus, Shipment
from app.ingest.stitcher import check_invoices
from app.ingest.stitcher import stitch

router = APIRouter(prefix="/ingest", tags=["Ingestion"])


@router.post("/files", response_model=IngestBatchReport)
async def ingest_files(files: list[UploadFile] = File(...)) -> IngestBatchReport:
    results: list[FileIngestResult] = []
    accepted = []
    summaries: dict[str, int] = {}
    for upload in files:
        raw = await upload.read()
        result, lines = ingest_file(upload.filename or "upload", raw)
        results.append(result)
        accepted.extend(lines)
        for check in result.invoice_checks:
            if check.expected_cents is not None:
                summaries[check.invoice_number] = check.expected_cents
    added = store.append_lines(accepted)
    store.append_summaries(summaries)
    return IngestBatchReport(
        files=results,
        lines_added=added,
        shipments_stitched=len(stitch(store.load_lines())),
    )


@router.get("/status", response_model=IngestStatus)
def ingest_status() -> IngestStatus:
    lines = store.load_lines()
    checks = check_invoices(lines, store.load_summaries())
    return IngestStatus(
        has_data=bool(lines),
        invoices=len(checks),
        charge_lines=len(lines),
        stitched_shipments=len(stitch(lines)),
        verified=sum(c.status == "verified" for c in checks),
        mismatched=sum(c.status == "mismatch" for c in checks),
        no_summary=sum(c.status == "no_summary" for c in checks),
        total_billed_cents=sum(l.amount_cents for l in lines),
    )


@router.get("/shipments", response_model=list[Shipment])
def list_shipments() -> list[Shipment]:
    return stitch(store.load_lines())


@router.get("/ledger")
def ledger_by_invoice() -> list[dict]:
    return store.totals_by_invoice()


@router.delete("/store")
def reset_store() -> dict:
    store.reset()
    return {"status": "reset"}
