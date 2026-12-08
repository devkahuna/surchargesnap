"""Invoice invariant checks and the 180-day tracking stitcher."""
from __future__ import annotations

from collections import defaultdict

from app.ingest.schemas import ChargeLine, InvoiceCheck, Shipment

WINDOW_DAYS = 180
LAG_DAYS = 14


def check_invoices(lines: list[ChargeLine], summaries: dict[str, int]) -> list[InvoiceCheck]:
    """Cent-exact header invariant: sum(line amounts) must equal the invoice summary total."""
    computed: dict[str, int] = defaultdict(int)
    for line in lines:
        computed[line.invoice_number] += line.amount_cents
    checks: list[InvoiceCheck] = []
    for invoice in sorted(computed):
        total = computed[invoice]
        if invoice not in summaries:
            checks.append(InvoiceCheck(invoice_number=invoice, computed_cents=total, status="no_summary"))
            continue
        expected = summaries[invoice]
        delta = total - expected
        checks.append(
            InvoiceCheck(
                invoice_number=invoice,
                computed_cents=total,
                expected_cents=expected,
                delta_cents=delta,
                status="verified" if delta == 0 else "mismatch",
            )
        )
    return checks


def stitch(lines: list[ChargeLine]) -> list[Shipment]:
    """Group every charge by tracking number, flagging lagged surcharges and the 180-day window."""
    groups: dict[str, list[ChargeLine]] = defaultdict(list)
    for line in lines:
        if line.tracking_number:
            groups[line.tracking_number].append(line)

    shipments: list[Shipment] = []
    for tracking, items in sorted(groups.items()):
        dates = [i.invoice_date for i in items if i.invoice_date is not None]
        first = min(dates) if dates else None
        last = max(dates) if dates else None
        lagged = bool(first) and any((d - first).days >= LAG_DAYS for d in dates)
        within = bool(first and last) and (last - first).days <= WINDOW_DAYS
        shipments.append(
            Shipment(
                tracking_number=tracking,
                invoice_numbers=sorted({i.invoice_number for i in items}),
                line_count=len(items),
                total_cents=sum(i.amount_cents for i in items),
                first_invoice_date=first,
                last_invoice_date=last,
                lagged=lagged,
                within_180_day_window=within if first and last else True,
            )
        )
    return shipments
