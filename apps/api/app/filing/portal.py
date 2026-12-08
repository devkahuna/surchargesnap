"""Portal adapters. Only mock adapters exist in this sandbox.

The live UPS and FedEx billing portals need merchant credentials, which are not available here, and an
unattended filer must not run against a carrier portal without a human-approved, configured account.
A live adapter must be added deliberately and only behind PORTAL_MODE=live.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

PORTAL_MODE = "mock"  # the only supported value in this sandbox


class PortalNotConfigured(RuntimeError):
    pass


@dataclass(frozen=True)
class FilingRequest:
    claim_id: str
    carrier: str
    reference: str        # tracking or invoice number, for the portal form
    amount_cents: int     # integer cents, the disputed variance
    idempotency_key: str


class MockPortal:
    """Deterministic fake portal. Same request in, same confirmation out, so retries never double-file."""

    def __init__(self, carrier: str) -> None:
        self.carrier = carrier

    def submit(self, req: FilingRequest) -> str:
        digest = hashlib.sha256(req.idempotency_key.encode()).hexdigest()[:10].upper()
        return f"MOCK-{self.carrier.upper()}-{digest}"


def adapter_for(carrier: str) -> MockPortal:
    if PORTAL_MODE != "mock":
        raise PortalNotConfigured("live carrier portals are not configured in this environment")
    if carrier not in {"UPS", "FedEx"}:
        raise PortalNotConfigured(f"no portal adapter for {carrier}; file this one manually")
    return MockPortal(carrier)
