"""Executive audit PDF (WeasyPrint). Brand palette from the landing page; no emoji; amounts from integer cents."""
from __future__ import annotations

from datetime import date
from html import escape

from weasyprint import HTML

from app.reports.evidence import evidence_text
from app.reports.money_format import cents_to_usd
from app.reports.selection import OutboundScope
from app.schemas.audit import AuditDiscrepancy

EXPIRY_DAYS = 7

CSS = """
@page {
  size: A4; margin: 16mm 14mm 18mm 14mm;
  @bottom-left { content: "SurchargeSnap executive audit"; font-size: 8pt; color: #525860; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages); font-size: 8pt; color: #525860; }
}
body { font-family: "DejaVu Sans", sans-serif; color: #11161C; font-size: 9.5pt; line-height: 1.4; }
h1 { font-size: 20pt; margin: 0 0 2pt 0; color: #11161C; letter-spacing: -0.3pt; }
h2 { font-size: 12pt; margin: 14pt 0 6pt 0; color: #0B4F3F; border-bottom: 0.8pt solid #C5C2B8; padding-bottom: 3pt; }
.eyebrow { font-size: 7.5pt; text-transform: uppercase; letter-spacing: 1pt; color: #0B4F3F; font-weight: bold; }
.meta { color: #525860; font-size: 8.5pt; margin-bottom: 10pt; }
.kpis { width: 100%; border-collapse: separate; border-spacing: 6pt 0; margin: 0 -6pt; }
.kpi { background: #F7F6F2; border: 0.8pt solid #C5C2B8; border-radius: 4pt; padding: 8pt; vertical-align: top; width: 25%; }
.kpi .label { font-size: 7.5pt; color: #525860; text-transform: uppercase; letter-spacing: 0.5pt; }
.kpi .value { font-size: 15pt; font-weight: bold; margin-top: 3pt; font-variant-numeric: tabular-nums; }
.kpi.hero { background: #0B4F3F; color: #FFFFFF; border-color: #0B4F3F; }
.kpi.hero .label { color: #BFE9DA; }
table { width: 100%; border-collapse: collapse; font-size: 8.5pt; }
th { background: #11161C; color: #F7F6F2; text-align: left; padding: 5pt 5pt; font-weight: bold; }
td { padding: 5pt 5pt; border-bottom: 0.5pt solid #EAE8E1; vertical-align: top; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
td.var { color: #C9331A; font-weight: bold; }
.mono { font-family: "DejaVu Sans Mono", monospace; font-size: 8pt; color: #525860; }
.muted { color: #525860; }
.claim { border: 0.8pt solid #C5C2B8; border-radius: 4pt; padding: 8pt; margin-bottom: 8pt; page-break-inside: avoid; }
.claim .head { font-weight: bold; font-size: 10pt; }
.claim .sub { font-size: 8pt; color: #525860; margin-top: 2pt; }
.claim .body { margin-top: 5pt; }
.note { background: #FFFBEB; border-left: 3pt solid #9A4406; padding: 6pt 8pt; font-size: 8.5pt; margin-top: 6pt; }
.method { font-size: 8pt; color: #525860; margin-top: 12pt; }
"""


def _claim_row(d: AuditDiscrepancy) -> str:
    rec = d.carrier_record
    return (
        "<tr>"
        f"<td><strong>{escape(d.rule_name)}</strong><div class='mono'>{escape(d.rule_id)} · {escape(rec.vendor)}</div></td>"
        f"<td class='mono'>{escape(d.tracking_number)}</td>"
        f"<td class='num'>{cents_to_usd(rec.expected_cents)}</td>"
        f"<td class='num'>{cents_to_usd(rec.billed_cents)}</td>"
        f"<td class='num var'>{cents_to_usd(d.variance_cents, signed=True)}</td>"
        f"<td class='num'>{rec.days_until_dispute_cutoff}</td>"
        "</tr>"
    )


def _claim_block(d: AuditDiscrepancy) -> str:
    text, _source = evidence_text(d)
    wms = d.wms_truth
    rec = d.carrier_record
    return (
        "<div class='claim'>"
        f"<div class='head'>{escape(d.rule_name)} · {cents_to_usd(d.variance_cents, signed=True)}</div>"
        f"<div class='sub mono'>{escape(d.id)} · {escape(rec.vendor)} · {escape(rec.invoice_number)} · {escape(d.tracking_number)}</div>"
        f"<div class='body'><strong>Diagnosis.</strong> {escape(d.diagnosis_summary)}</div>"
        f"<div class='body'><strong>Tariff basis.</strong> {escape(d.tariff_citation)}</div>"
        f"<div class='body'><strong>WMS truth.</strong> Order {escape(wms.oms_order_id)} ({escape(wms.oms_status)}), "
        f"carton {escape(wms.carton_code)}, CASS/DPV deliverable {'yes' if wms.cass_dpv_deliverable else 'no'}, "
        f"RDI {escape(wms.rdi_classification)}, 90-day scan match {wms.prior_90d_matching_scans} of {wms.prior_90d_total_scans}.</div>"
        f"<div class='body'><strong>Dispute narrative.</strong> {escape(text)}</div>"
        "</div>"
    )


def _histogram_tables(histograms: dict) -> str:
    rows = "".join(
        f"<tr><td>{escape(b['bucket'])}</td><td class='num'>{b['claims']}</td>"
        f"<td class='num'>{cents_to_usd(b['cents'])}</td></tr>"
        for b in histograms["variance_by_size"]
    )
    scan = "".join(
        f"<tr><td>{escape(b['bucket'])}</td><td class='num'>{b['claims']}</td></tr>"
        for b in histograms["scan_match_rate"]
    )
    return (
        "<h2>Variance by size</h2>"
        "<table><thead><tr><th>Variance</th><th class='num'>Claims</th><th class='num'>Total</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
        "<h2>90-day scan match rate</h2>"
        "<table><thead><tr><th>Match rate</th><th class='num'>Claims</th></tr></thead>"
        f"<tbody>{scan}</tbody></table>"
        f"<div class='method'>{escape(histograms['window'])}. Counts and totals are computed in DuckDB over the claim set.</div>"
    )


def build_html(scope: OutboundScope, histograms: dict, tenant: str, period: str, generated: date) -> str:
    included = scope.included
    total_cents = sum(d.variance_cents for d in included)
    expiring = [d for d in included if d.carrier_record.days_until_dispute_cutoff <= EXPIRY_DAYS]
    soonest = min((d.carrier_record.days_until_dispute_cutoff for d in expiring), default=None)
    vendors = sorted({d.carrier_record.vendor for d in included})

    rows = "".join(_claim_row(d) for d in included) or (
        "<tr><td colspan='6' class='muted'>No claims are in this pack.</td></tr>"
    )
    blocks = "".join(_claim_block(d) for d in included) or "<p class='muted'>No claims to describe.</p>"
    held_rows = "".join(
        f"<tr><td>{escape(d.id)}</td><td>{escape(d.rule_name)}</td>"
        f"<td class='mono'>{escape(d.tracking_number)}</td><td class='num'>{cents_to_usd(d.variance_cents, signed=True)}</td></tr>"
        for d in scope.held
    )
    held_section = (
        "<h2>Held for box fix, not filed</h2>"
        "<div class='note'>These claims depend on the carton fix, not a carrier error. They are excluded from this pack "
        "and must not be disputed.</div>"
        "<table><thead><tr><th>Claim</th><th>Rule</th><th>Tracking</th><th class='num'>Variance</th></tr></thead>"
        f"<tbody>{held_rows}</tbody></table>"
        if scope.held
        else ""
    )
    unknown = (
        f"<div class='note'>Unknown claim IDs were ignored: {escape(', '.join(scope.unknown_ids))}.</div>"
        if scope.unknown_ids
        else ""
    )
    cutoff_text = (
        f"{len(expiring)} claims worth {cents_to_usd(sum(d.variance_cents for d in expiring))} expire in {soonest} days"
        if expiring
        else "No claims expire within 7 days"
    )

    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="eyebrow">SurchargeSnap · Executive audit</div>
<h1>Carrier and 3PL billing audit</h1>
<div class="meta">{escape(tenant)} · {escape(period)} · Vendors: {escape(', '.join(vendors) or 'none')} · DRAFT for review</div>

<table class="kpis"><tr>
<td class="kpi hero"><div class="label">Recoverable, itemized</div><div class="value">{cents_to_usd(total_cents)}</div></td>
<td class="kpi"><div class="label">Claims in pack</div><div class="value">{len(included)}</div></td>
<td class="kpi"><div class="label">Expiring within 7 days</div><div class="value">{cents_to_usd(sum(d.variance_cents for d in expiring))}</div></td>
<td class="kpi"><div class="label">Held, not filed</div><div class="value">{len(scope.held)}</div></td>
</tr></table>
<div class="note">{escape(cutoff_text)}.</div>

<h2>Claims in this pack</h2>
<table><thead><tr><th>Rule and vendor</th><th>Tracking</th><th class='num'>Expected</th><th class='num'>Billed</th>
<th class='num'>Variance</th><th class='num'>Days left</th></tr></thead><tbody>{rows}</tbody></table>
{unknown}

<h2>Evidence by claim</h2>
{blocks}

{_histogram_tables(histograms)}
{held_section}

<div class="note">Draft for review. Narrative text is drafted from claim records and must be checked against carrier and WMS evidence before any claim is sent.</div>
<div class="method">Method. Every amount is an integer number of cents calculated by the exact-cent engine. The AI writer
drafts narrative text only and performs no arithmetic. Batch-level estimates from the weekly ledger are not part of this pack.</div>
</body></html>"""


def render_pdf(html: str) -> bytes:
    return HTML(string=html).write_pdf()
