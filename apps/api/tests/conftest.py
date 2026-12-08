"""Every test writes tenant data and the dev encryption key into tmp_path, never into the live workspace.

The suite must also stay offline: a developer `.env` with real provider keys must not make the
AI mapper call a live model (that costs money and makes results depend on the machine).
"""
import pytest

from app.core import crypto, tenancy
from app.core.config import settings


@pytest.fixture(autouse=True)
def _isolated_tenancy(tmp_path, monkeypatch):
    monkeypatch.setattr(tenancy, "TENANT_ROOT", tmp_path / "tenants")
    monkeypatch.setattr(crypto, "DEV_KEY_PATH", tmp_path / "dev_data.key")
    monkeypatch.delenv("LOCAL_DATA_KEY", raising=False)
    yield


@pytest.fixture(autouse=True)
def _offline_llm(monkeypatch):
    """Clear the model specs and provider keys, so no test depends on the local .env.

    Tests that exercise routing set these back explicitly with monkeypatch.
    """
    for name in ("llm_model", "llm_fallback_model", "deepseek_api_key", "openai_api_key"):
        monkeypatch.setattr(settings, name, "")
    yield
