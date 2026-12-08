"""Fixed-query copilot over the charge-line warehouse.

No model writes SQL here. Each question maps to one allowlisted, read-only query. Money is summed in integer cents
inside DuckDB. Unmatched questions are refused with the list of questions that are supported.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import duckdb

from app.core.money import cents_to_dollars_str
from app.ingest import store as ingest_store


@dataclass(frozen=True)
class Intent:
    name: str
    description: str
    patterns: tuple[str, ...]
    sql: str  # fixed text; parameters are the warehouse path only


INTENTS: tuple[Intent, ...] = (
    Intent(
        name="spend_by_family",
        description="Billed total by source family (carrier or 3PL)",
        patterns=(r"\bspend\b.*\b(carrier|family|source)", r"\btotal\b.*\b(carrier|family|source)", r"\bby (carrier|family)\b"),
        sql="SELECT source_family, COUNT(*) AS lines, SUM(amount_cents) AS total_cents FROM read_parquet(?) GROUP BY source_family ORDER BY total_cents DESC",
    ),
    Intent(
        name="top_charge_codes",
        description="Largest charge codes by billed total",
        patterns=(r"\btop\b.*\bcharge", r"\blargest\b.*\bcharge code", r"\bcharge codes?\b"),
        sql="SELECT charge_code, COUNT(*) AS lines, SUM(amount_cents) AS total_cents FROM read_parquet(?) GROUP BY charge_code ORDER BY total_cents DESC LIMIT 10",
    ),
    Intent(
        name="invoice_totals",
        description="Billed total per invoice",
        patterns=(r"\binvoice\b.*\btotal", r"\bby invoice\b", r"\btotal.*\binvoices?\b"),
        sql="SELECT invoice_number, COUNT(*) AS lines, SUM(amount_cents) AS total_cents FROM read_parquet(?) GROUP BY invoice_number ORDER BY total_cents DESC LIMIT 20",
    ),
    Intent(
        name="largest_lines",
        description="Ten largest individual charge lines",
        patterns=(r"\blargest\b.*\b(line|charge)s?\b(?!\s+code)", r"\bbiggest\b", r"\bmost expensive\b"),
        sql="SELECT source_family, invoice_number, tracking_number, charge_code, amount_cents FROM read_parquet(?) ORDER BY amount_cents DESC LIMIT 10",
    ),
)


class Refused(Exception):
    pass


def match(question: str) -> Intent:
    q = question.strip().lower()
    if not q or len(q) > 200:
        raise Refused("ask a question of up to 200 characters")
    for intent in INTENTS:
        if any(re.search(p, q) for p in intent.patterns):
            return intent
    raise Refused("I can only answer these questions: " + "; ".join(i.description.lower() for i in INTENTS))


def run(question: str) -> dict:
    intent = match(question)
    path = str(ingest_store.WAREHOUSE_PATH)
    if not ingest_store.WAREHOUSE_PATH.exists():
        return {"intent": intent.name, "description": intent.description, "sql": intent.sql, "columns": [], "rows": []}
    con = duckdb.connect(":memory:")
    try:
        cur = con.execute(intent.sql, [path])
        columns = [c[0] for c in cur.description]
        raw = cur.fetchall()
    finally:
        con.close()
    rows = []
    for values in raw:
        row = dict(zip(columns, values))
        for key in list(row):
            if key.endswith("_cents") and row[key] is not None:
                row[key.replace("_cents", "_usd")] = cents_to_dollars_str(int(row[key]))
        rows.append(row)
    return {"intent": intent.name, "description": intent.description, "sql": intent.sql, "columns": columns, "rows": rows}
