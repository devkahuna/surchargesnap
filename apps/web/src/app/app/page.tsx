"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Menu,
  CheckCircle2,
  FileUp,
  Sparkles,
  Terminal,
} from "lucide-react";
import { Sidebar, type ActiveWorkspace } from "@/components/layout/Sidebar";
import { TriageWorkspace, type FilingScope } from "@/components/audit/TriageWorkspace";
import { CubicCliffCalculator } from "@/components/tools/CubicCliffCalculator";
import { IngestPanel, INGEST_CHANGED, type IngestStatus } from "@/components/ingest/IngestPanel";
import type { AuditDiscrepancy, LedgerSummary } from "@/lib/types";
import { formatCentsUSD } from "@/lib/format";

const BUILD_STEPS = [
  {
    step: "Step 01",
    title: "Monorepo Scaffold, Brand Design System & 2026 Decimal Tariff Core",
    status: "COMPLETED",
    detail:
      "FastAPI + Polars + exact-cent Decimal engine (AUD-01..10), Next.js 15 Waybill/Spruce UI, Split-Screen Forensic Proof & Live Cubic Simulator.",
  },
  {
    step: "Step 02",
    title: "Multi-Carrier Ingestion & Self-Healing AI Schema Mapper",
    status: "NEXT UP",
    detail:
      "UPS 250-col CSV, FedEx FBO CSV, EDI 210 & 3PL .xlsx parsers + PydanticAI Schema Mapper caching Polars JSON DSLs + 180-day tracking stitcher.",
  },
  {
    step: "Step 03",
    title: "Shopify & ShipStation Ground Truth Sync + CASS/RDI Classifier",
    status: "PLANNED",
    detail:
      "OAuth connectors (+ CSV drop fallback) pulling WMS carton dims, NTEP scale weights, cancelled orders & USPS CASS/Commercial RDI truth.",
  },
  {
    step: "Step 04",
    title: "WeasyPrint Executive Audit PDF & Dispute XLSX Pack (First Revenue Gate)",
    status: "PLANNED",
    detail:
      "90-day DuckDB SKU scan histograms + AI Tariff Evidence Writer + 1-click PDF/XLSX outbound audit generator to sign Customers #1–#5.",
  },
  {
    step: "Step 05",
    title: "3PL Warehouse Reconciliation & Multimodal PDF Contract Vault",
    status: "PLANNED",
    detail:
      "Vision PDF Contract Compiler with bounding-box split-screen review UI; AUD-07..09 contract tier & 3PL pick/pack/receiving verification.",
  },
  {
    step: "Step 06",
    title: "Autonomous Playwright Portal Filer & Credit Memo Reconciler",
    status: "PLANNED",
    detail:
      "Sandboxed UPS Billing Center & FedEx Billing Online workers with Vision DOM self-healing + closed-loop Credit Memo matching.",
  },
  {
    step: "Step 07",
    title: "Closed-Loop Shopify Address Write-Back & Text-to-DuckDB Copilot",
    status: "PLANNED",
    detail:
      "1-click customer address correction sync to Shopify + streaming SSE natural-language logistics SQL copilot.",
  },
  {
    step: "Step 08",
    title: "PostgreSQL RLS, KMS Vault, Stripe Hybrid Billing & CFO Partner Portal",
    status: "PLANNED",
    detail:
      "Multi-tenant security hardening, automated SaaS + verified-credit metered billing, and multi-brand Fractional CFO console.",
  },
];

export default function HomePage() {
  const [workspace, setWorkspace] = useState<ActiveWorkspace>("triage");
  const [navOpen, setNavOpen] = useState(false);
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("workspace");
    if (requested === "triage" || requested === "cubic_lab" || requested === "ingest" || requested === "roadmap") {
      setWorkspace(requested);
    }
  }, []);
  const [ingest, setIngest] = useState<IngestStatus | null>(null);
  useEffect(() => {
    const load = () =>
      fetch("/api/v1/ingest/status")
        .then((r) => r.json())
        .then((data: IngestStatus) => setIngest(data))
        .catch(() => setIngest(null));
    load();
    window.addEventListener(INGEST_CHANGED, load);
    return () => window.removeEventListener(INGEST_CHANGED, load);
  }, []);
  const ingestLabel = !ingest
    ? "INGEST STATUS UNAVAILABLE"
    : !ingest.has_data
    ? "NO CARRIER FILES INGESTED YET"
    : `${ingest.invoices} INVOICES · ${ingest.charge_lines} LINES STITCHED · ${ingest.verified}/${ingest.invoices} VERIFIED TO THE CENT${
        ingest.mismatched ? ` · ${ingest.mismatched} MISMATCHED` : ""
      }`;
  const ingestCompact = ingest?.has_data
    ? `${ingest.verified}/${ingest.invoices} invoices verified to the cent${
        ingest.mismatched ? ` · ${ingest.mismatched} mismatch` : ""
      }`
    : ingestLabel;
  const ingestTone =
    !ingest || !ingest.has_data
      ? "text-[#525860]"
      : ingest.mismatched > 0
      ? "text-[#9A4406]"
      : ingest.no_summary > 0
      ? "text-[#2C4257]"
      : "text-[#136C34]";
  const [summary, setSummary] = useState<LedgerSummary | null>(null);
  const [items, setItems] = useState<AuditDiscrepancy[]>([]);
  // Checked claims. Held (packaging_lab) claims are never in this map as checked.
  const [approvedIds, setApprovedIds] = useState<Record<string, boolean>>({
    "DSC-2026-0891": true,
    "DSC-2026-0892": true,
    "DSC-2026-0893": true,
    "DSC-2026-0894": true,
    "DSC-2026-0895": true,
  });
  const [banner, setBanner] = useState<{ tone: "ok" | "warn" | "error"; text: string } | null>(null);
  const [filingPending, setFilingPending] = useState(false);
  useEffect(() => {
    Promise.all([
      fetch("/api/v1/audit/summary").then((r) => r.json()),
      fetch("/api/v1/audit/discrepancies").then((r) => r.json()),
    ])
      .then(([sumData, discData]) => {
        setSummary(sumData);
        setItems(discData);
      })
      .catch(() => {});
  }, []);

  const toggleApprove = (id: string) => {
    setApprovedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const showBanner = (tone: "ok" | "warn" | "error", text: string) => {
    setBanner({ tone, text });
    setTimeout(() => setBanner(null), 8000);
  };

  // Confirm queues the checked claims through the filing API. It does not submit to any carrier.
  const handleFile = async (scope: FilingScope) => {
    setFilingPending(true);
    try {
      const res = await fetch("/api/v1/filings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ claim_ids: scope.ids, confirmed: true }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: { queued: { amount_cents: number; status: string }[]; refused: { claim_id: string; reason: string }[] } =
        await res.json();
      const queuedNow = data.queued.filter((f) => f.status === "queued");
      const manual = data.queued.filter((f) => f.status === "needs_manual");
      const queuedCents = queuedNow.reduce((sum, f) => sum + f.amount_cents, 0);
      const parts: string[] = [];
      parts.push(
        queuedNow.length
          ? `Queued ${queuedNow.length} ${queuedNow.length === 1 ? "claim" : "claims"} (${formatCentsUSD(queuedCents)}). Nothing has been sent to a carrier yet.`
          : "No claims were queued."
      );
      if (manual.length) parts.push(`${manual.length} need manual filing (no portal adapter).`);
      if (data.refused.length) parts.push(`${data.refused.length} refused: ${data.refused[0].reason}.`);
      showBanner(data.refused.length || manual.length ? "warn" : "ok", parts.join(" "));
    } catch {
      showBanner("error", "Filing was not queued. The server did not respond. Nothing changed.");
    } finally {
      setFilingPending(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-[#F7F6F2]">
      {navOpen && (
        <div className="fixed inset-0 z-40 bg-[#11161C]/50 lg:hidden" onClick={() => setNavOpen(false)} aria-hidden />
      )}
      <Sidebar
        active={workspace}
        open={navOpen}
        onSelect={(w) => {
          setWorkspace(w);
          setNavOpen(false);
        }}
        readyCount={summary?.auto_dispute_ready_count ?? 118}
      />

      <main className="flex-1 min-w-0 p-4 sm:p-6 lg:p-8 max-w-[1360px]">
        <div className="lg:hidden flex items-center justify-between mb-4">
          <button
            onClick={() => setNavOpen(true)}
            aria-label="Open navigation"
            className="h-10 w-10 rounded-[10px] bg-white border border-[#C5C2B8] flex items-center justify-center text-[#11161C] cursor-pointer"
          >
            <Menu size={18} strokeWidth={1.75} />
          </button>
          <span className="tabular-ledger text-[11px] font-semibold uppercase tracking-[0.08em] text-[#0B4F3F]">
            SurchargeSnap · {workspace === "triage" ? "Triage" : workspace === "cubic_lab" ? "Cubic Lab" : workspace === "ingest" ? "Ingest" : "Roadmap"}
          </span>
        </div>
        {/* Top Workspace Header */}
        <header className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-5 border-b border-[#C5C2B8]">
          <div>
            <div className="tabular-ledger text-[11px] font-semibold uppercase tracking-[0.08em] text-[#525860]">
              {summary?.tenant_name ?? "Hearth & Cast Cookware Co."} ·{" "}
              {summary?.audit_period_label ?? "Week 48 · Nov 2026"} ·{" "}
              <span className={ingestTone}>{workspace === "triage" ? ingestCompact : ingestLabel}</span>
            </div>
            <h1 className="font-display text-[24px] sm:text-[30px] leading-[1.1] font-extrabold tracking-[-0.02em] text-[#11161C] mt-1">
              {workspace === "triage" && "Forensic triage"}
              {workspace === "cubic_lab" && "2026 Cubic Cliff & Packaging Prevention Lab"}
              {workspace === "ingest" && "Polars Multi-Carrier CSV Header Invariant Verifier"}
              {workspace === "roadmap" && "End-to-End Startup & Engineering Build Roadmap"}
            </h1>
          </div>

        </header>

        {banner && (
          <div
            role="status"
            className={`fixed bottom-4 left-4 right-4 sm:left-auto sm:right-6 sm:max-w-md z-50 px-4 py-3 rounded-[6px] shadow-[0_12px_30px_-12px_rgba(17,22,28,0.35)] text-[13px] font-medium flex items-start gap-2 border ${
              banner.tone === "ok"
                ? "bg-[#DCFCE7] border-[#86EFAC] text-[#136C34]"
                : banner.tone === "warn"
                ? "bg-[#FEF3C7] border-[#FCD34D] text-[#7C4A03]"
                : "bg-[#FEF2F2] border-[#FCA5A5] text-[#7F1D1D]"
            }`}
          >
            <CheckCircle2 size={16} strokeWidth={2} className="mt-0.5 shrink-0" />
            <span>{banner.text}</span>
          </div>
        )}

        <div key={workspace} className="ws-enter space-y-5">
        {/* ==================== WORKSPACE 1: FORENSIC TRIAGE ==================== */}
        {workspace === "triage" && (
          <TriageWorkspace
            items={items}
            summary={summary}
            approvedIds={approvedIds}
            onToggleApprove={toggleApprove}
            onFile={handleFile}
            filingPending={filingPending}
          />
        )}

        {/* ==================== WORKSPACE 2: CUBIC CLIFF LAB ==================== */}
        {workspace === "cubic_lab" && <CubicCliffCalculator />}

        {/* ==================== WORKSPACE 3: CSV INVARIANT VERIFIER ==================== */}
        {workspace === "ingest" && <IngestPanel />}

        {workspace === "roadmap" && (
          <div className="space-y-3">
            {BUILD_STEPS.map((s) => (
              <div
                key={s.step}
                className={`bg-white border rounded-[12px] p-4 flex flex-wrap items-start justify-between gap-4 ${
                  s.status === "COMPLETED"
                    ? "border-[#0B4F3F] border-l-[4px]"
                    : s.status === "NEXT UP"
                    ? "border-[#C9331A] border-l-[4px]"
                    : "border-[#C5C2B8]"
                }`}
              >
                <div className="max-w-3xl">
                  <div className="flex items-center gap-2.5">
                    <span className="tabular-ledger text-[11.5px] font-bold px-2 py-0.5 rounded-[3px] bg-[#11161C] text-[#F7F6F2]">
                      {s.step}
                    </span>
                    <h3 className="text-[15px] font-bold text-[#11161C]">{s.title}</h3>
                  </div>
                  <p className="text-[13px] text-[#525860] mt-1.5">{s.detail}</p>
                </div>
                <span
                  className={`tabular-ledger text-[11px] font-semibold px-2.5 py-1 rounded-[3px] ${
                    s.status === "COMPLETED"
                      ? "bg-[#DCFCE7] text-[#136C34]"
                      : s.status === "NEXT UP"
                      ? "bg-[#FEE2E2] text-[#C9331A]"
                      : "bg-[#EAE8E1] text-[#525860]"
                  }`}
                >
                  {s.status}
                </span>
              </div>
            ))}
          </div>
        )}
              </div>
      </main>
    </div>
  );
}
