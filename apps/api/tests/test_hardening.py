"""Step 08 (offline): tenant keys and isolation, encryption at rest, verified-credit metering, and the CFO summary."""
import os
import stat
import sys

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.api.v1 import filing  # noqa: F401  (ensures routes load)
from app.billing import metering
from app.contracts import vault
from app.core import crypto, tenancy
from app.core.config import settings
from app.core.tenancy import DEV_TENANT, current_tenant, tenant_dir
from app.filing import queue
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setattr(settings, "tenant_api_keys", "key-a-123:tenant-a,key-b-456:tenant-b")
    return monkeypatch


# ---------- tenancy ----------
def test_no_keys_in_development_uses_dev_tenant(client):
    assert client.get("/api/v1/filings").status_code == 200


def test_no_keys_in_production_fails_closed(monkeypatch, client):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "tenant_api_keys", "")
    assert client.get("/api/v1/filings").status_code == 503


def test_keys_required_when_configured(keys, client):
    assert client.get("/api/v1/filings").status_code == 401
    assert client.get("/api/v1/filings", headers={"X-Tenant-Key": "nope"}).status_code == 401
    assert client.get("/api/v1/filings", headers={"X-Tenant-Key": "key-a-123"}).status_code == 200


def test_current_tenant_resolves_each_key(keys):
    assert current_tenant("key-a-123") == "tenant-a"
    assert current_tenant("key-b-456") == "tenant-b"


def test_invalid_tenant_ids_are_rejected():
    for bad in ["../etc", "Upper", "", "a" * 41, "has space"]:
        with pytest.raises(ValueError):
            tenant_dir(bad)


def test_tenants_cannot_see_each_others_filings(keys):
    queue.enqueue("tenant-a", ["DSC-2026-0891"])
    assert len(queue.list_filings("tenant-a")) == 1
    assert queue.list_filings("tenant-b") == []
    with pytest.raises(KeyError):
        queue.submit("tenant-b", "DSC-2026-0891")


def test_tenant_b_cannot_confirm_tenant_a_contract(keys):
    from weasyprint import HTML
    pdf = HTML(string="<html><body><p>Vendor: Acme Co</p><p>Pick and pack fee: $20.00 per order.</p></body></html>").write_pdf()
    record = vault.save_contract("tenant-a", pdf, "a.pdf")
    assert vault.confirm_contract("tenant-b", record["id"]) is None
    assert vault.list_contracts("tenant-b") == []


# ---------- encryption at rest ----------
def test_round_trip_and_ciphertext_differs():
    token = crypto.encrypt(b"secret")
    assert token != b"secret"
    assert crypto.decrypt(token) == b"secret"


def test_wrong_key_is_refused(monkeypatch):
    token = crypto.encrypt(b"secret")
    monkeypatch.setenv("LOCAL_DATA_KEY", Fernet.generate_key().decode())
    with pytest.raises(crypto.CryptoError):
        crypto.decrypt(token)


@pytest.mark.skipif(
    sys.platform == "win32",
    reason=(
        "Windows has no POSIX mode bits: chmod(0o600) only clears the read-only "
        "flag and stat() still reports 0o666, so the assertion below cannot hold there. "
        "crypto.py still calls chmod 0o600, which POSIX hosts verify."
    ),
)
def test_dev_key_file_is_private():
    crypto.encrypt(b"x")
    mode = stat.S_IMODE(os.stat(crypto.DEV_KEY_PATH).st_mode)
    assert mode == 0o600


def test_production_requires_local_data_key(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(crypto.KeyProviderNotConfigured):
        crypto.encrypt(b"x")


def test_invalid_local_data_key_is_refused(monkeypatch):
    monkeypatch.setenv("LOCAL_DATA_KEY", "not-a-fernet-key")
    with pytest.raises(crypto.KeyProviderNotConfigured):
        crypto.encrypt(b"x")


def test_kms_arn_fails_closed(monkeypatch):
    monkeypatch.setattr(settings, "kms_master_key_arn", "arn:aws:kms:example")
    with pytest.raises(crypto.KeyProviderNotConfigured, match="KMS"):
        crypto.encrypt(b"x")


def test_contract_pdf_is_not_plaintext_on_disk(tmp_path):
    from weasyprint import HTML
    pdf = HTML(string="<html><body><p>Vendor: Acme Co</p></body></html>").write_pdf()
    record = vault.save_contract(DEV_TENANT, pdf, "a.pdf")
    stored = (tenant_dir(DEV_TENANT) / "contract_vault" / f"{record['id']}.pdf.enc").read_bytes()
    assert not stored.startswith(b"%PDF")
    assert b"Acme" not in stored
    assert vault.pdf_bytes(DEV_TENANT, record["id"]) == pdf


# ---------- metering ----------
def test_fee_is_integer_half_up():
    assert metering.fee_cents(5350, 1000) == 535
    assert metering.fee_cents(1, 5000) == 1          # 0.5 rounds up
    assert metering.fee_cents(1, 4999) == 0          # 0.4999 rounds down
    assert metering.fee_cents(0, 1000) == 0
    with pytest.raises(ValueError):
        metering.fee_cents(-1, 1000)


def _settled(tenant: str, claim: str = "DSC-2026-0891") -> None:
    queue.enqueue(tenant, [claim])
    queue.submit(tenant, claim)
    ref = next(f.portal_ref for f in queue.list_filings(tenant) if f.claim_id == claim)
    queue.reconcile_credits(tenant, [queue.CreditMemo(credit_ref="CM-1", portal_ref=ref, amount_cents=5350)])


def test_no_rate_means_nothing_is_metered(monkeypatch):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 0)
    _settled("tenant-a")
    out = metering.meter_settled("tenant-a")
    assert out["status"] == "rate_not_set"
    assert out["recorded"] == []


def test_settled_claim_is_metered_exactly_once(monkeypatch):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 1000)
    _settled("tenant-a")
    first = metering.meter_settled("tenant-a")
    second = metering.meter_settled("tenant-a")
    assert first["status"] == "ok"
    assert first["recorded"][0]["fee_cents"] == 535
    assert second["recorded"] == []
    assert second["total_fee_cents"] == 535


def test_partial_credit_is_not_metered(monkeypatch):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 1000)
    queue.enqueue("tenant-a", ["DSC-2026-0891"])
    queue.submit("tenant-a", "DSC-2026-0891")
    ref = queue.list_filings("tenant-a")[0].portal_ref
    queue.reconcile_credits("tenant-a", [queue.CreditMemo(credit_ref="CM-1", portal_ref=ref, amount_cents=100)])
    assert metering.meter_settled("tenant-a")["recorded"] == []


def test_live_stripe_fails_closed(monkeypatch):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 1000)
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_live_placeholder")
    _settled("tenant-a")
    out = metering.meter_settled("tenant-a")
    assert out["status"] == "failed"
    assert "not wired" in out["note"]
    assert out["recorded"] == []


def test_metering_is_per_tenant(monkeypatch):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 1000)
    _settled("tenant-a")
    assert metering.meter_settled("tenant-b")["recorded"] == []


# ---------- CFO summary ----------
def test_portal_summary_is_tenant_scoped_and_integer(keys, monkeypatch, client):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 1000)
    _settled("tenant-a")
    body = client.get("/api/v1/portal/summary", headers={"X-Tenant-Key": "key-a-123"}).json()
    assert body["tenant"] == "tenant-a"
    assert body["credited_cents"] == 5350
    assert body["billing"]["total_fee_cents"] == 0  # not metered until /billing/meter runs
    assert isinstance(body["credited_cents"], int)
    other = client.get("/api/v1/portal/summary", headers={"X-Tenant-Key": "key-b-456"}).json()
    assert other["credited_cents"] == 0
    assert other["filings_by_status"] == {}


def test_billing_meter_route(keys, monkeypatch, client):
    monkeypatch.setattr(settings, "verified_credit_fee_bps", 1000)
    _settled("tenant-a")
    r = client.post("/api/v1/billing/meter", headers={"X-Tenant-Key": "key-a-123"})
    assert r.json()["total_fee_cents"] == 535
