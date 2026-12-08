"""Every test writes tenant data and the dev encryption key into tmp_path, never into the live workspace."""
import pytest

from app.core import crypto, tenancy


@pytest.fixture(autouse=True)
def _isolated_tenancy(tmp_path, monkeypatch):
    monkeypatch.setattr(tenancy, "TENANT_ROOT", tmp_path / "tenants")
    monkeypatch.setattr(crypto, "DEV_KEY_PATH", tmp_path / "dev_data.key")
    monkeypatch.delenv("LOCAL_DATA_KEY", raising=False)
    yield
