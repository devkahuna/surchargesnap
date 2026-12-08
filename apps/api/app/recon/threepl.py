"""AUD-09 run against live 3PL charge lines. Read-only: it never writes to the warehouse or the audit ledger."""
from __future__ import annotations

from pydantic import BaseModel

from app.contracts.vault import confirmed_rules_for_3pl
from app.ingest.schemas import ChargeLine
from app.ingest.store import load_lines
from app.recon.rules import threepl_findings


class ThreePLFinding(BaseModel):
    rule_id: str
    reference: str
    expected_cents: int
    billed_cents: int
    variance_cents: int
    detail: str


class ThreePLReport(BaseModel):
    status: str  # "checked" | "no_confirmed_contract" | "no_3pl_lines"
    contract_id: str | None = None
    lines_checked: int = 0
    finding_count: int = 0
    total_variance_cents: int = 0
    findings: list[ThreePLFinding] = []
    note: str = ""


def reconcile_3pl(tenant: str, lines: list[ChargeLine]) -> ThreePLReport:
    three_pl = [l for l in lines if l.source_family == "3pl_xlsx"]
    if not three_pl:
        return ThreePLReport(status="no_3pl_lines", note="No 3PL charge lines are in the warehouse. Ingest a 3PL invoice first.")
    applied = confirmed_rules_for_3pl(tenant)
    if applied is None:
        return ThreePLReport(
            status="no_confirmed_contract",
            lines_checked=len(three_pl),
            note="No confirmed contract carries a 3PL rate. Upload the SOW and confirm its terms.",
        )
    contract_id, rules = applied
    findings = threepl_findings(three_pl, rules)
    return ThreePLReport(
        status="checked",
        contract_id=contract_id,
        lines_checked=len(three_pl),
        finding_count=len(findings),
        total_variance_cents=sum(f.variance_cents for f in findings),
        findings=[ThreePLFinding(**f.__dict__) for f in findings],
    )


def reconcile_live_3pl(tenant: str) -> ThreePLReport:
    # Charge lines are still one shared warehouse. Only the contract terms are per tenant.
    return reconcile_3pl(tenant, load_lines())
