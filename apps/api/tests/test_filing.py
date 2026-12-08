"""Step 06: filing queue gates, mock portal submission, and closed-loop credit reconciliation.
Storage is redirected to tmp_path. No carrier portal is contacted.
"""
import pytest
from fastapi.testclient import TestClient

from app.engine.sample_ledger import build_reference_discrepancies
from app.core.tenancy import DEV_TENANT
from app.filing import portal, queue

T = DEV_TENANT


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(portal, "PORTAL_MODE", "mock")
    yield


@pytest.fixture
def client():
    from app.main import app
    return TestClient(app)


def test_unconfirmed_request_is_refused(client):
    r = client.post("/api/v1/filings", json={"claim_ids": ["DSC-2026-0891"], "confirmed": False})
    assert r.status_code == 409
    assert client.get("/api/v1/filings").json() == []


def test_ups_claim_queues_with_integer_variance():
    queued, refused = queue.enqueue(T, ["DSC-2026-0891"])
    assert refused == []
    assert queued[0].carrier == "UPS"
    assert queued[0].status == "queued"
    assert queued[0].amount_cents == 6830 - 1480  # 5350 cents, exact


def test_held_packaging_lab_claim_is_never_queued():
    queued, refused = queue.enqueue(T, ["DSC-2026-0896"])
    assert queued == []
    assert "held" in refused[0].reason
    assert queue.list_filings(T) == []


def test_unknown_claim_is_refused():
    _, refused = queue.enqueue(T, ["DSC-9999-0000"])
    assert refused[0].reason == "unknown claim"


def test_shipbob_claim_needs_manual_filing():
    queued, _ = queue.enqueue(T, ["DSC-2026-0893"])
    assert queued[0].status == "needs_manual"
    assert queued[0].carrier == "ShipBob 3PL"


def test_closed_window_is_refused(monkeypatch):
    items = {d.id: d for d in build_reference_discrepancies()}
    closed = items["DSC-2026-0891"].model_copy(
        update={"carrier_record": items["DSC-2026-0891"].carrier_record.model_copy(update={"days_until_dispute_cutoff": 0})}
    )
    monkeypatch.setattr(queue, "build_reference_discrepancies", lambda: [closed])
    _, refused = queue.enqueue(T, ["DSC-2026-0891"])
    assert refused[0].reason == "dispute window has closed"


def test_enqueue_is_idempotent_and_deduplicates():
    first, _ = queue.enqueue(T, ["DSC-2026-0891", "DSC-2026-0891"])
    second, _ = queue.enqueue(T, ["DSC-2026-0891"])
    assert len(queue.list_filings(T)) == 1
    assert first[0].idempotency_key == second[0].idempotency_key


def test_submit_returns_portal_ref_and_never_double_files():
    queue.enqueue(T, ["DSC-2026-0892"])
    a = queue.submit(T, "DSC-2026-0892")
    b = queue.submit(T, "DSC-2026-0892")
    assert a.status == "submitted"
    assert a.portal_ref.startswith("MOCK-FEDEX-")
    assert a.portal_ref == b.portal_ref


def test_live_mode_fails_closed(monkeypatch):
    queue.enqueue(T, ["DSC-2026-0891"])
    monkeypatch.setattr(portal, "PORTAL_MODE", "live")
    f = queue.submit(T, "DSC-2026-0891")
    assert f.status == "failed"
    assert "not configured" in f.note
    assert f.portal_ref is None


def test_credit_exact_match_settles():
    queue.enqueue(T, ["DSC-2026-0891"])
    queue.submit(T, "DSC-2026-0891")
    ref = queue.list_filings(T)[0].portal_ref
    out = queue.reconcile_credits(T, [queue.CreditMemo(credit_ref="CM-1", portal_ref=ref, amount_cents=5350)])
    assert out[0].outcome == "settled"
    assert out[0].matched_claim_id == "DSC-2026-0891"
    assert queue.list_filings(T)[0].status == "credited"


def test_partial_then_settled_across_two_memos():
    queue.enqueue(T, ["DSC-2026-0891"])
    queue.submit(T, "DSC-2026-0891")
    ref = queue.list_filings(T)[0].portal_ref
    first = queue.reconcile_credits(T, [queue.CreditMemo(credit_ref="CM-1", portal_ref=ref, amount_cents=2000)])
    assert first[0].outcome == "partial"
    second = queue.reconcile_credits(T, [queue.CreditMemo(credit_ref="CM-2", claim_id="DSC-2026-0891", amount_cents=3350)])
    assert second[0].outcome == "settled"
    assert second[0].credited_cents == 5350


def test_over_credit_is_flagged_not_silently_accepted():
    queue.enqueue(T, ["DSC-2026-0892"])
    queue.submit(T, "DSC-2026-0892")
    ref = queue.list_filings(T)[0].portal_ref
    out = queue.reconcile_credits(T, [queue.CreditMemo(credit_ref="CM-9", portal_ref=ref, amount_cents=9999)])
    assert out[0].outcome == "over_credit"
    assert "check the memo" in out[0].note


def test_unmatched_credit_is_reported():
    out = queue.reconcile_credits(T, [queue.CreditMemo(credit_ref="CM-X", portal_ref="MOCK-UPS-NOPE", amount_cents=100)])
    assert out[0].outcome == "unmatched"
    assert out[0].matched_claim_id is None


def test_routes_round_trip(client):
    r = client.post("/api/v1/filings", json={"claim_ids": ["DSC-2026-0891"], "confirmed": True})
    assert r.status_code == 200
    assert len(r.json()["queued"]) == 1
    s = client.post("/api/v1/filings/DSC-2026-0891/submit")
    assert s.json()["status"] == "submitted"
    ref = s.json()["portal_ref"]
    c = client.post("/api/v1/credit-memos/reconcile", json={"memos": [{"credit_ref": "CM-7", "portal_ref": ref, "amount_cents": 5350}]})
    assert c.json()[0]["outcome"] == "settled"
    assert client.post("/api/v1/filings/DSC-0000/submit").status_code == 404
