"""DuckDB histograms over the claim set. Money buckets use integer cents; scan rates use integer percent."""
from __future__ import annotations

import duckdb

from app.schemas.audit import AuditDiscrepancy

VARIANCE_BUCKETS = [
    ("under $10", 0, 1000),
    ("$10 to $25", 1000, 2500),
    ("$25 to $50", 2500, 5000),
    ("$50 and over", 5000, 2**62),
]
SCAN_BUCKETS = [("0 to 79%", 0, 80), ("80 to 94%", 80, 95), ("95 to 99%", 95, 100), ("100%", 100, 101)]


def _load_claims(con: duckdb.DuckDBPyConnection, items: list[AuditDiscrepancy]) -> None:
    con.execute(
        """
        CREATE TABLE claims (
            id VARCHAR, pillar VARCHAR, variance_cents BIGINT,
            sku VARCHAR, prior_match BIGINT, prior_total BIGINT
        )
        """
    )
    rows = [
            (
                d.id,
                d.pillar,
                int(d.variance_cents),
                d.wms_truth.sku_code,
                int(d.wms_truth.prior_90d_matching_scans),
                int(d.wms_truth.prior_90d_total_scans),
            )
            for d in items
        ]
    if rows:
        con.executemany("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?)", rows)


def build_histograms(items: list[AuditDiscrepancy]) -> dict:
    con = duckdb.connect()
    _load_claims(con, items)

    variance_case = "CASE " + " ".join(
        f"WHEN variance_cents >= {lo} AND variance_cents < {hi} THEN {i}"
        for i, (_, lo, hi) in enumerate(VARIANCE_BUCKETS)
    ) + " END"
    variance_rows = con.execute(
        f"""
        SELECT {variance_case} AS bucket_idx, COUNT(*) AS claims, SUM(variance_cents) AS cents
        FROM claims GROUP BY 1 ORDER BY 1
        """
    ).fetchall()
    variance = []
    for i, (label, _, _) in enumerate(VARIANCE_BUCKETS):
        match = next((r for r in variance_rows if r[0] == i), None)
        variance.append({"bucket": label, "claims": int(match[1]) if match else 0, "cents": int(match[2]) if match else 0})

    # Scan match rate per claim, as an integer percent of 90-day WMS scans.
    pct_case = "CASE " + " ".join(
        f"WHEN pct >= {lo} AND pct < {hi} THEN {i}" for i, (_, lo, hi) in enumerate(SCAN_BUCKETS)
    ) + " END"
    scan_rows = con.execute(
        f"""
        WITH pct AS (
            SELECT id, sku, CAST(FLOOR(prior_match * 100 / prior_total) AS BIGINT) AS pct
            FROM claims WHERE prior_total > 0
        )
        SELECT {pct_case} AS bucket_idx, COUNT(*) AS skus FROM pct GROUP BY 1 ORDER BY 1
        """
    ).fetchall()
    scan = []
    for i, (label, _, _) in enumerate(SCAN_BUCKETS):
        match = next((r for r in scan_rows if r[0] == i), None)
        scan.append({"bucket": label, "claims": int(match[1]) if match else 0})

    scan_detail = con.execute(
        """
        SELECT id, sku, prior_match, prior_total, CAST(FLOOR(prior_match * 100 / prior_total) AS BIGINT) AS pct
        FROM claims WHERE prior_total > 0 ORDER BY id
        """
    ).fetchall()
    con.close()
    return {
        "window": "prior 90 days, WMS scan history per claim",
        "claim_count": len(items),
        "variance_by_size": variance,
        "scan_match_rate": scan,
        "scan_detail": [
            {"id": r[0], "sku": r[1], "matching_scans": int(r[2]), "total_scans": int(r[3]), "match_pct": int(r[4])}
            for r in scan_detail
        ],
    }
