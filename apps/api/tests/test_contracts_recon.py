"""Step 05: AUD-09 3PL reconciliation and the offline contract vault.

Contract rates below are fixture values written for these tests. They are not terms from any real agreement.
"""
from pathlib import Path

import pytest
from weasyprint import HTML

from app.contracts import vault
from app.core.tenancy import DEV_TENANT
from app.contracts.compiler import compile_contract
from app.ingest.pipeline import ingest_file
from app.recon.rules import billable_lb, dim_divisor_finding, threepl_findings

T = DEV_TENANT
ROOT = Path(__file__).resolve().parents[3]
THREEPL = ROOT / "data" / "samples" / "shipbob_3pl_sample.xlsx"

FIXTURE_TEXT = """
<h1>Carrier Services Agreement</h1>
<p>Vendor: Acme Fulfilment Co</p>
<p>Effective date: 2026-01-15</p>
<p>The carrier applies a DIM divisor of 139 for all parcels shipped under this agreement.</p>
<p>Late GSR refund requests are waived under section 4.2.</p>
<p>Pick and pack fee: $20.00 per order.</p>
<p>Pallet receiving fee: $10.00 per pallet.</p>
<p>Standard per-lb rate applies: $0.85 per lb.</p>
"""


@pytest.fixture
def contract_pdf() -> bytes:
    return HTML(string=f"<html><body>{FIXTURE_TEXT}</body></html>").write_pdf()


def test_compiler_reads_terms_with_page_citations(contract_pdf):
    rules = compile_contract(contract_pdf)
    assert rules.status == "compiled"
    assert rules.vendor == "Acme Fulfilment Co"
    assert rules.effective_from == "2026-01-15"
    assert rules.negotiated_dim_divisor == 139
    assert rules.gsr_late_refund_waived is True
    assert rules.pick_pack_cents == 2000
    assert rules.receiving_pallet_cents == 1000
    assert rules.rate_per_lb_cents == 85
    assert rules.citations and all(c.pdf_page == 1 for c in rules.citations)
    assert all(len(c.bbox_norm) == 4 for c in rules.citations)


def test_scanned_pdf_without_text_layer_needs_review():
    blank = HTML(string="<html><body></body></html>").write_pdf()
    rules = compile_contract(blank)
    assert rules.status == "needs_review"
    assert rules.text_layer_found is False
    assert rules.citations == []


def test_billable_weight_is_integer_ceiling():
    assert billable_lb(1000, 139) == 8   # 7.19 -> 8
    assert billable_lb(973, 139) == 7    # exactly 7
    assert billable_lb(1, 139) == 1
    with pytest.raises(ValueError):
        billable_lb(0, 139)


def test_aud07_flags_divisor_below_contract():
    # A smaller divisor bills more pounds. 1000 cu in: billed at 100 -> 10 lb; contract 139 -> 8 lb.
    f = dim_divisor_finding("1Z-TEST", cubic_in=1000, billed_divisor=100, contract_divisor=139, rate_per_lb_cents=85)
    assert f is not None
    assert f.rule_id == "AUD-07"
    assert f.expected_cents == 8 * 85
    assert f.billed_cents == 10 * 85
    assert f.variance_cents == 2 * 85


def test_aud07_larger_divisor_is_not_an_overcharge():
    # Billed at 166 -> 7 lb, which is less than the contract's 8 lb. Not flagged.
    assert dim_divisor_finding("1Z-TEST", 1000, 166, 139, 85) is None


def test_aud07_no_finding_when_divisor_matches_contract():
    assert dim_divisor_finding("1Z-TEST", 1000, 139, 139, 85) is None


def test_threepl_sample_ingests_with_expected_lines():
    _, lines = ingest_file(THREEPL.name, THREEPL.read_bytes())
    codes = sorted((l.charge_code, l.amount_cents) for l in lines)
    assert codes == [("Pick & Pack", 310), ("Pick & Pack", 2525), ("Receiving", 1200)]
    assert all(l.amount_cents != 4035 for l in lines), "invoice TOTAL row must not be a charge"


def test_aud09_flags_only_overbilled_lines(contract_pdf):
    rules = compile_contract(contract_pdf)
    _, lines = ingest_file(THREEPL.name, THREEPL.read_bytes())
    findings = threepl_findings(lines, rules)
    by_ref = {f.reference: f for f in findings}
    # Fixture rate 2000¢: 2525 is 525¢ over; 310 is under, so no finding.
    # Fixture receiving rate 1000¢: 1200 is 200¢ over.
    assert len(findings) == 2
    assert by_ref["SHPBOB-ORD-99281"].variance_cents == 525
    assert by_ref["SHPBOB-ORD-99281"].rule_id == "AUD-09"
    assert "SHPBOB-ORD-99282" not in by_ref
    assert any(f.variance_cents == 200 and f.expected_cents == 1000 for f in findings)


def test_vault_round_trip(contract_pdf):
    record = vault.save_contract(T, contract_pdf, "acme.pdf")
    assert vault.get_contract(T, record["id"])["rules"]["pick_pack_cents"] == 2000
    assert vault.pdf_bytes(T, record["id"]) == contract_pdf
    assert len(vault.list_contracts(T)) == 1
