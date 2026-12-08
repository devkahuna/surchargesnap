"""Step 02 verification gate: multi-carrier ingestion, invariant checks, stitching, AI contract."""
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ai.schema_mapper import propose_mapping_with_llm
from app.core.money import parse_money_to_cents
from app.ingest import mapping as mp
from app.ingest import store
from app.ingest.pipeline import ingest_file
from app.ingest.schemas import ChargeLine
from app.ingest.stitcher import stitch

ROOT = Path(__file__).resolve().parents[3]
SAMPLES = ROOT / "data" / "samples"


@pytest.fixture(autouse=True)
def isolated_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "WAREHOUSE_PATH", tmp_path / "warehouse" / "charge_lines.parquet")
    monkeypatch.setattr(mp, "SCHEMA_CACHE_DIR", tmp_path / "schema_cache")
    yield


def _ingest(name: str):
    return ingest_file(name, (SAMPLES / name).read_bytes())


# ---------- exact money ----------
@pytest.mark.parametrize(
    "raw,expected",
    [("14.80", 1480), ("$1,234.50", 123450), ("(12.00)", -1200), ("-3.10", -310), ("0", 0)],
)
def test_money_parsing_is_exact(raw, expected):
    assert parse_money_to_cents(raw) == expected


@pytest.mark.parametrize("raw", ["", "12.345", "abc"])
def test_money_parsing_rejects_ambiguous_input(raw):
    with pytest.raises(ValueError):
        parse_money_to_cents(raw)


# ---------- UPS 250-column fixture ----------
def test_ups_250_column_file_is_detected_and_checked():
    result, lines = _ingest("ups_billing_v61_sample.csv")
    assert result.status == "parsed"
    assert result.family == "ups_billing_v61"
    assert result.mapping_origin == "alias"
    assert result.charge_lines == 6
    assert len(lines) == 6
    checks = {c.invoice_number: c for c in result.invoice_checks}
    assert checks["ULN-0563196946"].status == "verified"
    assert checks["ULN-0563196946"].computed_cents == 12165
    # Main sample reconciles to the cent for every invoice.
    assert checks["ULN-0563196947"].status == "verified"
    assert checks["ULN-0563196947"].computed_cents == 3650


def test_ups_mismatch_demo_flags_the_planted_error():
    # Demo fixture: lines sum to 36.50 but the summary says 38.00. The invariant must catch it.
    result, _ = _ingest("ups_billing_mismatch_demo.csv")
    checks = {c.invoice_number: c for c in result.invoice_checks}
    assert checks["ULN-0563196946"].status == "verified"
    assert checks["ULN-0563196947"].status == "mismatch"
    assert checks["ULN-0563196947"].delta_cents == -150


# ---------- other families ----------
def test_fedex_fbo_file_reconciles_to_the_cent():
    result, _ = _ingest("fedex_fbo_sample.csv")
    assert result.status == "parsed"
    assert result.family == "fedex_fbo"
    assert result.invoice_checks[0].status == "verified"
    assert result.invoice_checks[0].computed_cents == 5375


def test_edi_210_fixture_reconciles():
    result, lines = _ingest("edi210_sample.edi")
    assert result.status == "parsed"
    assert result.family == "edi_210"
    assert [l.amount_cents for l in lines] == [1480, 2550]
    assert result.invoice_checks[0].status == "verified"


def test_3pl_xlsx_fixture_reconciles_and_keeps_blank_tracking_lines():
    result, lines = _ingest("shipbob_3pl_sample.xlsx")
    assert result.status == "parsed"
    assert result.family == "3pl_xlsx"
    assert result.invoice_checks[0].status == "verified"
    assert any(l.tracking_number == "" for l in lines)


# ---------- stitcher ----------
def test_stitcher_groups_lagged_surcharges_onto_the_parent_tracking_number():
    _, lines_a = _ingest("ups_billing_v61_sample.csv")
    shipments = {s.tracking_number: s for s in stitch(lines_a)}
    parent = shipments["1Z999AA10192837465"]
    assert parent.line_count == 3
    assert parent.invoice_numbers == ["ULN-0563196946", "ULN-0563196947"]
    assert parent.total_cents == 14_80 + 53_50 + 25_50
    assert parent.lagged is True
    assert parent.within_180_day_window is True


def test_stitcher_flags_windows_longer_than_180_days():
    lines = [
        ChargeLine(
            source_family="generic_csv", source_file="x", row_index=2, invoice_number="A",
            invoice_date=date(2026, 1, 1), tracking_number="T1", charge_code="FRT", amount_cents=100,
        ),
        ChargeLine(
            source_family="generic_csv", source_file="x", row_index=3, invoice_number="B",
            invoice_date=date(2026, 9, 1), tracking_number="T1", charge_code="ACC", amount_cents=50,
        ),
    ]
    shipment = stitch(lines)[0]
    assert shipment.within_180_day_window is False
    assert shipment.total_cents == 150


# ---------- AI contract ----------
def test_ai_mapping_must_point_at_real_headers():
    headers = ["Invoice #", "Tracking", "Fee", "Amount"]
    good = {"invoice_number": "Invoice #", "tracking_number": "Tracking", "charge_code": "Fee", "amount": "Amount"}
    validated = mp.validate_ai_mapping(good, headers, "generic_csv", "fp")
    assert validated.origin == "ai_validated"

    hallucinated = dict(good, amount="Total Due (USD)")
    with pytest.raises(ValueError, match="does not exist"):
        mp.validate_ai_mapping(hallucinated, headers, "generic_csv", "fp")

    missing = {k: v for k, v in good.items() if k != "amount"}
    with pytest.raises(ValueError, match="missing required"):
        mp.validate_ai_mapping(missing, headers, "generic_csv", "fp")


def test_unknown_layout_is_held_for_mapping_not_guessed():
    raw = b"Col A,Col B,Col C\n1,2,3\n"
    result, lines = ingest_file("mystery.csv", raw)
    assert result.status == "needs_mapping"
    assert lines == []
    assert propose_mapping_with_llm(["Col A"], []) is None


# ---------- API ----------
def test_ingest_api_round_trip():
    from app.main import app

    client = TestClient(app)
    files = [
        ("files", (name, (SAMPLES / name).read_bytes(), "application/octet-stream"))
        for name in ["ups_billing_v61_sample.csv", "fedex_fbo_sample.csv", "edi210_sample.edi", "shipbob_3pl_sample.xlsx"]
    ]
    res = client.post("/api/v1/ingest/files", files=files)
    assert res.status_code == 200, res.text
    body = res.json()
    assert len(body["files"]) == 4
    assert body["lines_added"] == 6 + 3 + 2 + 3
    assert all(f["status"] == "parsed" for f in body["files"])

    shipments = client.get("/api/v1/ingest/shipments").json()
    assert any(s["tracking_number"] == "1Z999AA10192837465" for s in shipments)

    ledger = client.get("/api/v1/ingest/ledger").json()
    assert sum(row["total_cents"] for row in ledger) == sum(
        f["total_billed_cents"] for f in body["files"]
    )

    status = client.get("/api/v1/ingest/status").json()
    assert status["has_data"] is True
    assert status["charge_lines"] == 14
    assert status["verified"] == 5 and status["mismatched"] == 0
    assert status["total_billed_cents"] == sum(f["total_billed_cents"] for f in body["files"])

    assert client.delete("/api/v1/ingest/store").json() == {"status": "reset"}
    empty = client.get("/api/v1/ingest/status").json()
    assert empty["has_data"] is False and empty["invoices"] == 0
    assert client.get("/api/v1/ingest/shipments").json() == []
