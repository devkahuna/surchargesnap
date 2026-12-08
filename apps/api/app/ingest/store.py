"""Parquet warehouse for charge lines, queried with DuckDB for analytics."""
from __future__ import annotations

from pathlib import Path

import json

import duckdb
import polars as pl

from app.ingest.schemas import ChargeLine

WAREHOUSE_PATH = Path(__file__).resolve().parents[4] / "data" / "warehouse" / "charge_lines.parquet"


def _summaries_path() -> Path:
    # Derived at call time so that redirecting WAREHOUSE_PATH (tests) also redirects this file.
    return WAREHOUSE_PATH.with_name("invoice_summaries.json")


def _to_frame(lines: list[ChargeLine]) -> pl.DataFrame:
    rows = [line.model_dump(mode="json") for line in lines]
    return pl.DataFrame(rows, infer_schema_length=None).with_columns(
        pl.col("amount_cents").cast(pl.Int64),
        pl.col("row_index").cast(pl.Int64),
        pl.col("invoice_date").cast(pl.Utf8),
        pl.col("billed_weight_lb").cast(pl.Utf8),
        pl.col("scanned_dims_in").cast(pl.Utf8),
    )


def append_lines(lines: list[ChargeLine]) -> int:
    if not lines:
        return 0
    new = _to_frame(lines)
    if WAREHOUSE_PATH.exists():
        existing = pl.read_parquet(WAREHOUSE_PATH)
        combined = pl.concat([existing, new], how="diagonal_relaxed")
    else:
        combined = new
    WAREHOUSE_PATH.parent.mkdir(parents=True, exist_ok=True)
    combined.write_parquet(WAREHOUSE_PATH)
    return len(lines)


def load_lines() -> list[ChargeLine]:
    if not WAREHOUSE_PATH.exists():
        return []
    return [ChargeLine.model_validate(r) for r in pl.read_parquet(WAREHOUSE_PATH).to_dicts()]


def append_summaries(new: dict[str, int]) -> None:
    """Invoice summary totals (cents) from carrier TOTAL rows, kept so the invariant can be rechecked later."""
    if not new:
        return
    current = load_summaries()
    current.update(new)
    path = _summaries_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(current, sort_keys=True), encoding="utf-8")


def load_summaries() -> dict[str, int]:
    path = _summaries_path()
    if not path.exists():
        return {}
    return {k: int(v) for k, v in json.loads(path.read_text(encoding="utf-8")).items()}


def reset() -> None:
    if WAREHOUSE_PATH.exists():
        WAREHOUSE_PATH.unlink()
    if _summaries_path().exists():
        _summaries_path().unlink()


def totals_by_invoice() -> list[dict]:
    """DuckDB reads the Parquet store directly; sums stay in integer cents."""
    if not WAREHOUSE_PATH.exists():
        return []
    query = """
        SELECT invoice_number,
               source_family,
               COUNT(*) AS line_count,
               SUM(amount_cents)::BIGINT AS total_cents
        FROM read_parquet(?)
        GROUP BY invoice_number, source_family
        ORDER BY invoice_number
    """
    rel = duckdb.execute(query, [str(WAREHOUSE_PATH)])
    cols = [d[0] for d in rel.description]
    return [dict(zip(cols, row)) for row in rel.fetchall()]
