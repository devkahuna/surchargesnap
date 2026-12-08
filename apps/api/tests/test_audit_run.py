"""Audit run over ingested lines. The contract is stubbed with a confirmed record, so no PDF is needed."""
from datetime import date

import pytest

from app.audit import run as audit_run
from app.ingest.schemas import ChargeLine
from app.audit.run import parse_cubic_inches, run_audit
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


def _contract(**rules):
    base = {"vendor": "FedEx", "status": "compiled", "negotiated_dim_divisor": None,
            "pick_pack_cents": None, "receiving_pallet_cents": None, "rate_per_lb_cents": None}
    base.update(rules)
    return [{"id": "c1", "confirmed": True, "rules": base}]


def _ups(tracking, dims, billed_lb, amount, invoice="INV-1"):
    return ChargeLine(source_family="ups_billing_v61", source_file="ups.csv", row_index=2,
                      invoice_number=invoice, invoice_date=date(2026, 11, 20), tracking_number=tracking,
                      charge_code="FRT", charge_description="Ground Commercial Zone 5",
                      billed_weight_lb=billed_lb, scanned_dims_in=dims, amount_cents=amount)


def _3pl(code, desc, amount):
    return ChargeLine(source_family="3pl_xlsx", source_file="3pl.xlsx", row_index=2, invoice_number="SB-1",
                      tracking_number=f"ORD-{amount}", charge_code=code, charge_description=desc, amount_cents=amount)


def test_parse_cubic_inches_rounds_up_and_rejects_bad_input():
    assert parse_cubic_inches("18.0x14.0x10.0") == 2520
    assert parse_cubic_inches("16.2x10x10") == 1620
    assert parse_cubic_inches(None) is None
    assert parse_cubic_inches("18x14") is None
    assert parse_cubic_inches("0x5x5") is None


def test_no_confirmed_contract_runs_nothing_and_lists_blocked_rules(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: [])
    result = run_audit("t", lines=[_ups("1Z1", "18.0x14.0x10.0", 19, 1480)])
    assert result.contract_id is None and result.rules_run == [] and result.findings == []
    assert {b.rule_id for b in result.blocked} >= {"AUD-01", "AUD-02", "AUD-08"}


def test_unconfirmed_contract_is_ignored(monkeypatch):
    rec = _contract(negotiated_dim_divisor=166, rate_per_lb_cents=68)
    rec[0]["confirmed"] = False
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: rec)
    assert run_audit("t", lines=[_ups("1Z1", "18.0x14.0x10.0", 19, 1480)]).contract_id is None


def test_aud07_flags_published_divisor_when_contract_grants_166(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: _contract(vendor="UPS", negotiated_dim_divisor=166, rate_per_lb_cents=100))
    # 2520 cu in: 139 divisor -> 19 lb (billed), 166 divisor -> 16 lb. Variance 3 lb x 100 cents.
    result = run_audit("t", lines=[_ups("1Z1", "18.0x14.0x10.0", 19, 1480)])
    assert result.rules_run == ["AUD-07"]
    assert len(result.findings) == 1
    f = result.findings[0]
    assert (f.rule_id, f.expected_cents, f.billed_cents, f.variance_cents) == ("AUD-07", 1600, 1900, 300)
    assert "Actual weight" in f.caveat and result.total_variance_cents == 300


def test_aud07_skips_lines_not_billed_on_published_divisor(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: _contract(negotiated_dim_divisor=166, rate_per_lb_cents=100))
    # Billed 16 lb already matches the contract divisor, so there is no variance to claim.
    assert run_audit("t", lines=[_ups("1Z1", "18.0x14.0x10.0", 16, 1480)]).findings == []


def test_aud07_does_not_apply_a_fedex_contract_to_ups_lines(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: _contract(negotiated_dim_divisor=166, rate_per_lb_cents=100))
    result = run_audit("t", lines=[_ups("1Z1", "18.0x14.0x10.0", 19, 1480)])  # vendor FedEx, carrier UPS
    assert result.rules_run == [] and result.findings == []


def test_aud07_ignores_adjustment_rows_for_the_same_package(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: _contract(vendor="UPS", negotiated_dim_divisor=166, rate_per_lb_cents=100))
    adj = _ups("1Z1", "35.2x18.1x16.0", 79, 5350)
    adj = adj.model_copy(update={"charge_code": "ADJ"})
    result = run_audit("t", lines=[_ups("1Z1", "18.0x14.0x10.0", 19, 1480), adj])
    assert [f.rule_id for f in result.findings] == ["AUD-07"] and len(result.findings) == 1


def test_aud09_flags_pick_pack_above_sow_rate(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: _contract(pick_pack_cents=200, receiving_pallet_cents=1000))
    lines = [_3pl("Pick & Pack", "Single-line pick and pack", 250), _3pl("Pick & Pack", "Single-line pick and pack", 180),
             _3pl("Receiving", "Pallet receiving", 1000)]
    result = run_audit("t", lines=lines)
    assert result.rules_run == ["AUD-09"]
    assert [(f.rule_id, f.variance_cents) for f in result.findings] == [("AUD-09", 50)]


def test_no_findings_without_matching_inputs(monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: _contract(negotiated_dim_divisor=166))
    result = run_audit("t", lines=[_ups("1Z1", None, 19, 1480)])
    assert result.findings == [] and result.rules_run == []  # no dimensions, so AUD-07 does not run


def test_audit_route_returns_run(client, monkeypatch):
    monkeypatch.setattr(audit_run.vault, "list_contracts", lambda t: [])
    monkeypatch.setattr(audit_run, "load_lines", lambda: [])
    r = client.get("/api/v1/audit/run")
    assert r.status_code == 200
    assert r.json()["rules_run"] == [] and r.json()["lines_considered"] == 0
