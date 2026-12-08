"""Parquet store for WMS / OMS ground truth. Upserts by (source, oms_order_id)."""
from __future__ import annotations

from pathlib import Path

import polars as pl

from app.truth.schemas import DimsIn, TruthRecord

TRUTH_PATH = Path(__file__).resolve().parents[4] / "data" / "warehouse" / "wms_truth.parquet"


def _flatten(record: dict) -> dict:
    dims = record.pop("dims_in", None) or {}
    record["dims_length_in"] = dims.get("length_in")
    record["dims_width_in"] = dims.get("width_in")
    record["dims_height_in"] = dims.get("height_in")
    return record


def _unflatten(row: dict) -> dict:
    length = row.pop("dims_length_in", None)
    width = row.pop("dims_width_in", None)
    height = row.pop("dims_height_in", None)
    row["dims_in"] = (
        DimsIn(length_in=length, width_in=width, height_in=height)
        if length is not None and width is not None and height is not None
        else None
    )
    return row


def _read_rows() -> list[dict]:
    if not TRUTH_PATH.exists():
        return []
    return pl.read_parquet(TRUTH_PATH).to_dicts()


def upsert(records: list[TruthRecord]) -> int:
    merged: dict[tuple[str, str], dict] = {}
    for row in _read_rows():
        unflat = _unflatten(dict(row))
        merged[(unflat["source"], unflat["oms_order_id"])] = unflat
    for rec in records:
        merged[(rec.source, rec.oms_order_id)] = rec.model_dump()
    if not merged:
        return 0
    rows = [_flatten(dict(r)) for r in merged.values()]
    TRUTH_PATH.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(rows, infer_schema_length=None).write_parquet(TRUTH_PATH)
    return len(records)


def read_records() -> list[TruthRecord]:
    return [TruthRecord.model_validate(_unflatten(dict(r))) for r in _read_rows()]


def reset() -> None:
    if TRUTH_PATH.exists():
        TRUTH_PATH.unlink()
