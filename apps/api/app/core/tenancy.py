"""Tenant resolution and per-tenant storage paths.

Production requires a tenant key on every request. Without configured keys, production fails closed (503).
The dev tenant is used only outside production, and only when no keys are configured.
"""
from __future__ import annotations

import hmac
import re
from pathlib import Path

from fastapi import Header, HTTPException

from app.core.config import settings

TENANT_ROOT = Path(__file__).resolve().parents[4] / "data" / "warehouse" / "tenants"
DEV_TENANT = "dev-tenant"
_TENANT_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


def validate_tenant_id(tenant: str) -> str:
    if not _TENANT_ID.match(tenant):
        raise ValueError("tenant id must be lowercase letters, digits and hyphens")
    return tenant


def tenant_dir(tenant: str) -> Path:
    return TENANT_ROOT / validate_tenant_id(tenant)


def tenant_file(tenant: str, name: str) -> Path:
    path = tenant_dir(tenant) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _parse_keys(raw: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        key, _, tenant = item.partition(":")
        if not key or not tenant:
            raise ValueError("TENANT_API_KEYS entries must look like key:tenant")
        pairs.append((key, validate_tenant_id(tenant.strip())))
    return pairs


def current_tenant(x_tenant_key: str | None = Header(default=None, alias="X-Tenant-Key")) -> str:
    pairs = _parse_keys(settings.tenant_api_keys)
    if pairs:
        if not x_tenant_key:
            raise HTTPException(status_code=401, detail="missing X-Tenant-Key")
        matched = None
        for key, tenant in pairs:  # compare every key, so timing does not reveal which one matched
            if hmac.compare_digest(key, x_tenant_key):
                matched = tenant
        if matched is None:
            raise HTTPException(status_code=401, detail="unknown X-Tenant-Key")
        return matched
    if settings.app_env == "production":
        raise HTTPException(status_code=503, detail="tenant keys are not configured")
    return DEV_TENANT
