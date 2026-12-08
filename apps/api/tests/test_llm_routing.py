"""Model routing: DeepSeek Flash primary, OpenAI backup, key-gated, offline when no keys are set.
No test calls a live provider. Provider failures are simulated with FunctionModel."""
from pathlib import Path

import pytest
from pydantic_ai.models.deepseek import DeepSeekChatModel
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.models.test import TestModel

from app.ai import schema_mapper
from app.core.config import settings
from app.ingest import mapping as mp
from app.ingest import store
from app.ingest.pipeline import ingest_file

ROOT = Path(__file__).resolve().parents[3]

GOOD = {
    "invoice_number": "Doc Ref",
    "invoice_date": "Posting Dt",
    "tracking_number": "Waybill No",
    "charge_code": "Service Fee Code",
    "amount": "Gross Charge",
}
UNKNOWN_CSV = (
    b"Doc Ref,Posting Dt,Waybill No,Service Fee Code,Gross Charge,Notes\n"
    b"D-1,2026-11-03,WB-100,FRT,12.40,x\n"
    b"D-1,2026-11-03,WB-100,ACC,25.50,y\n"
)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "WAREHOUSE_PATH", tmp_path / "wh" / "charge_lines.parquet")
    monkeypatch.setattr(mp, "SCHEMA_CACHE_DIR", tmp_path / "schema_cache")
    for name in ("llm_model", "llm_fallback_model", "deepseek_api_key", "openai_api_key"):
        monkeypatch.setattr(settings, name, "")
    monkeypatch.setattr(settings, "deepseek_base_url", "https://api.deepseek.com")
    yield


def _failing():
    def boom(messages, info):
        raise RuntimeError("provider down")
    return FunctionModel(boom)


def test_no_keys_means_offline_and_no_calls():
    assert schema_mapper.configured_models() == []
    assert schema_mapper.propose_mapping_with_llm(["a"], []) is None


def test_model_without_its_key_is_not_used(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "deepseek:deepseek-flash")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")  # OpenAI key only
    assert schema_mapper.configured_models() == []


def test_primary_and_backup_are_ordered(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "deepseek:deepseek-flash")
    monkeypatch.setattr(settings, "llm_fallback_model", "openai:gpt-6-luna")
    monkeypatch.setattr(settings, "deepseek_api_key", "ds-test")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    assert schema_mapper.configured_models() == ["deepseek:deepseek-flash", "openai:gpt-6-luna"]


def test_provider_objects_are_built_with_the_right_models(monkeypatch):
    monkeypatch.setattr(settings, "deepseek_api_key", "ds-test")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    ds = schema_mapper.build_model("deepseek:deepseek-flash")
    oa = schema_mapper.build_model("openai:gpt-6-luna")
    assert isinstance(ds, DeepSeekChatModel) and ds.model_name == "deepseek-flash"
    assert isinstance(oa, OpenAIChatModel) and oa.model_name == "gpt-6-luna"


def test_unknown_provider_is_refused():
    with pytest.raises(ValueError, match="unsupported model provider"):
        schema_mapper.build_model("anthropic:claude")


def test_backup_answers_when_primary_fails(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "deepseek:deepseek-flash")
    monkeypatch.setattr(settings, "llm_fallback_model", "openai:gpt-6-luna")
    monkeypatch.setattr(settings, "deepseek_api_key", "ds-test")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    built = {"deepseek:deepseek-flash": _failing(), "openai:gpt-6-luna": TestModel(custom_output_args=GOOD)}
    monkeypatch.setattr(schema_mapper, "build_model", lambda spec: built[spec])
    out = schema_mapper.propose_mapping_with_llm(["Doc Ref"], [])
    assert out["invoice_number"] == "Doc Ref"


def test_all_models_failing_raises_and_pipeline_holds_the_file(monkeypatch):
    monkeypatch.setattr(settings, "llm_model", "deepseek:deepseek-flash")
    monkeypatch.setattr(settings, "llm_fallback_model", "openai:gpt-6-luna")
    monkeypatch.setattr(settings, "deepseek_api_key", "ds-test")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    monkeypatch.setattr(schema_mapper, "build_model", lambda spec: _failing())
    with pytest.raises(schema_mapper.MapperUnavailable) as exc:
        schema_mapper.propose_mapping_with_llm(["Doc Ref"], [])
    assert "deepseek:deepseek-flash" in str(exc.value) and "openai:gpt-6-luna" in str(exc.value)
    result, lines = ingest_file("unknown.csv", UNKNOWN_CSV)
    assert result.status == "needs_mapping"
    assert lines == []


def test_error_text_never_contains_a_key(monkeypatch):
    secret = "sk-SECRET-VALUE-123"
    monkeypatch.setattr(settings, "llm_model", "openai:gpt-6-luna")
    monkeypatch.setattr(settings, "openai_api_key", secret)
    monkeypatch.setattr(schema_mapper, "build_model", lambda spec: _failing())
    with pytest.raises(schema_mapper.MapperUnavailable) as exc:
        schema_mapper.propose_mapping_with_llm(["Doc Ref"], [])
    assert secret not in str(exc.value)


def test_sample_env_lists_required_variables_and_no_secrets():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    required = ["LLM_MODEL", "LLM_FALLBACK_MODEL", "DEEPSEEK_API_KEY", "DEEPSEEK_BASE_URL",
                "OPENAI_API_KEY", "OPENAI_BASE_URL", "TENANT_API_KEYS", "LOCAL_DATA_KEY", "VERIFIED_CREDIT_FEE_BPS"]
    for name in required:
        assert f"\n{name}=" in text or text.startswith(f"{name}="), name
    for line in text.splitlines():
        if line.split("=", 1)[0] in {"DEEPSEEK_API_KEY", "OPENAI_API_KEY", "LOCAL_DATA_KEY", "TENANT_API_KEYS"}:
            assert line.split("=", 1)[1].strip() == "", line
    assert "LLM_MODEL=deepseek:deepseek-flash" in text
    assert "LLM_FALLBACK_MODEL=openai:gpt-6-luna" in text
