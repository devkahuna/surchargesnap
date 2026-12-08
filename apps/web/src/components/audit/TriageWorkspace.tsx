"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Clock, ShieldAlert } from "lucide-react";
import type { AuditDiscrepancy, LedgerSummary } from "@/lib/types";
import { formatCentsUSD } from "@/lib/format";
import { SplitScreenForensicCard } from "@/components/audit/SplitScreenForensicCard";

type Filter = "ALL" | "Parcel Audit" | "3PL Reconcile" | "Contract Vault" | "Prevention Lab" | "EXPIRING";

const EXPIRY_DAYS = 7;

const FILTERS: Array<{ id: Filter; label: string }> = [
  { id: "ALL", label: "All" },
  { id: "Parcel Audit", label: "Parcel audit" },
  { id: "3PL Reconcile", label: "3PL reconcile" },
  { id: "Contract Vault", label: "Contract vault" },
  { id: "Prevention Lab", label: "Prevention lab" },
  { id: "EXPIRING", label: `Expiring in ${EXPIRY_DAYS} days` },
];

const isHeld = (d: AuditDiscrepancy) => d.routing === "packaging_lab";
const isExpiring = (d: AuditDiscrepancy) => !isHeld(d) && d.carrier_record.days_until_dispute_cutoff <= EXPIRY_DAYS;

export interface FilingScope {
  count: number;
  cents: number;
  vendors: string[];
  ids: string[];
}

interface Props {
  items: AuditDiscrepancy[];
  summary: LedgerSummary | null;
  approvedIds: Record<string, boolean>;
  onToggleApprove: (id: string) => void;
  onFile: (scope: FilingScope) => void;
  filingPending?: boolean;
}

/**
 * Forensic triage: summary hierarchy, deadline strip, filterable ledger with batch selection,
 * and an explicit filing step whose scope is the set of checked, itemized claims.
 */
export function TriageWorkspace({ items, summary, approvedIds, onToggleApprove, onFile, filingPending = false }: Props) {
  const [filter, setFilter] = useState<Filter>("ALL");
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [confirming, setConfirming] = useState(false);
  const rowRefs = useRef<(HTMLElement | null)[]>([]);

  const itemized = useMemo(() => items.filter((d) => !isHeld(d)), [items]);
  const itemizedCents = useMemo(() => itemized.reduce((sum, d) => sum + d.variance_cents, 0), [itemized]);
  const autoItemized = useMemo(() => itemized.filter((d) => d.routing === "auto_dispute"), [itemized]);
  // Batch-level totals from the summary, minus what is itemized here, give the background portion.
  const backgroundCount = Math.max(0, (summary?.auto_dispute_ready_count ?? 0) - autoItemized.length);
  const backgroundCents = Math.max(
    0,
    (summary?.auto_dispute_ready_cents ?? 0) - autoItemized.reduce((sum, d) => sum + d.variance_cents, 0)
  );

  const expiring = useMemo(() => items.filter(isExpiring), [items]);
  const expiringVendors = useMemo(() => Array.from(new Set(expiring.map((d) => d.carrier_record.vendor))), [expiring]);
  // Carriers that actually appear in this tenant's ledger, rather than a fixed list.
  const carriers = useMemo(() => Array.from(new Set(items.map((d) => d.carrier_record.vendor))), [items]);
  const soonestDays = expiring.length
    ? Math.min(...expiring.map((d) => d.carrier_record.days_until_dispute_cutoff))
    : null;

  const countFor = (f: Filter) =>
    f === "ALL" ? items.length : f === "EXPIRING" ? expiring.length : items.filter((d) => d.pillar === f).length;

  const visible = useMemo(() => {
    if (filter === "ALL") return items;
    if (filter === "EXPIRING") return expiring;
    return items.filter((d) => d.pillar === filter);
  }, [items, expiring, filter]);

  useEffect(() => {
    setSelectedIndex(0);
    setConfirming(false);
  }, [filter]);

  useEffect(() => {
    setSelectedIndex((i) => Math.min(i, Math.max(0, visible.length - 1)));
  }, [visible.length]);

  const select = (idx: number) => {
    setSelectedIndex(idx);
    rowRefs.current[idx]?.scrollIntoView({ block: "nearest" });
  };

  // J / K (and arrows) move the selection, Escape closes the filing review.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = document.activeElement?.tagName;
      if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") return;
      if (e.key === "Escape") {
        setConfirming(false);
        return;
      }
      if (visible.length === 0) return;
      if (e.key === "j" || e.key === "ArrowDown") {
        e.preventDefault();
        select(Math.min(visible.length - 1, selectedIndex + 1));
      } else if (e.key === "k" || e.key === "ArrowUp") {
        e.preventDefault();
        select(Math.max(0, selectedIndex - 1));
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const selected = visible[selectedIndex] ?? visible[0] ?? null;

  // Filing scope: exactly the claims that are checked, itemized, and not held.
  const scope = useMemo(() => {
    const picked = itemized.filter((d) => approvedIds[d.id]);
    return {
      count: picked.length,
      cents: picked.reduce((sum, d) => sum + d.variance_cents, 0),
      vendors: Array.from(new Set(picked.map((d) => d.carrier_record.vendor))),
      ids: picked.map((d) => d.id),
      heldExcluded: items.filter((d) => isHeld(d)).length,
    };
  }, [items, itemized, approvedIds]);

  // Exports carry exactly the checked claims. With none checked the links are disabled, because the
  // API treats a missing ids parameter as "all disputable claims".
  const exportQuery = scope.ids.map((id) => `ids=${encodeURIComponent(id)}`).join("&");

  const deadlineVendor = expiringVendors.length === 1 ? expiringVendors[0] : "carrier";

  return (
    <div className="space-y-4">
      {/* 1 · Summary hierarchy: recoverable is the hero, the rest are supporting figures. */}
      <div className="grid grid-cols-1 lg:grid-cols-[1.5fr_1fr_1fr] gap-3">
        <div className="kpi-lift rounded-[12px] bg-[#0B4F3F] text-white p-5 flex flex-col justify-between min-h-[136px]">
          <div className="tabular-ledger text-[11px] uppercase tracking-[0.08em] font-semibold text-[#BFE9DA]">
            Recoverable pipeline · batch estimate
          </div>
          <div className="tabular-ledger text-[40px] leading-none font-bold mt-3">
            {formatCentsUSD(summary?.recoverable_pipeline_cents ?? 0)}
          </div>
          <div className="text-[12.5px] text-[#D5EEE5] mt-3">
            {itemized.length > 0
              ? `${formatCentsUSD(itemizedCents)} itemized below · ${autoItemized.length} auto-eligible`
              : "No itemized claims yet. Upload carrier files to start an audit."}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 lg:contents">
        <div className="kpi-lift rounded-[12px] bg-white border border-[#E2DFD6] p-4 flex flex-col justify-between">
          <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.06em] font-semibold text-[#525860]">
            Spend audited
          </div>
          <div className="tabular-ledger text-[18px] sm:text-[22px] font-semibold text-[#11161C] mt-2">
            {formatCentsUSD(summary?.total_spend_audited_cents ?? 0)}
          </div>
          <div className="text-[11.5px] sm:text-[12px] text-[#525860] mt-1">
            {summary?.audit_period_label ?? "No audit period yet"}
            {carriers.length > 0 ? ` · ${carriers.join(", ")}` : ""}
          </div>
        </div>

        <div className="kpi-lift rounded-[12px] bg-white border border-[#E2DFD6] p-4 flex flex-col justify-between">
          <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.06em] font-semibold text-[#525860]">
            Prevention estimate · per month
          </div>
          <div className="tabular-ledger text-[18px] sm:text-[22px] font-semibold text-[#11161C] mt-2">
            {formatCentsUSD(summary?.preventable_monthly_bleed_cents ?? 0)}
            <span className="text-[13px] font-normal text-[#525860]">/mo</span>
          </div>
          <div className="text-[11.5px] sm:text-[12px] text-[#525860] mt-1">Modeled from the 2026 cubic-cliff reprice · not measured</div>
        </div>
        </div>
      </div>

      {/* 2 · Deadline, shown once, next to the queue it affects. */}
      {summary && summary.expiring_within_7d_count > 0 && (
        <div className="bg-[#FFFBEB] border border-[#E9C98C] border-l-[4px] border-l-[#9A4406] rounded-[8px] px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-[13.5px] text-[#11161C]">
            <Clock size={16} strokeWidth={1.75} className="text-[#9A4406] shrink-0" aria-hidden />
            <span>
              <strong className="font-semibold">
                {summary.expiring_within_7d_count} {deadlineVendor} adjustments worth{" "}
                {formatCentsUSD(summary.expiring_within_7d_cents)}
              </strong>{" "}
              expire {soonestDays !== null ? `in ${soonestDays} ${soonestDays === 1 ? "day" : "days"}` : `within ${EXPIRY_DAYS} days`}.
            </span>
          </div>
          <button
            onClick={() => setFilter("EXPIRING")}
            className="text-[13px] font-semibold text-[#9A4406] underline underline-offset-4 decoration-[#E9C98C] hover:decoration-[#9A4406] cursor-pointer"
          >
            View expiring
          </button>
        </div>
      )}

      {/* 3 · Queue: filters, ledger, scope, inspector. */}
      <section className="bg-white border border-[#C5C2B8] rounded-[12px] overflow-hidden">
        <div className="px-3 sm:px-4 py-2.5 bg-[#EAE8E1] border-b border-[#C5C2B8] flex flex-wrap items-center justify-between gap-2">
          <div role="group" aria-label="Filter claims" className="flex flex-wrap items-center gap-1.5">
            {FILTERS.map((f) => {
              const on = filter === f.id;
              return (
                <button
                  key={f.id}
                  onClick={() => setFilter(f.id)}
                  aria-pressed={on}
                  className={`px-2.5 py-1 rounded-[4px] text-[12.5px] font-medium transition-colors cursor-pointer ${
                    on
                      ? "bg-[#11161C] text-[#F7F6F2]"
                      : "bg-white text-[#525860] border border-[#C5C2B8] hover:text-[#11161C]"
                  }`}
                >
                  {f.label} <span className="tabular-ledger text-[11px] opacity-70">{countFor(f.id)}</span>
                </button>
              );
            })}
          </div>
          <span className="tabular-ledger text-[11px] text-[#525860] hidden md:inline">
            <kbd className="px-1.5 py-0.5 bg-white border border-[#C5C2B8] rounded-[2px]">J</kbd>{" "}
            <kbd className="px-1.5 py-0.5 bg-white border border-[#C5C2B8] rounded-[2px]">K</kbd> move ·{" "}
            <kbd className="px-1.5 py-0.5 bg-white border border-[#C5C2B8] rounded-[2px]">Enter</kbd> inspect ·{" "}
            <kbd className="px-1.5 py-0.5 bg-white border border-[#C5C2B8] rounded-[2px]">Space</kbd> include
          </span>
        </div>

        {visible.length === 0 && (
          <div className="px-4 py-8 text-center text-[13px] text-[#525860]">No claims match this filter.</div>
        )}

        {/* Desktop ledger: rule first, reference second, amounts right-aligned. */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-[#11161C] text-[#F7F6F2] text-[11.5px] font-semibold">
                <th className="py-2.5 pl-4 pr-2 w-10">
                  <span className="sr-only">Include in filing</span>
                </th>
                <th className="py-2.5 px-3 text-left font-semibold">Rule and reference</th>
                <th className="py-2.5 px-3 text-right font-semibold w-[110px]">Expected</th>
                <th className="py-2.5 px-3 text-right font-semibold w-[110px]">Billed</th>
                <th className="py-2.5 px-3 text-right font-semibold w-[120px]">Variance</th>
                <th className="py-2.5 px-4 text-left font-semibold w-[150px]">Routing</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EAE8E1]">
              {visible.map((row, idx) => {
                const active = idx === selectedIndex;
                const held = isHeld(row);
                const approved = Boolean(approvedIds[row.id]);
                return (
                  <tr
                    key={row.id}
                    ref={(el) => {
                      rowRefs.current[idx] = el;
                    }}
                    tabIndex={0}
                    aria-selected={active}
                    onClick={() => select(idx)}
                    onFocus={() => setSelectedIndex(idx)}
                    onKeyDown={(e) => {
                      if (e.target !== e.currentTarget) return;
                      if (e.key === "Enter") select(idx);
                      if (e.key === " ") {
                        e.preventDefault();
                        if (!held) onToggleApprove(row.id);
                      }
                    }}
                    className={`ledger-row h-[60px] cursor-pointer transition-colors ${
                      active ? "bg-[#EAF3EF] shadow-[inset_3px_0_0_#0B4F3F]" : "bg-white hover:bg-[#F7F6F2]"
                    }`}
                  >
                    <td className="pl-4 pr-2">
                      <input
                        type="checkbox"
                        checked={approved && !held}
                        disabled={held}
                        onClick={(e) => e.stopPropagation()}
                        onChange={() => onToggleApprove(row.id)}
                        aria-label={`Include ${row.rule_name} in filing`}
                        title={held ? "Held for box fix. Not filed." : "Include in filing"}
                        className="h-4 w-4 accent-[#0B4F3F] disabled:opacity-40"
                      />
                    </td>
                    <td className="px-3 min-w-0">
                      <div className="text-[14px] font-semibold text-[#11161C] truncate" title={row.rule_name}>
                        {row.rule_name}
                      </div>
                      <div className="tabular-ledger text-[11.5px] text-[#525860] mt-0.5 truncate" title={`${row.rule_id} · ${row.carrier_record.vendor} · ${row.tracking_number} · ${row.carrier_record.invoice_number}`}>
                        {row.rule_id} · {row.carrier_record.vendor} · {row.tracking_number}
                      </div>
                    </td>
                    <td className="px-3 tabular-ledger text-right text-[13px] text-[#525860]">
                      {formatCentsUSD(row.carrier_record.expected_cents)}
                    </td>
                    <td className="px-3 tabular-ledger text-right text-[13px] text-[#11161C]">
                      {formatCentsUSD(row.carrier_record.billed_cents)}
                    </td>
                    <td className="px-3 tabular-ledger text-right">
                      <span className={`text-[15px] font-bold ${held ? "text-[#9A4406]" : "text-[#C9331A]"}`}>
                        {formatCentsUSD(row.variance_cents, true)}
                      </span>
                    </td>
                    <td className="px-4">
                      <RoutingChip row={row} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Phone ledger: same information, stacked so rule, carrier and variance stay visible. */}
        <ul className="md:hidden divide-y divide-[#EAE8E1]">
          {visible.map((row, idx) => {
            const active = idx === selectedIndex;
            const held = isHeld(row);
            const approved = Boolean(approvedIds[row.id]);
            return (
              <li key={row.id} className={`flex items-start gap-3 px-3 py-3 ${active ? "bg-[#EAF3EF] shadow-[inset_3px_0_0_#0B4F3F]" : "bg-white"}`}>
                <input
                  type="checkbox"
                  checked={approved && !held}
                  disabled={held}
                  onChange={() => onToggleApprove(row.id)}
                  aria-label={`Include ${row.rule_name} in filing`}
                  className="mt-1 h-4 w-4 accent-[#0B4F3F] disabled:opacity-40 shrink-0"
                />
                <button
                  onClick={() => select(idx)}
                  aria-pressed={active}
                  className="ledger-row flex-1 min-w-0 text-left cursor-pointer rounded-[4px]"
                >
                  <div className="flex items-start justify-between gap-3">
                    <span className="text-[14px] font-semibold text-[#11161C] leading-snug">{row.rule_name}</span>
                    <span className={`tabular-ledger text-[15px] font-bold shrink-0 ${held ? "text-[#9A4406]" : "text-[#C9331A]"}`}>
                      {formatCentsUSD(row.variance_cents, true)}
                    </span>
                  </div>
                  <div className="tabular-ledger text-[11.5px] text-[#525860] mt-1 truncate">
                    {row.carrier_record.vendor} · {row.tracking_number}
                  </div>
                  <div className="flex items-center justify-between gap-2 mt-1.5">
                    <span className="tabular-ledger text-[11.5px] text-[#525860]">
                      {formatCentsUSD(row.carrier_record.expected_cents)} expected → {formatCentsUSD(row.carrier_record.billed_cents)} billed
                    </span>
                    <RoutingChip row={row} compact />
                  </div>
                </button>
              </li>
            );
          })}
        </ul>

        {/* Filing scope: always visible, states count and total before anything is sent. */}
        <div className="border-t border-[#C5C2B8] bg-[#F7F6F2] px-4 py-3">
          {!confirming ? (
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <div className="text-[14px] text-[#11161C]">
                  <strong className="font-semibold">Filing {scope.count} itemized {scope.count === 1 ? "claim" : "claims"}</strong>{" "}
                  <span className="tabular-ledger font-semibold">{formatCentsUSD(scope.cents)}</span>
                </div>
                <div className="text-[12px] text-[#525860] mt-0.5">
                  {scope.vendors.length ? scope.vendors.join(" · ") : "No claims checked"}
                  {scope.heldExcluded > 0 && ` · ${scope.heldExcluded} held for box fix, not filed`}
                  {backgroundCount > 0 &&
                    ` · Weekly batch also holds ${backgroundCount} background claims (${formatCentsUSD(backgroundCents)}) that are not itemized here`}
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <ExportLink
                  disabled={scope.count === 0}
                  href={`/api/v1/reports/audit-pack.pdf?${exportQuery}`}
                  label="Executive PDF"
                />
                <ExportLink
                  disabled={scope.count === 0}
                  href={`/api/v1/reports/disputes.xlsx?${exportQuery}`}
                  label="Dispute XLSX"
                />
                <button
                  onClick={() => setConfirming(true)}
                  disabled={scope.count === 0}
                  className="px-4 py-2 rounded-[4px] bg-[#0B4F3F] hover:bg-[#083B2F] disabled:bg-[#C5C2B8] disabled:cursor-not-allowed text-white text-[13px] font-semibold transition-colors cursor-pointer"
                >
                  Review filing
                </button>
              </div>
            </div>
          ) : (
            <div role="alertdialog" aria-labelledby="filing-confirm-title" className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div id="filing-confirm-title" className="text-[14px] font-semibold text-[#11161C]">
                  File {scope.count} {scope.count === 1 ? "claim" : "claims"} for {formatCentsUSD(scope.cents)}?
                </div>
                <div className="text-[12px] text-[#525860] mt-0.5">
                  Queues the checked claims for filing. Nothing is sent to a carrier until a submit step runs. Held and unchecked claims are excluded.
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setConfirming(false)}
                  autoFocus
                  className="px-3.5 py-2 rounded-[4px] bg-white border border-[#11161C] text-[#11161C] text-[13px] font-semibold hover:bg-[#EAE8E1] cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  onClick={() => {
                    onFile({ count: scope.count, cents: scope.cents, vendors: scope.vendors, ids: scope.ids });
                    setConfirming(false);
                  }}
                  disabled={filingPending}
                  className="px-4 py-2 rounded-[4px] bg-[#0B4F3F] hover:bg-[#083B2F] disabled:bg-[#C5C2B8] disabled:cursor-wait text-white text-[13px] font-semibold cursor-pointer"
                >
                  {filingPending ? "Queuing..." : "Confirm filing"}
                </button>
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Inspector for the selected row: full references, evidence, and routing. */}
      {selected && (
        <SplitScreenForensicCard
          item={selected}
          isApproved={Boolean(approvedIds[selected.id])}
          onToggleApprove={onToggleApprove}
        />
      )}
    </div>
  );
}

function ExportLink({ href, label, disabled }: { href: string; label: string; disabled: boolean }) {
  const base = "px-3 py-2 rounded-[4px] border text-[13px] font-semibold";
  if (disabled) {
    return (
      <span aria-disabled="true" className={`${base} border-[#C5C2B8] text-[#8A8F98] bg-white/60 cursor-not-allowed`}>
        {label}
      </span>
    );
  }
  return (
    <a
      href={href}
      download
      className={`${base} border-[#11161C] text-[#11161C] bg-white hover:bg-[#EAE8E1] cursor-pointer`}
    >
      {label}
    </a>
  );
}

function RoutingChip({ row, compact = false }: { row: AuditDiscrepancy; compact?: boolean }) {
  const held = isHeld(row);
  const label = held ? "Held · box fix" : "Ready to file";
  const conf = row.confidence_score.toFixed(2);
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap tabular-ledger text-[11px] font-semibold px-2 py-0.5 rounded-[3px] border ${
        held ? "bg-[#FEF3C7] text-[#9A4406] border-[#FCD34D]" : "bg-[#DCFCE7] text-[#136C34] border-[#86EFAC]"
      } ${compact ? "text-[10.5px]" : ""}`}
      title={held ? "Held for box fix. Not filed." : "Ready to file"}
    >
      {held && <ShieldAlert size={12} strokeWidth={1.75} aria-hidden />}
      {label} · {conf}
    </span>
  );
}
