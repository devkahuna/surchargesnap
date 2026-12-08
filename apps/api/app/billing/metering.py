"""Verified-credit metering. A fee is recorded once per settled claim, through a mock Stripe meter.

Money is integer cents. The fee is basis points of the settled credit, rounded half up with integer math.
The rate is 0 by default, which means nothing is metered until a rate is set. The real rate is a commercial decision.
"""
from __future__ import annotations

import json

from app.core.config import settings
from app.core.tenancy import tenant_file
from app.filing import queue

USAGE_NAME = "billing_usage.json"


class StripeNotConfigured(RuntimeError):
    pass


def fee_cents(credited_cents: int, bps: int) -> int:
    if credited_cents < 0 or bps < 0:
        raise ValueError("credit and rate must be non-negative integers")
    return (credited_cents * bps + 5000) // 10000


class MockStripeMeter:
    """Records usage locally and sends nothing to Stripe."""

    def record(self, tenant: str, idempotency_key: str, quantity_cents: int) -> str:
        return f"mock-usage:{idempotency_key}"


def _writer():
    if settings.stripe_secret_key:
        raise StripeNotConfigured("live Stripe metering is not wired in this environment")
    return MockStripeMeter()


def _load(tenant: str) -> dict[str, dict]:
    path = tenant_file(tenant, USAGE_NAME)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save(tenant: str, data: dict[str, dict]) -> None:
    tenant_file(tenant, USAGE_NAME).write_text(json.dumps(data, indent=2), encoding="utf-8")


def meter_settled(tenant: str) -> dict:
    bps = settings.verified_credit_fee_bps
    if bps <= 0:
        return {"status": "rate_not_set", "recorded": [], "total_fee_cents": 0}
    usage = _load(tenant)
    recorded: list[dict] = []
    for filing in queue.list_filings(tenant):
        if filing.status != "credited" or filing.credited_cents <= 0:
            continue
        key = f"{tenant}:{filing.claim_id}:{bps}"
        if key in usage:
            continue  # exactly once per settled claim
        fee = fee_cents(filing.credited_cents, bps)
        try:
            ref = _writer().record(tenant, key, filing.credited_cents)
        except StripeNotConfigured as exc:
            return {"status": "failed", "note": str(exc), "recorded": recorded, "total_fee_cents": _total(usage)}
        entry = {"claim_id": filing.claim_id, "credited_cents": filing.credited_cents, "bps": bps, "fee_cents": fee, "reference": ref}
        usage[key] = entry
        recorded.append(entry)
    _save(tenant, usage)
    return {"status": "ok", "recorded": recorded, "total_fee_cents": _total(usage)}


def usage_summary(tenant: str) -> dict:
    usage = _load(tenant)
    return {"rate_bps": settings.verified_credit_fee_bps, "records": len(usage), "total_fee_cents": _total(usage)}


def _total(usage: dict[str, dict]) -> int:
    return sum(int(v["fee_cents"]) for v in usage.values())
