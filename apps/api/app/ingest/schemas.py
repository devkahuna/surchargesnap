"""Canonical ingestion contracts shared by every carrier / 3PL parser (Step 02)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

SourceFamily = Literal["ups_billing_v61", "fedex_fbo", "edi_210", "generic_csv", "3pl_xlsx"]
MappingOrigin = Literal["alias", "ai_cached", "ai_validated"]


class ChargeLine(BaseModel):
    """One billed charge. `amount_cents` is an exact integer; never a float."""

    source_family: SourceFamily
    source_file: str
    row_index: int
    invoice_number: str
    invoice_date: date | None = None
    tracking_number: str
    charge_code: str
    charge_description: str = ""
    billed_weight_lb: Decimal | None = None
    scanned_dims_in: str | None = None
    amount_cents: int


class SchemaMapping(BaseModel):
    """Canonical field -> source header. Produced by deterministic aliases, cache, or validated AI output."""

    fingerprint: str
    family: SourceFamily
    columns: dict[str, str]
    origin: MappingOrigin


class InvoiceCheck(BaseModel):
    invoice_number: str
    computed_cents: int
    expected_cents: int | None = None
    delta_cents: int | None = None
    status: Literal["verified", "mismatch", "no_summary"]


class FileIngestResult(BaseModel):
    filename: str
    family: SourceFamily | None = None
    mapping_origin: MappingOrigin | None = None
    status: Literal["parsed", "needs_mapping", "rejected"]
    message: str
    rows_read: int = 0
    charge_lines: int = 0
    skipped_rows: int = 0
    total_billed_cents: int = 0
    invoice_checks: list[InvoiceCheck] = Field(default_factory=list)


class IngestBatchReport(BaseModel):
    files: list[FileIngestResult]
    lines_added: int
    shipments_stitched: int


class Shipment(BaseModel):
    tracking_number: str
    invoice_numbers: list[str]
    line_count: int
    total_cents: int
    first_invoice_date: date | None
    last_invoice_date: date | None
    lagged: bool
    within_180_day_window: bool


class IngestStatus(BaseModel):
    has_data: bool
    invoices: int
    charge_lines: int
    stitched_shipments: int
    verified: int
    mismatched: int
    no_summary: int
    total_billed_cents: int
