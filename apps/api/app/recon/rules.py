"""AUD-07 (contract divisor) and AUD-09 (3PL pick, pack and receiving) checks.

All arithmetic is integer: billable pounds are ceiling divisions, and variances are integer cents.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.ai.interfaces import CompiledContractRules
from app.ingest.schemas import ChargeLine


@dataclass(frozen=True)
class Finding:
    rule_id: str
    reference: str
    expected_cents: int
    billed_cents: int
    variance_cents: int
    detail: str


def billable_lb(cubic_in: int, divisor: int) -> int:
    if cubic_in <= 0 or divisor <= 0:
        raise ValueError("cubic inches and divisor must be positive integers")
    return -(-cubic_in // divisor)


def dim_divisor_finding(
    reference: str, cubic_in: int, billed_divisor: int, contract_divisor: int, rate_per_lb_cents: int
) -> Finding | None:
    """AUD-07: the carrier billed on a divisor the contract does not grant."""
    billed_lb = billable_lb(cubic_in, billed_divisor)
    contract_lb = billable_lb(cubic_in, contract_divisor)
    if billed_lb <= contract_lb:
        return None
    variance = (billed_lb - contract_lb) * rate_per_lb_cents
    return Finding(
        rule_id="AUD-07",
        reference=reference,
        expected_cents=contract_lb * rate_per_lb_cents,
        billed_cents=billed_lb * rate_per_lb_cents,
        variance_cents=variance,
        detail=f"{cubic_in} cu in: billed {billed_lb} lb at divisor {billed_divisor}, contract {contract_lb} lb at divisor {contract_divisor}",
    )


def threepl_findings(lines: list[ChargeLine], rules: CompiledContractRules) -> list[Finding]:
    """AUD-09: pick-and-pack or receiving billed above the SOW rate. Matches on charge code, then description."""
    findings: list[Finding] = []
    for line in lines:
        label = f"{line.charge_code} {line.charge_description}".lower()
        if "pick" in label and "pack" in label and rules.pick_pack_cents is not None:
            expected = rules.pick_pack_cents
        elif "receiv" in label and rules.receiving_pallet_cents is not None:
            expected = rules.receiving_pallet_cents
        else:
            continue
        variance = line.amount_cents - expected
        if variance > 0:
            findings.append(
                Finding(
                    rule_id="AUD-09",
                    reference=line.tracking_number or line.invoice_number,
                    expected_cents=expected,
                    billed_cents=line.amount_cents,
                    variance_cents=variance,
                    detail=f"{line.charge_description}: billed above the contract rate",
                )
            )
    return findings
