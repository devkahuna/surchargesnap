"""Outbound scope. Held (packaging_lab) claims can never be filed, even if requested by id."""
from __future__ import annotations

from dataclasses import dataclass

from app.schemas.audit import AuditDiscrepancy

HELD_ROUTING = "packaging_lab"


@dataclass(frozen=True)
class OutboundScope:
    included: list[AuditDiscrepancy]
    held: list[AuditDiscrepancy]
    unknown_ids: list[str]


def select_outbound(items: list[AuditDiscrepancy], ids: list[str] | None = None) -> OutboundScope:
    held = [d for d in items if d.routing == HELD_ROUTING]
    by_id = {d.id: d for d in items}
    if ids is None:
        included = [d for d in items if d.routing != HELD_ROUTING]
        unknown: list[str] = []
    else:
        unknown = [i for i in ids if i not in by_id]
        requested = set(ids)
        # Held claims are dropped here, so a request cannot file them.
        included = [d for d in items if d.id in requested and d.routing != HELD_ROUTING]
    return OutboundScope(included=included, held=held, unknown_ids=unknown)
