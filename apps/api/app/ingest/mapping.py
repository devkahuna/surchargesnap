"""Deterministic schema detection. Tries carrier signatures and header aliases before any AI is involved."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from app.ingest.schemas import SchemaMapping, SourceFamily

REQUIRED_CANONICAL = ("invoice_number", "tracking_number", "charge_code", "amount")

ALIASES: dict[str, list[str]] = {
    "invoice_number": ["invoice number", "invoice_number", "invoice #", "invoice no", "invoice"],
    "invoice_date": ["invoice date", "invoice_date", "ship date", "date"],
    "tracking_number": [
        "tracking number",
        "tracking_number",
        "tracking",
        "trk_num",
        "express or ground tracking id",
    ],
    "charge_code": ["charge category", "charge_category", "charge code", "charge_code", "fee type", "charge type"],
    "charge_description": ["charge description", "charge_description", "description"],
    "billed_weight_lb": ["billed weight", "billed_weight", "billed weight (lb)", "weight"],
    "scanned_dims_in": ["scanned dims", "scanned_dims", "dimensions"],
    "amount": ["net amount", "net_amount", "net charge amount", "billed_amount", "charge_amount", "amount"],
}

# Carrier signatures: all listed headers present => that family.
FAMILY_SIGNATURES: dict[SourceFamily, set[str]] = {
    "ups_billing_v61": {"tracking number", "charge category", "net amount"},
    "fedex_fbo": {"express or ground tracking id", "net charge amount"},
}

SCHEMA_CACHE_DIR = Path(__file__).resolve().parents[4] / "data" / "schema_cache"


def normalize_headers(headers: list[str]) -> dict[str, str]:
    """Map lowercase/stripped header -> original header (first occurrence wins)."""
    out: dict[str, str] = {}
    for h in headers:
        out.setdefault(h.strip().lower(), h)
    return out


def fingerprint(headers: list[str]) -> str:
    canon = "|".join(sorted(h.strip().lower() for h in headers))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


def detect_family(headers: list[str], extension: str) -> SourceFamily:
    lower = {h.strip().lower() for h in headers}
    for family, signature in FAMILY_SIGNATURES.items():
        if signature.issubset(lower):
            return family
    return "3pl_xlsx" if extension == ".xlsx" else "generic_csv"


def alias_mapping(headers: list[str], extension: str = ".csv") -> SchemaMapping | None:
    lower = normalize_headers(headers)
    columns: dict[str, str] = {}
    for canonical, aliases in ALIASES.items():
        for alias in aliases:
            if alias in lower:
                columns[canonical] = lower[alias]
                break
    if any(req not in columns for req in REQUIRED_CANONICAL):
        return None
    family = detect_family(headers, extension)
    return SchemaMapping(fingerprint=fingerprint(headers), family=family, columns=columns, origin="alias")


def validate_ai_mapping(raw: object, headers: list[str], family: SourceFamily, fp: str) -> SchemaMapping:
    """Contract for any AI-proposed mapping. The model may only point at real headers; arithmetic never happens here."""
    if not isinstance(raw, dict):
        raise ValueError("AI mapping must be a JSON object")
    allowed = set(ALIASES.keys())
    unknown = set(raw.keys()) - allowed
    if unknown:
        raise ValueError(f"AI mapping contains unknown canonical fields: {sorted(unknown)}")
    missing = [r for r in REQUIRED_CANONICAL if r not in raw]
    if missing:
        raise ValueError(f"AI mapping is missing required fields: {missing}")
    header_set = set(headers)
    for canonical, source in raw.items():
        if not isinstance(source, str) or source not in header_set:
            raise ValueError(f"AI mapping points '{canonical}' at a header that does not exist: {source!r}")
    return SchemaMapping(fingerprint=fp, family=family, columns=dict(raw), origin="ai_validated")


def load_cached_mapping(fp: str) -> SchemaMapping | None:
    path = SCHEMA_CACHE_DIR / f"{fp}.json"
    if not path.exists():
        return None
    return SchemaMapping.model_validate(json.loads(path.read_text(encoding="utf-8")))


def save_cached_mapping(mapping: SchemaMapping) -> None:
    SCHEMA_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = SCHEMA_CACHE_DIR / f"{mapping.fingerprint}.json"
    path.write_text(mapping.model_dump_json(indent=2), encoding="utf-8")
