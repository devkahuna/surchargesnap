"""
Typed Protocol boundaries for SurchargeSnap's 7 AI Modules.
Enforces 'AI for Ambiguity, Deterministic Polars/Decimal for Math'.
"""
from typing import Protocol
from pydantic import BaseModel


class ColumnMappingSpec(BaseModel):
    fingerprint_sha256: str
    vendor_detected: str
    tracking_col: str
    invoice_num_col: str
    charge_amount_col: str
    charge_code_col: str
    polars_expressions_json: dict[str, str]
    header_total_assertion_passed: bool


class SchemaMapperAgentProtocol(Protocol):
    """AI Module 1 (Step 02): Compiles unknown CSV/XLSX/EDI headers into cached Polars DSL."""
    async def compile_mapping(self, headers: list[str], sample_rows: list[dict]) -> ColumnMappingSpec: ...


class ContractClauseCitation(BaseModel):
    rule_key: str
    rule_value: str
    pdf_page: int
    bbox_norm: tuple[float, float, float, float]


class CompiledContractRules(BaseModel):
    """Deterministic terms compiled from a PDF. Money is integer cents; divisors and weights are integers."""

    vendor: str
    effective_from: str = ""
    negotiated_dim_divisor: int | None = None
    gsr_late_refund_waived: bool = False
    pick_pack_cents: int | None = None
    receiving_pallet_cents: int | None = None
    rate_per_lb_cents: int | None = None
    text_layer_found: bool = True
    status: str = "compiled"  # "compiled" | "needs_review"
    citations: list[ContractClauseCitation] = []


class ContractCompilerProtocol(Protocol):
    """AI Module 2 (Step 05): Extracts PDF carrier agreements & 3PL SOWs into deterministic rules."""
    async def compile_pdf_contract(self, pdf_bytes: bytes) -> CompiledContractRules: ...
