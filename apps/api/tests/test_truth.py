"""Step 03: ground-truth connectors (OAuth + API key), CSV drop fallback, CASS/RDI classifier."""
import pytest
from fastapi.testclient import TestClient

from app.api.v1 import truth as truth_api
from app.core.config import settings
from app.truth import store
from app.truth.classifier import classify
from app.truth.connectors import shopify
from app.truth.csv_drop import parse_csv_drop
from app.truth.schemas import DimsIn, TruthRecord


@pytest.fixture(autouse=True)
def isolated_truth(tmp_path, monkeypatch):
    # Real store and connection state are never touched by tests.
    monkeypatch.setattr(store, "TRUTH_PATH", tmp_path / "wms_truth.parquet")
    for name in ("shopify_shop_domain", "shopify_client_id", "shopify_client_secret", "shipstation_api_key", "shipstation_api_secret"):
        monkeypatch.setattr(settings, name, "")
    truth_api._TOKENS.clear()
    truth_api._PENDING_STATES.clear()
    truth_api._CONNECTED.clear()
    yield


CSV_HEADER = (
    "oms_order_id,oms_status,tracking_number,sku_code,carton_code,length_in,width_in,height_in,"
    "ntep_weight_lb,shipped_address,cass_dpv_deliverable,rdi_classification\n"
)


# ---------- CSV drop ----------
def test_csv_drop_accepts_valid_rows_and_reports_row_errors_with_line_numbers():
    raw = (
        CSV_HEADER
        + "#HC-1,fulfilled,1Z999AA10192837465,DUTCH-OVEN,CARTON-B4,18,14,10,14.4,1420 Industrial Pkwy,yes,commercial\n"
        + "#HC-2,shipped_maybe,,,,,,,,1 Main St,,\n"
        + "#HC-3,cancelled,,,,18,,10,,2 Main St,no,residential\n"
        + "#HC-4,fulfilled,,,,,,,,3 Main St,,\n"
    )
    records, errors = parse_csv_drop(raw.encode())
    assert [r.oms_order_id for r in records] == ["#HC-1", "#HC-4"]
    assert records[0].dims_in == DimsIn(length_in=18, width_in=14, height_in=10)
    assert records[0].cass_dpv_deliverable is True
    assert records[1].dims_in is None and records[1].cass_dpv_deliverable is None
    assert any(e.startswith("line 3: unknown oms_status") for e in errors)
    assert any(e.startswith("line 4:") and "all be filled or all blank" in e for e in errors)


def test_csv_drop_rejects_missing_required_columns():
    from app.truth.csv_drop import MissingColumnsError

    with pytest.raises(MissingColumnsError):
        parse_csv_drop(b"oms_order_id,oms_status\n#HC-1,fulfilled\n")


# ---------- classifier ----------
def test_classifier_flags_cancelled_undeliverable_and_unverified_truth():
    record = TruthRecord(
        source="shopify",
        oms_order_id="#HC-9",
        oms_status="cancelled",
        shipped_address="88 Ghost Rd",
        cass_dpv_deliverable=False,
        rdi_classification="residential",
    )
    result = classify(record)
    assert result.cancelled is True
    assert result.deliverable is False
    assert result.flags == ["cancelled_order", "undeliverable_address", "missing_dims", "missing_ntep_weight"]


def test_classifier_marks_fully_verified_record_clean():
    record = TruthRecord(
        source="shipstation",
        oms_order_id="#HC-1",
        oms_status="fulfilled",
        shipped_address="1 Main St",
        dims_in=DimsIn(length_in=10, width_in=8, height_in=6),
        ntep_weight_lb=2.0,
        cass_dpv_deliverable=True,
        rdi_classification="commercial",
    )
    assert classify(record).flags == []


# ---------- store ----------
def test_upsert_is_idempotent_per_source_and_order():
    rec = TruthRecord(source="csv_drop", oms_order_id="#HC-1", oms_status="fulfilled", shipped_address="1 Main St")
    store.upsert([rec])
    store.upsert([rec.model_copy(update={"oms_status": "cancelled"})])
    rows = store.read_records()
    assert len(rows) == 1 and rows[0].oms_status == "cancelled"


# ---------- Shopify OAuth (mock mode) ----------
def test_shopify_oauth_mock_round_trip_then_sync(monkeypatch):
    from app.main import app

    client = TestClient(app)
    assert client.post("/api/v1/truth/sync/shopify").status_code == 409

    start = client.get("/api/v1/truth/oauth/shopify/start").json()
    assert start["mode"] == "mock"
    # Follow the mock consent screen; it redirects back to the callback with a code and state.
    consent = client.get(start["authorize_url"].replace(settings.truth_redirect_base, "/api/v1"), follow_redirects=False)
    assert consent.status_code == 302
    callback_url = consent.headers["location"]
    assert "/truth/oauth/shopify/callback?code=mock-code&state=" in callback_url
    callback_path = callback_url.replace(settings.truth_redirect_base, "/api/v1")
    done = client.get(callback_path)
    assert done.status_code == 200 and done.json() == {"connected": True, "mode": "mock"}

    # The same state cannot be replayed.
    assert client.get(callback_path).status_code == 400

    report = client.post("/api/v1/truth/sync/shopify").json()
    assert report == {"provider": "shopify", "mode": "mock", "fetched": 2, "upserted": 2}
    statuses = {c["oms_order_id"]: c for c in client.get("/api/v1/truth/classifications").json()}
    assert statuses["#HC-48302"]["cancelled"] is True
    assert "cancelled_order" in statuses["#HC-48302"]["flags"]


def test_shopify_callback_rejects_unknown_state():
    from app.main import app

    client = TestClient(app)
    assert client.get("/api/v1/truth/oauth/shopify/callback?code=mock-code&state=forged").status_code == 400


def test_shopify_mock_rejects_wrong_code():
    with pytest.raises(ValueError):
        shopify.exchange_code("not-the-mock-code")


# ---------- ShipStation (API key, mock mode) ----------
def test_shipstation_connect_then_sync_brings_dims_and_ntep_weight():
    from app.main import app

    client = TestClient(app)
    assert client.post("/api/v1/truth/sync/shipstation").status_code == 409
    assert client.post("/api/v1/truth/connect/shipstation").json() == {"connected": True, "mode": "mock"}
    report = client.post("/api/v1/truth/sync/shipstation").json()
    assert report["fetched"] == 2
    records = {r["oms_order_id"]: r for r in client.get("/api/v1/truth/records").json() if r["source"] == "shipstation"}
    assert records["#HC-48291"]["dims_in"] == {"length_in": 18.0, "width_in": 14.0, "height_in": 10.0}
    assert records["#HC-48291"]["ntep_weight_lb"] == 14.4


# ---------- live mode is selected only when credentials exist ----------
def test_shopify_live_mode_builds_real_authorize_url_without_network(monkeypatch):
    monkeypatch.setattr(settings, "shopify_shop_domain", "hearth-cast.myshopify.com")
    monkeypatch.setattr(settings, "shopify_client_id", "cid-123")
    monkeypatch.setattr(settings, "shopify_client_secret", "secret")
    assert shopify.mode == "live"
    url = shopify.authorize_url("state-xyz")
    assert url.startswith("https://hearth-cast.myshopify.com/admin/oauth/authorize?")
    assert "client_id=cid-123" in url and "scope=read_orders" in url and "state=state-xyz" in url
