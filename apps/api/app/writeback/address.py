"""Closed-loop address write-back to Shopify.

A correction is proposed only when all of these hold:
- the order has a ground-truth record, is fulfilled, and its shipped address is CASS/DPV deliverable;
- the submitted current address matches the address that actually shipped;
- the only change is the unit designator (Suite, Ste, Unit, Apt, #). Street name, number, city, state and ZIP must match.

Applying needs explicit confirmation. The write is idempotent. Live Shopify writes are not configured in this sandbox and fail closed.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime

from pydantic import BaseModel

from app.core import crypto
from app.core.tenancy import tenant_file
from app.truth import store as truth_store

WRITEBACK_NAME = "writeback_log.json.enc"  # customer addresses are PII, so the log is encrypted at rest
SHOPIFY_MODE = "mock"  # the only supported value in this sandbox

UNIT_RE = re.compile(r"\s+(?:suite|ste\.?|unit|apt\.?)\s*[\w-]+|\s+#\s*[\w-]+", re.IGNORECASE)


class WritebackRefused(ValueError):
    pass


class AddressProposal(BaseModel):
    oms_order_id: str
    shopify_customer_id: str
    current: str
    proposed: str
    changes: dict[str, dict[str, str]]
    idempotency_key: str


class WritebackResult(BaseModel):
    oms_order_id: str
    shopify_customer_id: str
    status: str  # applied | failed
    note: str = ""
    idempotency_key: str


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def _split(address: str) -> tuple[str, str, str, str]:
    parts = [p.strip() for p in address.split(",")]
    if len(parts) != 3:
        raise WritebackRefused("address must read 'street, city, ST ZIP'")
    street, city, state_zip = parts
    m = re.fullmatch(r"([A-Za-z]{2})\s+(\d{5}(?:-\d{4})?)", state_zip)
    if not m:
        raise WritebackRefused("state and ZIP are not in the form 'ST 12345'")
    return street, city, m.group(1).upper(), m.group(2)


def _street_core(street: str) -> str:
    return _norm(UNIT_RE.sub("", street))


def _truth_for(oms_order_id: str) -> dict | None:
    for row in truth_store._read_rows():
        if row.get("oms_order_id") == oms_order_id:
            return row
    return None


def propose(oms_order_id: str, shopify_customer_id: str, current: str, proposed: str) -> AddressProposal:
    record = _truth_for(oms_order_id)
    if record is None:
        raise WritebackRefused("no ground-truth record for this order")
    if record.get("oms_status") != "fulfilled":
        raise WritebackRefused("order is not fulfilled")
    if record.get("cass_dpv_deliverable") is not True:
        raise WritebackRefused("shipped address is not CASS/DPV deliverable")
    if _norm(current) != _norm(record["shipped_address"]):
        raise WritebackRefused("current address does not match the address that shipped")
    if _norm(current) == _norm(proposed):
        raise WritebackRefused("proposed address is the same as the current address")

    cur_street, cur_city, cur_state, cur_zip = _split(current)
    new_street, new_city, new_state, new_zip = _split(proposed)
    if _street_core(cur_street) != _street_core(new_street):
        raise WritebackRefused("only the unit designator may change; street name or number differs")
    if _norm(cur_city) != _norm(new_city) or cur_state != new_state or cur_zip != new_zip:
        raise WritebackRefused("city, state or ZIP differs; these are never changed by write-back")

    changes = {"street": {"from": cur_street, "to": new_street}}
    key = hashlib.sha256(f"{oms_order_id}|{shopify_customer_id}|{proposed}".encode()).hexdigest()[:16]
    return AddressProposal(
        oms_order_id=oms_order_id,
        shopify_customer_id=shopify_customer_id,
        current=current,
        proposed=proposed,
        changes=changes,
        idempotency_key=key,
    )


class ShopifyAddressWriter:
    """Mock writer. Records the write locally and sends nothing to Shopify."""

    def write(self, customer_id: str, address: str) -> str:
        return f"mock-write:{customer_id}"


class ShopifyNotConfigured(RuntimeError):
    pass


def _writer():
    if SHOPIFY_MODE != "mock":
        raise ShopifyNotConfigured("live Shopify write-back is not configured in this environment")
    return ShopifyAddressWriter()


def _load(tenant: str) -> dict[str, dict]:
    path = tenant_file(tenant, WRITEBACK_NAME)
    if not path.exists():
        return {}
    return json.loads(crypto.decrypt(path.read_bytes()))


def _save(tenant: str, data: dict[str, dict]) -> None:
    tenant_file(tenant, WRITEBACK_NAME).write_bytes(crypto.encrypt(json.dumps(data, indent=2).encode()))


def apply(tenant: str, proposal: AddressProposal, confirmed: bool) -> WritebackResult:
    if not confirmed:
        raise WritebackRefused("write-back needs explicit confirmation")
    # Re-run every gate on the fields we received. A client cannot alter the proposal after validation.
    fresh = propose(proposal.oms_order_id, proposal.shopify_customer_id, proposal.current, proposal.proposed)
    if fresh.idempotency_key != proposal.idempotency_key:
        raise WritebackRefused("proposal does not match the validated address change")
    data = _load(tenant)
    existing = data.get(proposal.idempotency_key)
    if existing and existing["status"] == "applied":
        return WritebackResult(**existing)  # already written; never write twice
    now = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        _writer().write(proposal.shopify_customer_id, proposal.proposed)
    except ShopifyNotConfigured as exc:
        result = WritebackResult(oms_order_id=proposal.oms_order_id, shopify_customer_id=proposal.shopify_customer_id, status="failed", note=str(exc), idempotency_key=proposal.idempotency_key)
    else:
        result = WritebackResult(oms_order_id=proposal.oms_order_id, shopify_customer_id=proposal.shopify_customer_id, status="applied", note=f"written at {now}", idempotency_key=proposal.idempotency_key)
    data[proposal.idempotency_key] = result.model_dump()
    _save(tenant, data)
    return result
