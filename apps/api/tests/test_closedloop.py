"""Step 07: closed-loop address write-back and the fixed-query copilot. All storage is redirected to tmp_path."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.copilot import intents
from app.core import crypto
from app.core.tenancy import DEV_TENANT, tenant_dir
from app.ingest import mapping as mp
from app.ingest import store as ingest_store
from app.ingest.pipeline import ingest_file
from app.truth import store as truth_store
from app.truth.schemas import TruthRecord
from app.writeback import address

SAMPLES = Path(__file__).resolve().parents[3] / "data" / "samples"
T = DEV_TENANT
ORDER = "#HC-48291"
SHIPPED = "600 Congress Ave Suite 200, Austin, TX 78701"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(truth_store, "TRUTH_PATH", tmp_path / "wms_truth.parquet")
    monkeypatch.setattr(address, "SHOPIFY_MODE", "mock")
    monkeypatch.setattr(ingest_store, "WAREHOUSE_PATH", tmp_path / "charge_lines.parquet")
    monkeypatch.setattr(mp, "SCHEMA_CACHE_DIR", tmp_path / "schema_cache")
    truth_store.upsert([
        TruthRecord(source="shopify", oms_order_id=ORDER, oms_status="fulfilled", shipped_address=SHIPPED, cass_dpv_deliverable=True),
        TruthRecord(source="shopify", oms_order_id="#HC-48302", oms_status="cancelled", shipped_address="88 Ghost Rd, Springfield, IL 62704", cass_dpv_deliverable=False),
        TruthRecord(source="shopify", oms_order_id="#HC-OPEN", oms_status="fulfilled", shipped_address="1 Main St, Austin, TX 78701", cass_dpv_deliverable=None),
        TruthRecord(source="shopify", oms_order_id="#HC-NODPV", oms_status="fulfilled", shipped_address="9 Oak St, Austin, TX 78701", cass_dpv_deliverable=False),
    ])
    yield


@pytest.fixture
def client():
    from app.main import app
    return TestClient(app)


def _propose(current=SHIPPED, proposed="600 Congress Ave #200, Austin, TX 78701", order=ORDER):
    return address.propose(order, "8841210", current, proposed)


# ---------- address write-back gates ----------
def test_unit_designator_change_is_proposed():
    p = _propose()
    assert p.changes == {"street": {"from": "600 Congress Ave Suite 200", "to": "600 Congress Ave #200"}}
    assert p.idempotency_key


@pytest.mark.parametrize("proposed", [
    "600 Congress Ave Suite 200, Dallas, TX 78701",          # city changed
    "600 Congress Ave Suite 200, Austin, TX 78702",          # ZIP changed
    "601 Congress Ave Suite 200, Austin, TX 78701",          # street number changed
    "600 Congress Blvd Suite 200, Austin, TX 78701",         # street name changed
    "600 Congress Ave Suite 200, Austin, TX 78701-4021",     # ZIP+4 added is a change to ZIP
])
def test_non_unit_changes_are_refused(proposed):
    with pytest.raises(address.WritebackRefused):
        _propose(proposed=proposed)


def test_address_that_did_not_ship_is_refused():
    with pytest.raises(address.WritebackRefused, match="does not match"):
        _propose(current="600 Congress Ave Suite 300, Austin, TX 78701")


def test_identical_address_is_refused():
    with pytest.raises(address.WritebackRefused, match="same"):
        _propose(proposed=SHIPPED)


def test_non_deliverable_address_is_refused():
    with pytest.raises(address.WritebackRefused, match="CASS"):
        address.propose("#HC-NODPV", "1", "9 Oak St, Austin, TX 78701", "9 Oak St #2, Austin, TX 78701")


def test_cancelled_order_is_refused():
    with pytest.raises(address.WritebackRefused, match="not fulfilled"):
        address.propose("#HC-48302", "1", "88 Ghost Rd, Springfield, IL 62704", "88 Ghost Rd #2, Springfield, IL 62704")


def test_unverified_dpv_is_refused():
    with pytest.raises(address.WritebackRefused, match="CASS"):
        address.propose("#HC-OPEN", "1", "1 Main St, Austin, TX 78701", "1 Main St #3, Austin, TX 78701")


def test_unknown_order_is_refused():
    with pytest.raises(address.WritebackRefused, match="no ground-truth"):
        address.propose("#HC-NONE", "1", SHIPPED, "600 Congress Ave #200, Austin, TX 78701")


# ---------- apply ----------
def test_apply_needs_confirmation():
    with pytest.raises(address.WritebackRefused, match="confirmation"):
        address.apply(T, _propose(), confirmed=False)


def test_apply_writes_once_and_is_idempotent():
    p = _propose()
    first = address.apply(T, p, confirmed=True)
    second = address.apply(T, p, confirmed=True)
    assert first.status == "applied"
    assert second.status == "applied"
    log = json.loads(crypto.decrypt((tenant_dir(T) / "writeback_log.json.enc").read_bytes()))
    assert list(log) == [p.idempotency_key]


def test_forged_proposal_is_rejected_at_apply():
    p = _propose()
    forged = p.model_copy(update={"proposed": "600 Congress Ave #200, Dallas, TX 78701"})
    with pytest.raises(address.WritebackRefused):
        address.apply(T, forged, confirmed=True)
    assert not (tenant_dir(T) / "writeback_log.json.enc").exists()


def test_live_shopify_fails_closed(monkeypatch):
    monkeypatch.setattr(address, "SHOPIFY_MODE", "live")
    result = address.apply(T, _propose(), confirmed=True)
    assert result.status == "failed"
    assert "not configured" in result.note


def test_writeback_routes(client):
    body = {"oms_order_id": ORDER, "shopify_customer_id": "8841210", "current_address": SHIPPED, "proposed_address": "600 Congress Ave #200, Austin, TX 78701"}
    r = client.post("/api/v1/writeback/address/propose", json=body)
    assert r.status_code == 200
    proposal = r.json()
    assert client.post("/api/v1/writeback/address/apply", json={"proposal": proposal, "confirmed": False}).status_code == 409
    ok = client.post("/api/v1/writeback/address/apply", json={"proposal": proposal, "confirmed": True})
    assert ok.json()["status"] == "applied"
    bad = dict(body, proposed_address="600 Congress Ave #200, Dallas, TX 78701")
    assert client.post("/api/v1/writeback/address/propose", json=bad).status_code == 422


# ---------- copilot ----------
def _load_ups():
    _, lines = ingest_file("ups_billing_v61_sample.csv", (SAMPLES / "ups_billing_v61_sample.csv").read_bytes())
    ingest_store.append_lines(lines)


def test_copilot_matches_fixed_query_and_sums_in_cents():
    _load_ups()
    out = intents.run("spend by carrier")
    assert out["intent"] == "spend_by_family"
    assert "SUM(amount_cents)" in out["sql"]
    assert sum(r["total_cents"] for r in out["rows"]) == sum(
        row["total_cents"] for row in intents.run("total by source family")["rows"]
    )
    assert all(isinstance(r["total_cents"], int) for r in out["rows"])
    assert all(r["total_usd"].startswith("$") for r in out["rows"])


def test_copilot_refuses_unsupported_question_with_menu():
    with pytest.raises(intents.Refused) as exc:
        intents.run("drop the charge_lines table")
    assert "only answer these questions" in str(exc.value)


def test_copilot_empty_warehouse_returns_no_rows():
    out = intents.run("largest charges")
    assert out["rows"] == []


def test_copilot_sql_text_is_fixed_regardless_of_input():
    before = intents.match("top charge codes").sql
    intents.run("top charge codes; DROP TABLE charge_lines")  # matches the fixed intent, SQL unchanged
    assert intents.match("top charge codes").sql == before
    assert "DROP" not in before.upper()


def test_copilot_stream_events(client):
    _load_ups()
    r = client.get("/api/v1/copilot/ask", params={"q": "invoice totals"})
    assert r.headers["content-type"].startswith("text/event-stream")
    events = [line.split(": ", 1)[1] for line in r.text.splitlines() if line.startswith("event: ")]
    assert events[0] == "intent"
    assert events[-1] == "done"
    assert "row" in events


def test_copilot_stream_refusal(client):
    r = client.get("/api/v1/copilot/ask", params={"q": "what is the weather"})
    assert "event: error" in r.text


def test_unit_swap_after_validation_is_caught_by_fingerprint():
    # A different unit still passes every gate in propose(), so only the fingerprint check can catch the swap.
    p = _propose()
    swapped = p.model_copy(update={"proposed": "600 Congress Ave #999, Austin, TX 78701"})
    with pytest.raises(address.WritebackRefused, match="does not match the validated"):
        address.apply(T, swapped, confirmed=True)
    assert not (tenant_dir(T) / "writeback_log.json.enc").exists()
