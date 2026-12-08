"""AI schema mapper: validated proposals, rejected hallucinations, provider failures, cache reuse."""
import pytest
from pydantic_ai.models.test import TestModel

from app.ai import schema_mapper
from app.core.config import settings
from app.ingest import mapping as mp
from app.ingest import store
from app.ingest.pipeline import ingest_file

UNKNOWN_CSV = (
    b"Doc Ref,Posting Dt,Waybill No,Service Fee Code,Gross Charge,Notes\n"
    b"D-1,2026-11-03,WB-100,FRT,12.40,x\n"
    b"D-1,2026-11-03,WB-100,ACC,25.50,y\n"
    b"D-1,2026-11-03,WB-101,FRT,9.10,z\n"
)

GOOD_PROPOSAL = {
    "invoice_number": "Doc Ref",
    "invoice_date": "Posting Dt",
    "tracking_number": "Waybill No",
    "charge_code": "Service Fee Code",
    "amount": "Gross Charge",
}


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "WAREHOUSE_PATH", tmp_path / "wh" / "charge_lines.parquet")
    monkeypatch.setattr(mp, "SCHEMA_CACHE_DIR", tmp_path / "schema_cache")
    monkeypatch.setattr(settings, "llm_model", "")
    yield


def _use_model(monkeypatch, custom_args, calls: list):
    def fake(headers, sample_rows):
        calls.append(headers)
        return schema_mapper.propose_mapping_with_llm(headers, sample_rows, model=TestModel(custom_output_args=custom_args))

    monkeypatch.setattr("app.ingest.pipeline.propose_mapping_with_llm", fake)


def test_no_model_configured_holds_unknown_layout():
    result, lines = ingest_file("unknown.csv", UNKNOWN_CSV)
    assert result.status == "needs_mapping"
    assert "LLM_MODEL" in result.message
    assert lines == []


def test_validated_proposal_parses_and_is_cached(monkeypatch):
    calls: list = []
    _use_model(monkeypatch, GOOD_PROPOSAL, calls)

    result, lines = ingest_file("unknown.csv", UNKNOWN_CSV)
    assert result.status == "parsed"
    assert result.mapping_origin == "ai_validated"
    assert result.charge_lines == 3
    assert sum(l.amount_cents for l in lines) == 1240 + 2550 + 910
    assert {c.invoice_number: c.status for c in result.invoice_checks} == {"D-1": "no_summary"}
    assert len(calls) == 1

    # Second upload with identical headers: cache hit, no model call.
    again, _ = ingest_file("unknown_again.csv", UNKNOWN_CSV)
    assert again.status == "parsed"
    assert again.mapping_origin == "ai_cached"
    assert len(calls) == 1


def test_hallucinated_header_is_rejected(monkeypatch):
    bad = dict(GOOD_PROPOSAL, amount="Gross Total (USD)")
    _use_model(monkeypatch, bad, [])
    result, lines = ingest_file("unknown.csv", UNKNOWN_CSV)
    assert result.status == "needs_mapping"
    assert "rejected by validator" in result.message
    assert lines == []
    assert mp.load_cached_mapping(mp.fingerprint(list(UNKNOWN_CSV.decode().splitlines()[0].split(",")))) is None


def test_provider_failure_is_reported_not_swallowed(monkeypatch):
    def boom(headers, sample_rows):
        raise RuntimeError("upstream timeout")

    monkeypatch.setattr("app.ingest.pipeline.propose_mapping_with_llm", boom)
    result, _ = ingest_file("unknown.csv", UNKNOWN_CSV)
    assert result.status == "needs_mapping"
    assert "call failed: RuntimeError" in result.message
