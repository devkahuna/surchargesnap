"use client";

import { useEffect, useState } from "react";
import {
  Menu,
  CheckCircle2,
} from "lucide-react";
import { Sidebar, type ActiveWorkspace } from "@/components/layout/Sidebar";
import { TriageWorkspace, type FilingScope } from "@/components/audit/TriageWorkspace";
import { CubicCliffCalculator } from "@/components/tools/CubicCliffCalculator";
import { IngestPanel, INGEST_CHANGED, type IngestStatus } from "@/components/ingest/IngestPanel";
import type { AuditDiscrepancy, LedgerSummary } from "@/lib/types";
import { formatCentsUSD } from "@/lib/format";

export default function HomePage() {
  const [workspace, setWorkspace] = useState<ActiveWorkspace>("triage");
  const [navOpen, setNavOpen] = useState(false);
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("workspace");
    if (requested === "triage" || requested === "cubic_lab" || requested === "ingest") {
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
  // Checked claims. Nothing is pre-checked: filing requires a human to pick each claim.
  // Held (packaging_lab) claims are never in this map as checked.
  const [approvedIds, setApprovedIds] = useState<Record<string, boolean>>({});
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

  const workspaceTitle =
    workspace === "triage"
      ? "Forensic triage"
      : workspace === "cubic_lab"
      ? "2026 Cubic Cliff & Packaging Prevention Lab"
      : "Polars Multi-Carrier CSV Header Invariant Verifier";

  const contextParts = [
    summary?.tenant_name,
    summary?.audit_period_label,
  ].filter(Boolean) as string[];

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
        readyCount={summary?.auto_dispute_ready_count ?? 0}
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
            SurchargeSnap ·{" "}
            {workspace === "triage" ? "Triage" : workspace === "cubic_lab" ? "Cubic Lab" : "Ingest"}
          </span>
        </div>
        {/* Top Workspace Header */}
        <header className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-5 border-b border-[#C5C2B8]">
          <div>
            <div className="tabular-ledger text-[11px] font-semibold uppercase tracking-[0.08em] text-[#525860]">
              {contextParts.length > 0 && <>{contextParts.join(" · ")} · </>}
              <span className={ingestTone}>{workspace === "triage" ? ingestCompact : ingestLabel}</span>
            </div>
            <h1 className="font-display text-[24px] sm:text-[30px] leading-[1.1] font-extrabold tracking-[-0.02em] text-[#11161C] mt-1">
              {workspaceTitle}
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
              </div>
      </main>
    </div>
  );
}
