"""AUD-09 wiring: the 3PL reconciliation reads the warehouse, applies only confirmed contract terms,
and never writes to the audit ledger. Storage is redirected to tmp_path; the live store is never touched.
"""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from weasyprint import HTML

from app.contracts import vault
from app.core.tenancy import DEV_TENANT
from app.ingest import store
from app.ingest import mapping as mp
from app.ingest.pipeline import ingest_file
from app.main import app
from app.recon.threepl import reconcile_live_3pl

T = DEV_TENANT
THREEPL = Path(__file__).resolve().parents[3] / "data" / "samples" / "shipbob_3pl_sample.xlsx"

# Fixture rates, written for these tests. They are not terms from any real contract.
FIXTURE_TEXT = """
<p>Vendor: Acme Fulfilment Co</p>
<p>Effective date: 2026-01-15</p>
<p>Pick and pack fee: $20.00 per order.</p>
<p>Pallet receiving fee: $10.00 per pallet.</p>
"""


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "WAREHOUSE_PATH", tmp_path / "warehouse" / "charge_lines.parquet")
    monkeypatch.setattr(mp, "SCHEMA_CACHE_DIR", tmp_path / "schema_cache")
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def contract_pdf() -> bytes:
    return HTML(string=f"<html><body>{FIXTURE_TEXT}</body></html>").write_pdf()


def _ingest_3pl():
    _, lines = ingest_file(THREEPL.name, THREEPL.read_bytes())
    store.append_lines(lines)


def test_no_3pl_lines_in_warehouse():
    report = reconcile_live_3pl(T)
    assert report.status == "no_3pl_lines"
    assert report.findings == []


def test_unconfirmed_contract_is_not_applied(contract_pdf):
    _ingest_3pl()
    vault.save_contract(T, contract_pdf, "acme.pdf")
    report = reconcile_live_3pl(T)
    assert report.status == "no_confirmed_contract"
    assert report.findings == []
    assert report.total_variance_cents == 0


def test_confirmed_contract_flags_overbilled_lines(contract_pdf):
    _ingest_3pl()
    record = vault.save_contract(T, contract_pdf, "acme.pdf")
    vault.confirm_contract(T, record["id"])
    report = reconcile_live_3pl(T)
    assert report.status == "checked"
    assert report.contract_id == record["id"]
    assert report.lines_checked == 3
    assert report.finding_count == 2
    by_ref = {f.reference: f for f in report.findings}
    assert by_ref["SHPBOB-ORD-99281"].variance_cents == 525
    assert report.total_variance_cents == 525 + 200


def test_confirm_refuses_contract_that_did_not_compile():
    blank = HTML(string="<html><body></body></html>").write_pdf()
    record = vault.save_contract(T, blank, "scan.pdf")
    with pytest.raises(ValueError):
        vault.confirm_contract(T, record["id"])


def test_reupload_keeps_confirmation(contract_pdf):
    record = vault.save_contract(T, contract_pdf, "acme.pdf")
    vault.confirm_contract(T, record["id"])
    again = vault.save_contract(T, contract_pdf, "acme.pdf")
    assert again["confirmed"] is True


def test_routes_upload_confirm_and_reconcile(client, contract_pdf):
    _ingest_3pl()
    up = client.post("/api/v1/contracts", files={"file": ("acme.pdf", contract_pdf, "application/pdf")})
    assert up.status_code == 200
    cid = up.json()["id"]
    assert client.get("/api/v1/recon/3pl").json()["status"] == "no_confirmed_contract"
    assert client.post(f"/api/v1/contracts/{cid}/confirm").status_code == 200
    body = client.get("/api/v1/recon/3pl").json()
    assert body["status"] == "checked"
    assert body["finding_count"] == 2


def test_upload_rejects_non_pdf_and_unknown_confirm(client):
    bad = client.post("/api/v1/contracts", files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert bad.status_code == 400
    assert client.post("/api/v1/contracts/000000000000/confirm").status_code == 404


def test_reconcile_does_not_change_audit_ledger(contract_pdf):
    from app.engine.sample_ledger import build_reference_discrepancies
    before = [d.model_dump() for d in build_reference_discrepancies()]
    _ingest_3pl()
    record = vault.save_contract(T, contract_pdf, "acme.pdf")
    vault.confirm_contract(T, record["id"])
    reconcile_live_3pl(T)
    assert [d.model_dump() for d in build_reference_discrepancies()] == before
