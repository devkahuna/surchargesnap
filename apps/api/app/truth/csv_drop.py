"""CSV drop fallback for WMS truth. Used when a live connector is not available.

Row-level errors are collected with line numbers, so one bad row never blocks the rest of the file.
"""
from __future__ import annotations

import csv
import io
import math

from app.truth.schemas import DimsIn, OmsStatus, RdiClass, TruthRecord

REQUIRED_COLUMNS = {"oms_order_id", "oms_status", "shipped_address"}
STATUSES: set[str] = {"fulfilled", "cancelled", "voided", "unknown"}
RDI_CLASSES: set[str] = {"commercial", "residential", "unknown"}
TRUE_WORDS = {"true", "yes", "y", "1"}
FALSE_WORDS = {"false", "no", "n", "0"}


class MissingColumnsError(ValueError):
    pass


def _parse_bool(value: str) -> bool | None:
    v = value.strip().lower()
    if v == "":
        return None
    if v in TRUE_WORDS:
        return True
    if v in FALSE_WORDS:
        return False
    raise ValueError(f"cass_dpv_deliverable must be yes/no or blank, got '{value}'")


def _parse_positive(value: str, field: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be a number, got '{value}'") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{field} must be a positive number, got '{value}'")
    return number


def _parse_dims(row: dict[str, str]) -> DimsIn | None:
    parts = [row.get("length_in", ""), row.get("width_in", ""), row.get("height_in", "")]
    if all(p == "" for p in parts):
        return None
    if any(p == "" for p in parts):
        raise ValueError("length_in, width_in and height_in must all be filled or all blank")
    return DimsIn(
        length_in=_parse_positive(parts[0], "length_in"),
        width_in=_parse_positive(parts[1], "width_in"),
        height_in=_parse_positive(parts[2], "height_in"),
    )


def _parse_row(row: dict[str, str]) -> TruthRecord:
    status = (row.get("oms_status") or "unknown").lower() or "unknown"
    if status not in STATUSES:
        raise ValueError(f"unknown oms_status '{status}'")
    rdi = (row.get("rdi_classification") or "unknown").lower() or "unknown"
    if rdi not in RDI_CLASSES:
        raise ValueError(f"unknown rdi_classification '{rdi}'")
    order_id = row.get("oms_order_id", "")
    if not order_id:
        raise ValueError("oms_order_id is required")
    address = row.get("shipped_address", "")
    if not address:
        raise ValueError("shipped_address is required")
    ntep = row.get("ntep_weight_lb", "")
    return TruthRecord(
        source="csv_drop",
        oms_order_id=order_id,
        oms_status=status,  # type: ignore[arg-type]
        tracking_number=row.get("tracking_number") or None,
        sku_code=row.get("sku_code") or None,
        carton_code=row.get("carton_code") or None,
        dims_in=_parse_dims(row),
        ntep_weight_lb=_parse_positive(ntep, "ntep_weight_lb") if ntep else None,
        shipped_address=address,
        cass_dpv_deliverable=_parse_bool(row.get("cass_dpv_deliverable", "")),
        rdi_classification=rdi,  # type: ignore[arg-type]
    )


def parse_csv_drop(raw: bytes) -> tuple[list[TruthRecord], list[str]]:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    headers = {(h or "").strip().lower() for h in (reader.fieldnames or [])}
    missing = REQUIRED_COLUMNS - headers
    if missing:
        raise MissingColumnsError(f"missing required columns: {', '.join(sorted(missing))}")

    records: list[TruthRecord] = []
    errors: list[str] = []
    for line_no, raw_row in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw_row.items()}
        if not any(row.values()):
            continue
        try:
            records.append(_parse_row(row))
        except ValueError as exc:
            errors.append(f"line {line_no}: {exc}")
    return records, errors
