"""Orchestrates one uploaded file: detect -> map -> parse -> invariant check."""
from __future__ import annotations

from pathlib import Path

from app.ai.schema_mapper import propose_mapping_with_llm
from app.ingest import mapping as mp
from app.ingest.parsers import ParseOutput, extract_from_frame, parse_edi210, read_csv_bytes, read_xlsx_bytes
from app.ingest.schemas import ChargeLine, FileIngestResult, SchemaMapping
from app.ingest.stitcher import check_invoices


def _resolve_mapping(headers: list[str], extension: str, sample_rows: list[dict]) -> tuple[SchemaMapping | None, str]:
    mapping = mp.alias_mapping(headers, extension)
    if mapping is not None:
        return mapping, "matched deterministic alias"
    fp = mp.fingerprint(headers)
    cached = mp.load_cached_mapping(fp)
    if cached is not None:
        return cached.model_copy(update={"origin": "ai_cached"}), "reused AI mapping from cache"
    try:
        proposal = propose_mapping_with_llm(headers, sample_rows)
    except Exception as exc:  # noqa: BLE001 - provider errors are reported, never silently ignored
        # Only provider names and exception type names are reported, never keys or response bodies.
        detail = str(exc) if type(exc).__name__ == "MapperUnavailable" else type(exc).__name__
        return None, f"AI schema mapper call failed: {detail}"
    if proposal is None:
        return None, "no deterministic match and no AI model configured (set LLM_MODEL and its provider key)"
    family = mp.detect_family(headers, extension)
    try:
        validated = mp.validate_ai_mapping(proposal, headers, family, fp)
    except ValueError as exc:
        return None, f"AI proposal rejected by validator: {exc}"
    mp.save_cached_mapping(validated)
    return validated, "AI mapping validated and cached"


def ingest_file(filename: str, raw: bytes) -> tuple[FileIngestResult, list[ChargeLine]]:
    extension = Path(filename).suffix.lower()

    if extension in {".edi", ".x12", ".txt"}:
        text = raw.decode("utf-8", errors="replace")
        parsed: ParseOutput = parse_edi210(text, filename)
        family = "edi_210"
        origin = "alias"
        message = "parsed X12 210 fixture layout"
    elif extension in {".csv", ".xlsx"}:
        try:
            df = read_csv_bytes(raw) if extension == ".csv" else read_xlsx_bytes(raw)
        except Exception as exc:  # noqa: BLE001 - surfaced to the user verbatim
            return FileIngestResult(filename=filename, status="rejected", message=f"unreadable file: {exc}"), []
        headers = df.columns
        mapping, note = _resolve_mapping(headers, extension, df.head(25).to_dicts())
        if mapping is None:
            return (
                FileIngestResult(
                    filename=filename,
                    status="needs_mapping",
                    message=note,
                    rows_read=df.height,
                ),
                [],
            )
        parsed = extract_from_frame(df, mapping, filename)
        family = mapping.family
        origin = mapping.origin
        message = note
    else:
        return FileIngestResult(filename=filename, status="rejected", message=f"unsupported file type {extension}"), []

    checks = check_invoices(parsed.lines, parsed.summaries)
    total = sum(line.amount_cents for line in parsed.lines)
    return (
        FileIngestResult(
            filename=filename,
            family=family,
            mapping_origin=origin,
            status="parsed",
            message=message,
            rows_read=parsed.rows_read,
            charge_lines=len(parsed.lines),
            skipped_rows=parsed.skipped,
            total_billed_cents=total,
            invoice_checks=checks,
        ),
        parsed.lines,
    )
