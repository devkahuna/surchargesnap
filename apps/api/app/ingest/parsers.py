"""Tabular and EDI parsers. All amounts go through exact-decimal conversion into integer cents."""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import date, datetime

import polars as pl

from app.core.money import parse_money_to_cents
from app.ingest.schemas import ChargeLine, SchemaMapping

SUMMARY_CODES = {"TOTAL", "INVOICE TOTAL", "INVOICE_TOTAL"}


@dataclass
class ParseOutput:
    lines: list[ChargeLine] = field(default_factory=list)
    summaries: dict[str, int] = field(default_factory=dict)  # invoice -> expected cents
    rows_read: int = 0
    skipped: int = 0
    skip_reasons: list[str] = field(default_factory=list)


def read_csv_bytes(raw: bytes) -> pl.DataFrame:
    # infer_schema_length=0 keeps every cell a string, so money is parsed by our exact-decimal code.
    return pl.read_csv(io.BytesIO(raw), infer_schema_length=0, truncate_ragged_lines=True)


def read_xlsx_bytes(raw: bytes) -> pl.DataFrame:
    df = pl.read_excel(io.BytesIO(raw), engine="openpyxl", infer_schema_length=0)
    return df.with_columns(pl.all().cast(pl.Utf8))


def _parse_date(raw: str | None) -> date | None:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y%m%d", "%d-%b-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def extract_from_frame(
    df: pl.DataFrame, mapping: SchemaMapping, source_file: str
) -> ParseOutput:
    out = ParseOutput()
    cols = mapping.columns
    rows = df.to_dicts()
    out.rows_read = len(rows)
    for idx, row in enumerate(rows, start=2):  # row 1 is the header
        invoice = (row.get(cols["invoice_number"]) or "").strip()
        code = (row.get(cols["charge_code"]) or "").strip()
        if not invoice:
            out.skipped += 1
            out.skip_reasons.append(f"row {idx}: missing invoice number")
            continue
        try:
            amount_cents = parse_money_to_cents(row.get(cols["amount"]) or "")
        except ValueError as exc:
            out.skipped += 1
            out.skip_reasons.append(f"row {idx}: {exc}")
            continue
        if code.upper() in SUMMARY_CODES:
            out.summaries[invoice] = amount_cents
            continue
        weight_raw = row.get(cols["billed_weight_lb"]) if "billed_weight_lb" in cols else None
        dims = row.get(cols["scanned_dims_in"]) if "scanned_dims_in" in cols else None
        out.lines.append(
            ChargeLine(
                source_family=mapping.family,
                source_file=source_file,
                row_index=idx,
                invoice_number=invoice,
                invoice_date=_parse_date(row.get(cols["invoice_date"]) if "invoice_date" in cols else None),
                tracking_number=(row.get(cols["tracking_number"]) or "").strip(),
                charge_code=code,
                charge_description=(row.get(cols["charge_description"]) or "").strip()
                if "charge_description" in cols
                else "",
                billed_weight_lb=_weight(weight_raw),
                scanned_dims_in=(dims or None) if dims else None,
                amount_cents=amount_cents,
            )
        )
    return out


def _weight(raw: str | None):
    from decimal import Decimal, InvalidOperation

    if not raw or not str(raw).strip():
        return None
    try:
        return Decimal(str(raw).strip())
    except InvalidOperation:
        return None


def parse_edi210(text: str, source_file: str) -> ParseOutput:
    """
    Minimal ANSI X12 210 tokenizer for the fixture layout used in this repo:
      B3*<invoice>*<CCYYMMDD>            -> invoice header (element 2 invoice, element 3 date)
      L3*<tracking>*<charge code>*<amount> -> charge line; code TOTAL = invoice summary
    Element positions must be validated against each carrier's real 210 implementation guide.
    """
    out = ParseOutput()
    terminator = "~" if "~" in text else "\n"
    segments = [s.strip() for s in text.split(terminator) if s.strip()]
    current_invoice: str | None = None
    current_date: date | None = None
    for seg_idx, seg in enumerate(segments, start=1):
        elements = seg.split("*")
        tag = elements[0]
        if tag == "B3":
            current_invoice = elements[1].strip() if len(elements) > 1 else None
            current_date = _parse_date(elements[2]) if len(elements) > 2 else None
            continue
        if tag != "L3":
            continue
        out.rows_read += 1
        if current_invoice is None or len(elements) < 4:
            out.skipped += 1
            out.skip_reasons.append(f"segment {seg_idx}: L3 without invoice header or amount")
            continue
        code = elements[2].strip()
        try:
            amount_cents = parse_money_to_cents(elements[3])
        except ValueError as exc:
            out.skipped += 1
            out.skip_reasons.append(f"segment {seg_idx}: {exc}")
            continue
        if code.upper() in SUMMARY_CODES:
            out.summaries[current_invoice] = amount_cents
            continue
        out.lines.append(
            ChargeLine(
                source_family="edi_210",
                source_file=source_file,
                row_index=seg_idx,
                invoice_number=current_invoice,
                invoice_date=current_date,
                tracking_number=elements[1].strip(),
                charge_code=code,
                amount_cents=amount_cents,
            )
        )
    return out
