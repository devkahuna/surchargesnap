"""Builds the SurchargeSnap investor deck (landscape, 960x540 slides) to PDF with WeasyPrint.
Every number is from the workspace (sample ledger, tests, code) or a cited source. Bracketed items are placeholders."""
from pathlib import Path
from weasyprint import HTML

OUT = Path(__file__).resolve().parent
PDF = OUT / "SurchargeSnap-Investor-Deck-2026.pdf"

CSS = """
@page { size: 960px 540px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Liberation Sans', 'DejaVu Sans', sans-serif; color: #11161C; font-variant-numeric: tabular-nums; }
.slide { width: 960px; height: 540px; position: relative; overflow: hidden; background: #F7F6F2; page-break-after: always; padding: 48px 64px; }
.slide:last-child { page-break-after: auto; }
.dark { background: #11161C; color: #F7F6F2; }
.hdr { display: flex; justify-content: space-between; align-items: center; border-bottom: 1.5px solid #11161C; padding-bottom: 12px; }
.brand { font-weight: 700; font-size: 15px; letter-spacing: .02em; }
.section { font-size: 11px; letter-spacing: .16em; text-transform: uppercase; color: #0B4F3F; font-weight: 700; }
h1.head { font-size: 36px; line-height: 1.12; margin: 26px 0 0; font-weight: 700; letter-spacing: -.01em; max-width: 800px; }
h1.cover { font-size: 78px; line-height: .95; margin: 14px 0 0; font-weight: 700; letter-spacing: -.02em; }
.eyebrow { font-size: 12px; letter-spacing: .18em; text-transform: uppercase; color: #7CE3C6; font-weight: 700; }
.lede { font-size: 17px; line-height: 1.5; color: #525860; margin-top: 16px; max-width: 780px; }
.dark .lede { color: #C9CDD2; }
.stats { display: flex; gap: 28px; margin-top: 26px; border-top: 1.5px solid #11161C; padding-top: 22px; }
.stat { flex: 1; }
.stat .num { font-size: 40px; font-weight: 700; color: #0B4F3F; line-height: 1; }
.stat .num.flag { color: #C9331A; }
.stat .lbl { font-size: 13.5px; color: #525860; margin-top: 8px; line-height: 1.4; }
.foot { position: absolute; left: 64px; right: 64px; bottom: 24px; display: flex; justify-content: space-between; font-size: 11.5px; color: #525860; }
.dark .foot { color: #9AA3AD; }
.foot b { color: #11161C; }
.dark .foot b { color: #F7F6F2; }
.cols { display: flex; gap: 22px; margin-top: 26px; }
.card { flex: 1; background: #FFFFFF; border: 1px solid #C5C2B8; border-radius: 6px; padding: 22px 22px 24px; }
.card .k { font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: #0B4F3F; font-weight: 700; }
.card .t { font-size: 22px; font-weight: 700; margin-top: 10px; line-height: 1.2; }
.card p { font-size: 14px; line-height: 1.5; color: #525860; margin: 12px 0 0; }
.bar { display: flex; height: 62px; margin-top: 12px; border-radius: 4px; overflow: hidden; }
.bar div { display: flex; align-items: center; padding: 0 14px; font-weight: 700; font-size: 16px; color: #fff; white-space: nowrap; }
.legend { font-size: 13px; color: #525860; margin-top: 12px; }
table { width: 100%; border-collapse: collapse; margin-top: 26px; font-size: 14px; }
th { text-align: left; font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: #525860; padding: 10px 12px; border-bottom: 1.5px solid #11161C; }
td { padding: 12px; border-bottom: 1px solid #C5C2B8; vertical-align: top; }
td.me { background: #E4F1EC; font-weight: 700; color: #0B4F3F; }
.tag { display: inline-block; font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; padding: 3px 8px; border-radius: 3px; }
.t-built { background: #0B4F3F; color: #fff; }
.t-mock { background: #EAE8E1; color: #11161C; border: 1px solid #C5C2B8; }
.t-open { background: #FFFFFF; color: #C9331A; border: 1px solid #C9331A; }
.ph { color: #9A4406; font-weight: 700; }
ul.clean { margin: 0; padding: 0; list-style: none; }
ul.clean li { font-size: 15px; line-height: 1.4; padding: 8px 0; border-bottom: 1px solid #C5C2B8; }
ul.clean li .n { color: #0B4F3F; font-weight: 700; display: inline-block; min-width: 42px; }
.phase { flex: 1; border-top: 4px solid #0B4F3F; padding-top: 16px; }
.phase .when { font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: #525860; font-weight: 700; }
.phase .what { font-size: 22px; font-weight: 700; margin-top: 8px; line-height: 1.2; }
.phase p { font-size: 14px; line-height: 1.5; color: #525860; margin-top: 10px; }
.tile { background: #1B2129; border: 1px solid #2B323C; border-radius: 6px; padding: 18px 20px; margin-bottom: 14px; }
.tile .num { font-size: 34px; font-weight: 700; color: #7CE3C6; }
.tile .lbl { font-size: 13px; color: #C9CDD2; margin-top: 4px; }
.mini { font-size: 12.5px; color: #525860; line-height: 1.5; margin-top: 8px; }
.bars-v { display: flex; align-items: flex-end; gap: 18px; height: 250px; margin-top: 26px; border-bottom: 1.5px solid #11161C; }
.bars-v .col { flex: 1; text-align: center; }
.bars-v .fill { background: #0B4F3F; margin: 0 auto; width: 62%; border-radius: 3px 3px 0 0; }
.bars-v .val { font-size: 15px; font-weight: 700; margin-bottom: 6px; }
.bars-v .nm { font-size: 12px; color: #525860; margin-top: 8px; line-height: 1.3; padding-bottom: 4px; }
.tight { margin-top: 18px; }
.tight td { padding: 7px 10px; font-size: 13px; }
.tight th { padding: 7px 10px; }
ul.clean.tightlist li { font-size: 14px; padding: 5px 0; line-height: 1.3; }
.kicker { font-size: 12px; letter-spacing: .14em; text-transform: uppercase; color: #525860; font-weight: 700; }
"""


def page(section, headline, body, foot_left, n):
    return f"""
<section class="slide">
  <div class="hdr"><div class="brand">SurchargeSnap</div><div class="section">{section}</div></div>
  <h1 class="head">{headline}</h1>
  {body}
  <div class="foot"><span>{foot_left}</span><span><b>{n:02d}</b></span></div>
</section>"""


slides = []

# 1. Cover (dark)
slides.append("""
<section class="slide dark">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;">
    <div style="margin-top:120px;width:600px;">
      <div class="eyebrow">Investor deck · Seed · 2026</div>
      <h1 class="cover">SurchargeSnap</h1>
      <div style="font-size:22px;line-height:1.4;margin-top:22px;">Parcel and 3PL invoice audit that wins back overcharges before the dispute window closes.</div>
    </div>
    <div style="width:250px;margin-top:120px;">
      <div class="tile"><div class="num">5 / 5</div><div class="lbl">sample invoices reconciled to the cent</div></div>
      <div class="tile"><div class="num">0</div><div class="lbl">mismatched charges in the sample ledger</div></div>
      <div class="tile"><div class="num">137</div><div class="lbl">automated tests passing</div></div>
    </div>
  </div>
  <div class="foot"><span>Draft for review. Bracketed items need confirmation before the deck is shared.</span><span><b>01</b></span></div>
</section>""")

# 2. Problem
slides.append(page("01 / The problem",
    "Carriers bill more than the contract allows, and most of it goes unchecked.",
    """
  <div class="stats">
    <div class="stat"><div class="num flag">4–18</div><div class="lbl">days left to dispute, across the six claims in our sample ledger</div></div>
    <div class="stat"><div class="num">23.1B</div><div class="lbl">US parcel shipments in 2025, up 3.3% on the year</div></div>
    <div class="stat"><div class="num">7.2%</div><div class="lbl">of parcel revenue now with carriers outside the three national networks, up from 3.4%</div></div>
  </div>
  <div class="card" style="margin-top:24px;">
    <div class="k">A real example from our sample ledger</div>
    <p style="font-size:16px;color:#11161C;margin-top:10px;">A FedEx address correction of $25.50 was billed on a USPS-confirmed address with the same ZIP+4. The only change was “Suite 200” to “#200”.</p>
  </div>""",
    "Sources: Pitney Bowes Parcel Shipping Index, via Dataintelo (2026). SurchargeSnap sample ledger.", 2))

# 3. Solution
slides.append(page("02 / The solution",
    "Reconcile every charge to the cent, then file only the claims that hold up.",
    """
  <div class="cols">
    <div class="card"><div class="k">1 · Ingest</div><div class="t">Every carrier and 3PL file</div><p>UPS and FedEx billing CSVs, EDI 210 and 3PL spreadsheets. Each file layout is mapped once and cached.</p></div>
    <div class="card"><div class="k">2 · Verify</div><div class="t">Against ground truth</div><p>Shopify and ShipStation supply carton dimensions, scale weights, cancelled orders and CASS and RDI address status.</p></div>
    <div class="card"><div class="k">3 · Recover</div><div class="t">Only what holds up</div><p>A triage queue with explicit confirmation. Gates block held claims and closed windows. Credits are matched back to each filing.</p></div>
  </div>
  <div class="lede" style="margin-top:22px;">Money is stored as integer cents, never floats. AI never does arithmetic. Every claim carries the rule that triggered it and the evidence behind it.</div>""",
    "Stack: FastAPI, Parquet and DuckDB, Next.js, WeasyPrint.", 3))

# 4. Proof
slides.append(page("03 / Proof",
    "On our sample ledger, every invoice reconciles to the cent.",
    """
  <div class="stats">
    <div class="stat"><div class="num">5</div><div class="lbl">invoices, all verified</div></div>
    <div class="stat"><div class="num">14</div><div class="lbl">charge lines checked</div></div>
    <div class="stat"><div class="num">8</div><div class="lbl">shipments stitched across files</div></div>
    <div class="stat"><div class="num">0</div><div class="lbl">mismatched charges</div></div>
    <div class="stat"><div class="num">$292.55</div><div class="lbl">total billed in the sample</div></div>
  </div>
  <div class="cols" style="margin-top:22px;">
    <div class="card"><div class="k">Speed</div><div class="t">589 ms</div><p>A 15,000-row UPS file parsed and stitched end to end (synthetic test file).</p></div>
    <div class="card"><div class="k">Triage sample</div><div class="t">5 claims, $116.55</div><p>Itemized and ready to file. Filing runs against a mock portal only, so nothing has reached a carrier.</p></div>
  </div>""",
    "Sample and test data. Not yet verified against a live customer’s carrier invoices.", 4))

# 5. Why now
slides.append(page("04 / Why now",
    "Carrier rules are getting more complex, and missing them costs more each year.",
    """
  <div class="cols" style="margin-top:30px;">
    <div class="card"><div class="k">Volume</div><div class="t">23.1B parcels</div><p>US parcel shipments in 2025, up 3.3%. Every extra shipment is another line that can be wrong.</p></div>
    <div class="card"><div class="k">Carriers</div><div class="t">More carriers, more rules</div><p>Regional and alternative carriers rose from 3.4% to 7.2% of parcel revenue. Each brings its own rates, surcharges and claim windows.</p></div>
    <div class="card"><div class="k">Rules</div><div class="t">Encoded and versioned</div><p>Our rule set encodes the 2026 Additional Handling threshold of 10,368 cu in and is versioned to carrier tariffs.</p></div>
  </div>""",
    "Sources: Pitney Bowes Parcel Shipping Index, via Dataintelo (2026). SurchargeSnap rule set.", 5))

# 6. Revenue model
slides.append(page("05 / Revenue model",
    "We earn on verified credits, not on seats.",
    """
  <div class="lede" style="margin-top:14px;">A fee in basis points on each credit that settles. It is charged once per settled claim, and nothing is charged before a credit lands.</div>
  <div class="kicker" style="margin-top:22px;">Illustrative: one settled claim</div>
  <div class="bar" style="height:46px;margin-top:10px;"><div style="background:#11161C;width:100%;">Credited $5,350</div></div>
  <div class="bar" style="height:42px;margin-top:6px;">
    <div style="background:#0B4F3F;width:10%;justify-content:center;padding:0;font-size:13px;">$535</div>
    <div style="background:#2C4257;width:90%;">Customer keeps $4,815</div>
  </div>
  <div class="legend">Fee shown at a 10% rate for illustration. <span class="ph">[Rate to be set. The product ships with 0, so nothing is metered yet.]</span></div>
  <div class="stats" style="margin-top:12px;">
    <div class="stat"><div class="num">$0</div><div class="lbl">fee before a credit settles</div></div>
    <div class="stat"><div class="num">1×</div><div class="lbl">metering per settled claim</div></div>
    <div class="stat"><div class="num">¢</div><div class="lbl">integer math, half-up rounding</div></div>
  </div>""",
    "Metering runs through a mock Stripe meter. Live billing is not connected.", 6))

# 7. Market
bars = [("Mordor Intelligence", 0.97), ("The Insight Partners", 0.99), ("Valuates / QYResearch", 1.01), ("HTF Market Intelligence", 1.11)]
bar_html = "".join(
    f'<div class="col"><div class="val">${v:.2f}B</div><div class="fill" style="height:{int(v / 1.2 * 200)}px;"></div><div class="nm">{n}</div></div>'
    for n, v in bars)
slides.append(page("06 / Market",
    "A roughly $1B global market, growing 8–14% a year.",
    f"""
  <div style="display:flex;gap:44px;margin-top:26px;">
    <div style="flex:1;">
      <div class="stat" style="border-top:1.5px solid #11161C;padding-top:18px;"><div class="num">$0.97–1.3B</div><div class="lbl">freight audit and payment market, 2025 (range across sources)</div></div>
      <div class="stat" style="border-top:1.5px solid #11161C;padding-top:18px;margin-top:18px;"><div class="num">14.2%</div><div class="lbl">CAGR to $1.89B by 2030 (Mordor). Dataintelo projects 8.0% to $2.6B by 2034.</div></div>
      <div class="stat" style="border-top:1.5px solid #11161C;padding-top:18px;margin-top:18px;"><div class="num" style="font-size:24px;"><span class="ph">[SAM and SOM to be sized]</span></div><div class="lbl">Planned focus: US parcel audit for e-commerce shippers. Not yet sized.</div></div>
    </div>
    <div style="flex:1;">
      <div class="kicker">Narrow 2025 estimates, USD billions</div>
      <div class="bars-v">{bar_html}</div>
    </div>
  </div>""",
    "Sources: Mordor Intelligence; Dataintelo; The Insight Partners; Valuates/QYResearch; HTF Market Intelligence (via Supply Chain Research). Directional.", 7))

# 8. Competition
slides.append(page("07 / Competition",
    "Most audit is manual or sold per engagement. We run it as software.",
    """
  <table>
    <tr><th>Approach</th><th>Exact to the cent</th><th>Ground truth from OMS and WMS</th><th>Safeguards before filing</th><th>Self-serve</th></tr>
    <tr><td>Manual spreadsheet review</td><td>Varies</td><td>No</td><td>Varies</td><td>Yes</td></tr>
    <tr><td>Contingency audit firms</td><td>Yes</td><td>Limited</td><td>Varies</td><td>No</td></tr>
    <tr><td>Parcel audit software</td><td>Varies</td><td>Varies</td><td>Varies</td><td>Yes</td></tr>
    <tr><td class="me">SurchargeSnap</td><td class="me">Yes, integer cents</td><td class="me">Shopify and ShipStation (mock until credentials)</td><td class="me">Held-claim and window gates</td><td class="me">Yes</td></tr>
  </table>""",
    "Categories are generic, not benchmarked against named vendors. [Verify before external use.]", 8))

# 9. Go-to-market
slides.append(page("08 / Go-to-market",
    "Start with merchants who ship UPS and FedEx through a 3PL.",
    """
  <div style="display:flex;gap:26px;margin-top:34px;">
    <div class="phase"><div class="when">Phase 1 · now</div><div class="what">First five merchants</div><p>Shopify merchants shipping UPS and FedEx through a 3PL. Target: five paying customers.</p></div>
    <div class="phase"><div class="when">Phase 2</div><div class="what">3PL partners</div><p>Integrations with ShipBob and similar 3PLs, so one partner brings many merchants.</p></div>
    <div class="phase"><div class="when">Phase 3</div><div class="what">Platform channels</div><p>Shopify and ShipStation distribution once live connections are proven.</p></div>
  </div>
  <div class="mini" style="margin-top:36px;font-size:13.5px;"><span class="ph">[Plan only. Not yet validated with customers. Add pipeline and conversion data when available.]</span></div>""",
    "Plan. Phases are sequential, and each depends on the live connections on the next slide.", 9))

# 10. Product status
slides.append(page("09 / Product status",
    "The core engine is built and tested. Live connections are next.",
    """
  <table class="tight">
    <tr><th style="width:24%">Area</th><th style="width:50%">What exists</th><th>Status</th></tr>
    <tr><td>Ingest and verification</td><td>UPS, FedEx, EDI 210 and 3PL parsers, schema mapping, invoice stitching</td><td><span class="tag t-built">Built</span></td></tr>
    <tr><td>Triage, reports and exports</td><td>Triage queue, executive PDF, dispute XLSX pack, histograms</td><td><span class="tag t-built">Built</span></td></tr>
    <tr><td>3PL and contracts</td><td>AUD-09 reconciliation, contract vault with confirmation gate</td><td><span class="tag t-built">Built</span></td></tr>
    <tr><td>Filing and credits</td><td>Filing queue with gates, credit matching, metering logic</td><td><span class="tag t-mock">Mock portals</span></td></tr>
    <tr><td>Connections</td><td>Shopify and ShipStation OAuth and API paths; address write-back</td><td><span class="tag t-mock">Mock</span></td></tr>
    <tr><td>Security and billing</td><td>Tenant keys, encryption at rest, CFO summary</td><td><span class="tag t-mock">Offline</span></td></tr>
    <tr><td>Still to build</td><td>Live carrier filing, live Shopify write-back, PostgreSQL with RLS, KMS, Stripe</td><td><span class="tag t-open">Not built</span></td></tr>
  </table>""",
    "137 automated tests passing. Built means tested in this environment.", 10))

# 11. Team
slides.append(page("10 / Team",
    "The team behind the build.",
    """
  <div class="cols" style="margin-top:30px;">
    <div class="card"><div class="k">CEO</div><div class="t"><span class="ph">[Name]</span></div><p><span class="ph">[Background to be confirmed: operations, logistics or e-commerce.]</span></p></div>
    <div class="card"><div class="k">CTO</div><div class="t"><span class="ph">[Name]</span></div><p><span class="ph">[Background to be confirmed: data systems and integrations.]</span></p></div>
    <div class="card"><div class="k">Operations</div><div class="t"><span class="ph">[Name]</span></div><p><span class="ph">[Background to be confirmed: carrier billing or audit.]</span></p></div>
  </div>
  <div class="lede" style="margin-top:26px;font-size:15px;"><span class="ph">[Team details were not in the workspace. Add names, roles and track record before sharing.]</span></div>""",
    "", 11))

# 12. Ask
slides.append(page("11 / The ask",
    "Seed round to take the engine from mock to live.",
    """
  <div class="stats" style="margin-top:22px;">
    <div class="stat"><div class="num"><span class="ph">[$ amount]</span></div><div class="lbl">seed round. <span class="ph">[Instrument and valuation to be set.]</span></div></div>
    <div class="stat"><div class="num">5</div><div class="lbl">paying merchants to prove the model</div></div>
    <div class="stat"><div class="num">3</div><div class="lbl">live connections: UPS, FedEx, Shopify</div></div>
  </div>
  <div style="display:flex;gap:44px;margin-top:22px;">
    <div style="flex:1;"><div class="kicker">Use of funds</div>
      <ul class="clean tightlist" style="margin-top:10px;">
        <li><span class="n"><span class="ph">[%]</span></span>Live carrier and OMS integrations</li>
        <li><span class="n"><span class="ph">[%]</span></span>Merchant onboarding and support</li>
        <li><span class="n"><span class="ph">[%]</span></span>Security and compliance (RLS, KMS)</li>
        <li><span class="n"><span class="ph">[%]</span></span>Team</li>
      </ul></div>
    <div style="flex:1;"><div class="kicker">18-month milestones</div>
      <ul class="clean tightlist" style="margin-top:10px;">
        <li><span class="n">01</span>Live UPS, FedEx and Shopify connections</li>
        <li><span class="n">02</span>Five paying merchants, first settled credits metered</li>
        <li><span class="n">03</span>PostgreSQL with row-level security and a KMS-backed vault</li>
      </ul></div>
  </div>""",
    "The raise amount and use-of-funds split are not yet decided.", 12))

# 13. Close (dark)
slides.append("""
<section class="slide dark">
  <div style="margin-top:150px;">
    <div class="eyebrow">Thank you</div>
    <h1 class="cover" style="font-size:72px;">Recover what carriers owe you.</h1>
    <div class="lede" style="color:#C9CDD2;font-size:20px;margin-top:26px;">Every charge reconciled to the cent. Only the claims that hold up get filed.</div>
    <div style="margin-top:44px;font-size:16px;"><span class="ph" style="color:#7CE3C6;">[Contact name]</span> · <span class="ph" style="color:#7CE3C6;">[email]</span></div>
  </div>
  <div class="foot"><span>SurchargeSnap · Draft investor deck · 2026</span><span><b>13</b></span></div>
</section>""")

html = ("<!doctype html><html><head><meta charset='utf-8'><title>SurchargeSnap investor deck 2026</title>"
        f"<style>{CSS}</style></head><body>{''.join(slides)}</body></html>")
HTML(string=html, base_url=str(OUT)).write_pdf(PDF)
print("wrote", PDF)
