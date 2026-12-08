"""Audit run over a tenant's ingested charge lines.

Only rules whose inputs are present in the ingested data (charge lines plus a confirmed contract) run here.
Rules that need OMS, WMS, or carton-scan data are listed as blocked, with the missing input named.
Nothing here is hardcoded: findings come from the uploaded files.

All money is integer cents. Divisors and weights are integers, and dimension parsing uses Decimal.
"""
from __future__ import annotations

import re
from decimal import Decimal, ROUND_CEILING
from typing import Literal

from pydantic import BaseModel

from app.ai.interfaces import CompiledContractRules
from app.contracts import vault
from app.ingest.schemas import ChargeLine
from app.ingest.store import load_lines
from app.recon.rules import Finding, dim_divisor_finding, threepl_findings

PUBLISHED_DIM_DIVISOR = 139
_DIMS = re.compile(r"^\s*([\d.]+)\s*x\s*([\d.]+)\s*x\s*([\d.]+)\s*$", re.IGNORECASE)

BLOCKED_RULES: dict[str, str] = {
    "AUD-01": "needs WMS carton and scan data",
    "AUD-02": "needs WMS carton dimensions and prior-scan history",
    "AUD-03": "needs CASS/DPV address data from the OMS or WMS",
    "AUD-04": "needs RDI classification from the WMS",
    "AUD-05": "needs manifest and label records",
    "AUD-08": "needs OMS order status for each 3PL order",
}


class AuditFinding(BaseModel):
    rule_id: str
    reference: str
    source_file: str
    invoice_number: str
    expected_cents: int
    billed_cents: int
    variance_cents: int
    detail: str
    caveat: str = ""


class BlockedRule(BaseModel):
    rule_id: str
    status: Literal["blocked"] = "blocked"
    missing_input: str


class AuditRun(BaseModel):
    contract_id: str | None
    lines_considered: int
    findings: list[AuditFinding]
    total_variance_cents: int
    rules_run: list[str]
    blocked: list[BlockedRule]


def parse_cubic_inches(dims: str | None) -> int | None:
    """'18.0x14.0x10.0' -> 2520. Rounds the product up to whole cubic inches, as the carrier does."""
    if not dims:
        return None
    m = _DIMS.match(dims)
    if not m:
        return None
    product = Decimal(m.group(1)) * Decimal(m.group(2)) * Decimal(m.group(3))
    cubic = int(product.to_integral_value(rounding=ROUND_CEILING))
    return cubic if cubic > 0 else None


def _confirmed_contract(tenant: str) -> tuple[str, dict] | None:
    for record in vault.list_contracts(tenant):
        if record.get("confirmed") and record.get("rules", {}).get("status") == "compiled":
            return record["id"], record["rules"]
    return None


def _same_carrier(vendor: str, source_family: str) -> bool:
    """A contract's divisor applies only to lines from the same carrier."""
    v = vendor.lower()
    if "fedex" in v:
        return source_family == "fedex_fbo"
    if "ups" in v:
        return source_family == "ups_billing_v61"
    return False


def _from(finding: Finding, line: ChargeLine, caveat: str = "") -> AuditFinding:
    return AuditFinding(
        rule_id=finding.rule_id,
        reference=finding.reference,
        source_file=line.source_file,
        invoice_number=line.invoice_number,
        expected_cents=finding.expected_cents,
        billed_cents=finding.billed_cents,
        variance_cents=finding.variance_cents,
        detail=finding.detail,
        caveat=caveat,
    )


def run_audit(tenant: str, lines: list[ChargeLine] | None = None) -> AuditRun:
    # Charge lines are still one shared warehouse. Tenant partitioning is blocker A2 in the build plan.
    lines = load_lines() if lines is None else lines
    contract = _confirmed_contract(tenant)
    contract_id, rules_dict = contract if contract else (None, None)
    findings: list[AuditFinding] = []
    rules_run: list[str] = []

    if rules_dict is not None:
        rules = CompiledContractRules(**rules_dict)

        # AUD-09: 3PL pick-pack and receiving above the SOW rate.
        three_pl = [l for l in lines if l.source_family == "3pl_xlsx"]
        has_3pl_rate = rules.pick_pack_cents is not None or rules.receiving_pallet_cents is not None
        if three_pl and has_3pl_rate:
            rules_run.append("AUD-09")
        for f in threepl_findings(three_pl, rules) if "AUD-09" in rules_run else []:
            line = next(l for l in three_pl if (l.tracking_number or l.invoice_number) == f.reference)
            findings.append(_from(f, line))

        # AUD-07: carrier billed on the published 139 divisor when the contract grants a lower one.
        dim_lines = [
            l
            for l in lines
            if l.charge_code == "FRT"  # the divisor applies to base freight, not to adjustments or accessorials
            and _same_carrier(rules.vendor, l.source_family)
            and parse_cubic_inches(l.scanned_dims_in)
        ]
        if rules.negotiated_dim_divisor and rules.rate_per_lb_cents and dim_lines:
            rules_run.append("AUD-07")
            for line in dim_lines:
                if line.source_family == "3pl_xlsx":
                    continue
                cubic = parse_cubic_inches(line.scanned_dims_in)
                if cubic is None or line.billed_weight_lb is None:
                    continue
                billed_lb = int(line.billed_weight_lb)
                if billed_lb != -(-cubic // PUBLISHED_DIM_DIVISOR):
                    continue  # billed weight does not match the published divisor, so this rule does not apply
                f = dim_divisor_finding(
                    reference=line.tracking_number or line.invoice_number,
                    cubic_in=cubic,
                    billed_divisor=PUBLISHED_DIM_DIVISOR,
                    contract_divisor=rules.negotiated_dim_divisor,
                    rate_per_lb_cents=rules.rate_per_lb_cents,
                )
                if f is not None:
                    findings.append(
                        _from(
                            f,
                            line,
                            caveat="Actual weight is not ingested. Confirm the billed weight is dimensional before filing.",
                        )
                    )

    blocked = [BlockedRule(rule_id=rule, missing_input=why) for rule, why in BLOCKED_RULES.items()]
    return AuditRun(
        contract_id=contract_id,
        lines_considered=len(lines),
        findings=findings,
        total_variance_cents=sum(f.variance_cents for f in findings),
        rules_run=rules_run,
        blocked=blocked,
    )
