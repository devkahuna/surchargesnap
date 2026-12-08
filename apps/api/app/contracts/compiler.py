"""Contract compiler. Offline and deterministic: reads the PDF text layer and records where each term sits.

A vision model is the intended path for scanned contracts. Without a configured model (the sandbox default),
a PDF with no text layer returns status "needs_review" instead of guessing.
"""
from __future__ import annotations

import re

from app.ai.interfaces import CompiledContractRules, ContractClauseCitation
from app.contracts.pdf_text import PageText, extract_pages
from app.core.money import parse_money_to_cents

PATTERNS: dict[str, str] = {
    "vendor": r"Vendor:[ \t]*([A-Za-z0-9 &]+?)[ \t]*(?=\r|\n|$)",
    "effective_from": r"Effective date:[ \t]*(\d{4}-\d{2}-\d{2})",
    "dim_divisor": r"DIM divisor of[ \t\r\n]*(\d{2,4})",
    "gsr_late_refund_waived": r"GSR[^.\r\n]{0,30}refund[^.\r\n]{0,80}?waived",
    "pick_pack": r"pick (?:and|&) pack fee:[ \t\r\n]*\$([\d,]+\.\d{2})",
    "receiving": r"Pallet receiving fee:[ \t\r\n]*\$([\d,]+\.\d{2})[ \t\r\n]*per pallet",
    "per_lb": r"per-lb rate[^$]{0,80}\$([\d,]+\.\d{2})[ \t\r\n]*per lb",
}


def _find(pages: list[PageText], key: str, citations: list[ContractClauseCitation]) -> str | None:
    pattern = re.compile(PATTERNS[key], re.IGNORECASE | re.MULTILINE)
    for page in pages:
        match = pattern.search(page.text)
        if match:
            citations.append(
                ContractClauseCitation(
                    rule_key=key,
                    rule_value=match.group(0).strip(),
                    pdf_page=page.page_no,
                    bbox_norm=page.bbox_for(match.start(), match.end()),
                )
            )
            return match.group(1) if match.groups() else match.group(0)
    return None


def compile_contract(pdf_bytes: bytes) -> CompiledContractRules:
    pages = extract_pages(pdf_bytes)
    if not any(p.text.strip() for p in pages):
        return CompiledContractRules(
            vendor="unknown",
            text_layer_found=False,
            status="needs_review",
            citations=[],
        )
    citations: list[ContractClauseCitation] = []
    vendor = (_find(pages, "vendor", citations) or "").strip()
    effective = _find(pages, "effective_from", citations) or ""
    divisor_raw = _find(pages, "dim_divisor", citations)
    waived = _find(pages, "gsr_late_refund_waived", citations) is not None
    pick_raw = _find(pages, "pick_pack", citations)
    receiving_raw = _find(pages, "receiving", citations)
    per_lb_raw = _find(pages, "per_lb", citations)
    return CompiledContractRules(
        vendor=vendor or "unknown",
        effective_from=effective,
        negotiated_dim_divisor=int(divisor_raw) if divisor_raw else None,
        gsr_late_refund_waived=waived,
        pick_pack_cents=parse_money_to_cents(pick_raw) if pick_raw else None,
        receiving_pallet_cents=parse_money_to_cents(receiving_raw) if receiving_raw else None,
        rate_per_lb_cents=parse_money_to_cents(per_lb_raw) if per_lb_raw else None,
        text_layer_found=True,
        status="compiled" if vendor else "needs_review",
        citations=citations,
    )


class DeterministicContractCompiler:
    """Implements ContractCompilerProtocol without a model call."""

    async def compile_pdf_contract(self, pdf_bytes: bytes) -> CompiledContractRules:
        return compile_contract(pdf_bytes)
