"use client";

import { useState } from "react";
import { Check, Copy, AlertTriangle, ShieldAlert, ArrowRight } from "lucide-react";
import type { AuditDiscrepancy } from "@/lib/types";
import { calcRoundedCubic, formatCentsUSD, formatDims } from "@/lib/format";

interface Props {
  item: AuditDiscrepancy;
  isApproved: boolean;
  onToggleApprove: (id: string) => void;
}

export function SplitScreenForensicCard({ item, isApproved, onToggleApprove }: Props) {
  const [copied, setCopied] = useState(false);

  const wmsCubic = calcRoundedCubic(item.wms_truth.dims_in);
  const scanCubic = calcRoundedCubic(item.carrier_record.scanned_dims_in);
  const isHeldForPackaging = item.routing === "packaging_lab";

  const copyNarrative = () => {
    navigator.clipboard.writeText(item.drafted_dispute_narrative);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <section className="bg-white border border-[#C5C2B8] rounded-[12px] overflow-hidden">
      {/* Top Bar */}
      <div className="px-4 py-3 bg-[#EAE8E1] border-b border-[#C5C2B8] flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="tabular-ledger text-[11.5px] font-semibold px-2 py-0.5 rounded-[3px] bg-[#11161C] text-[#F7F6F2]">
            {item.rule_id}
          </span>
          <h3 className="text-[14.5px] font-semibold text-[#11161C]">{item.rule_name}</h3>
          <span className="tabular-ledger text-[12px] text-[#525860]">
            · {item.tracking_number}
          </span>
        </div>

        <div className="flex items-center gap-2.5">
          {isHeldForPackaging ? (
            <span className="tabular-ledger text-[11.5px] font-semibold px-2.5 py-1 rounded-[3px] bg-[#FEF3C7] text-[#9A4406] border border-[#FCD34D] flex items-center gap-1.5">
              <ShieldAlert size={13} strokeWidth={1.75} />
              ACCOUNT GUARD: DO NOT FILE · FIX BOX
            </span>
          ) : (
            <button
              onClick={() => onToggleApprove(item.id)}
              className={`px-3.5 py-1.5 rounded-[4px] text-[13px] font-medium transition-colors cursor-pointer flex items-center gap-1.5 ${
                isApproved
                  ? "bg-[#136C34] text-white"
                  : "bg-[#0B4F3F] hover:bg-[#083B2F] text-white"
              }`}
            >
              <Check size={14} strokeWidth={2} />
              {isApproved
                ? `Queued for Batch (${formatCentsUSD(item.variance_cents)})`
                : `Approve Claim (${formatCentsUSD(item.variance_cents)})`}
            </button>
          )}
        </div>
      </div>

      {/* Split-Screen Comparison Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 divide-y lg:divide-y-0 lg:divide-x divide-[#C5C2B8]">
        {/* LEFT PANE: Physical Ground Truth */}
        <div className="p-4 bg-white">
          <div className="flex items-center justify-between mb-3">
            <span className="tabular-ledger text-[11px] font-semibold uppercase tracking-[0.06em] text-[#0B4F3F]">
              Left Pane · Physical Ground Truth (Shopify + WMS)
            </span>
            <span className="tabular-ledger text-[11px] px-2 py-0.5 rounded-[3px] bg-[#DCFCE7] text-[#136C34] font-semibold">
              EXPECTED: {formatCentsUSD(item.carrier_record.expected_cents)}
            </span>
          </div>

          <dl className="grid grid-cols-2 gap-y-2.5 gap-x-4 text-[13px]">
            <div>
              <dt className="text-[11px] text-[#525860]">OMS Order &amp; Status</dt>
              <dd className="tabular-ledger font-semibold text-[#11161C]">
                {item.wms_truth.oms_order_id}{" "}
                <span
                  className={`uppercase text-[10.5px] px-1.5 py-0.5 rounded-[2px] ml-1 ${
                    item.wms_truth.oms_status === "cancelled"
                      ? "bg-[#FEE2E2] text-[#C9331A]"
                      : "bg-[#EAE8E1] text-[#11161C]"
                  }`}
                >
                  {item.wms_truth.oms_status}
                </span>
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-[#525860]">SKU &amp; Certified Carton</dt>
              <dd className="tabular-ledger font-semibold text-[#11161C]">
                {item.wms_truth.sku_code} · {item.wms_truth.carton_code}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-[#525860]">WMS Packed Dims &amp; Volume</dt>
              <dd className="tabular-ledger text-[#11161C]">
                {formatDims(item.wms_truth.dims_in)}{" "}
                <span className="text-[#525860]">({wmsCubic?.toLocaleString()} cu in)</span>
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-[#525860]">NTEP Certified Scale Weight</dt>
              <dd className="tabular-ledger text-[#11161C]">
                {item.wms_truth.ntep_weight_lb.toFixed(1)} lb
              </dd>
            </div>
            <div className="col-span-2">
              <dt className="text-[11px] text-[#525860]">Shipped Address &amp; CASS / RDI Verification</dt>
              <dd className="tabular-ledger text-[12.5px] text-[#11161C]">
                {item.wms_truth.shipped_address}{" "}
                <span className="text-[#0B4F3F] font-semibold">
                  [{item.wms_truth.cass_dpv_deliverable ? "CASS DPV VALID" : "UNVERIFIED"} ·{" "}
                  {item.wms_truth.rdi_classification.toUpperCase()}]
                </span>
              </dd>
            </div>
            <div className="col-span-2 pt-1.5 border-t border-[#EAE8E1]">
              <span className="tabular-ledger text-[11.5px] text-[#525860]">
                90-Day SKU Scan Consistency:{" "}
                <strong className="text-[#11161C]">
                  {item.wms_truth.prior_90d_matching_scans} / {item.wms_truth.prior_90d_total_scans}
                </strong>{" "}
                prior carrier hub scans matched certified carton spec (
                {item.wms_truth.prior_90d_total_scans > 0
                  ? (
                      (item.wms_truth.prior_90d_matching_scans / item.wms_truth.prior_90d_total_scans) *
                      100
                    ).toFixed(1)
                  : "0.0"}
                %).
              </span>
            </div>
          </dl>
        </div>

        {/* RIGHT PANE: Carrier Lagged Billing Adjustment */}
        <div
          className={`p-4 ${
            isHeldForPackaging ? "bg-[#FFFBEB]" : "bg-[#FFF8F6]"
          }`}
        >
          <div className="flex items-center justify-between mb-3">
            <span
              className={`tabular-ledger text-[11px] font-semibold uppercase tracking-[0.06em] ${
                isHeldForPackaging ? "text-[#9A4406]" : "text-[#C9331A]"
              }`}
            >
              Right Pane · {item.carrier_record.vendor} Invoice Adjustment
            </span>
            <span className="tabular-ledger text-[11px] px-2 py-0.5 rounded-[3px] bg-[#C9331A] text-white font-semibold">
              BILLED: {formatCentsUSD(item.carrier_record.billed_cents)} (
              {formatCentsUSD(item.variance_cents, true)})
            </span>
          </div>

          <dl className="grid grid-cols-2 gap-y-2.5 gap-x-4 text-[13px]">
            <div>
              <dt className="text-[11px] text-[#525860]">Invoice # &amp; Date</dt>
              <dd className="tabular-ledger font-semibold text-[#11161C]">
                {item.carrier_record.invoice_number} ({item.carrier_record.invoice_date})
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-[#525860]">Dispute Window Remaining</dt>
              <dd
                className={`tabular-ledger font-semibold ${
                  item.carrier_record.days_until_dispute_cutoff <= 7
                    ? "text-[#C9331A]"
                    : "text-[#11161C]"
                }`}
              >
                {item.carrier_record.days_until_dispute_cutoff} days left · Zone{" "}
                {item.carrier_record.zone}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-[#525860]">Hub Laser Scan &amp; Rounded Vol</dt>
              <dd className="tabular-ledger font-semibold text-[#C9331A]">
                {formatDims(item.carrier_record.scanned_dims_in)}
                {scanCubic ? ` (${scanCubic.toLocaleString()} cu in)` : ""}
              </dd>
            </div>
            <div>
              <dt className="text-[11px] text-[#525860]">Billed Weight &amp; Hub</dt>
              <dd className="tabular-ledger font-semibold text-[#11161C]">
                {item.carrier_record.billed_weight_lb} lb · {item.carrier_record.hub_location}
              </dd>
            </div>
            <div className="col-span-2">
              <dt className="text-[11px] text-[#525860]">Forensic Diagnosis</dt>
              <dd className="text-[12.5px] text-[#11161C] leading-snug mt-0.5">
                {item.diagnosis_summary}
              </dd>
            </div>
          </dl>
        </div>
      </div>

      {/* Bottom Bar: Either Tariff-Cited Dispute Packet OR Prescriptive Packaging Fix */}
      <div className="p-4 bg-[#F7F6F2] border-t border-[#C5C2B8]">
        {isHeldForPackaging && item.prevention_recommendation ? (
          <div className="flex items-start gap-3">
            <AlertTriangle size={18} strokeWidth={1.75} className="text-[#9A4406] shrink-0 mt-0.5" />
            <div>
              <div className="tabular-ledger text-[11px] font-semibold uppercase text-[#9A4406]">
                Prescriptive Packaging Lab Action (Saves $3,157 / Month)
              </div>
              <p className="text-[13px] text-[#11161C] mt-0.5">
                {item.prevention_recommendation}
              </p>
            </div>
          </div>
        ) : (
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <span className="tabular-ledger text-[11px] font-semibold text-[#2C4257]">
                PORTAL-READY TARIFF CLAIM · {item.tariff_citation}
              </span>
              <button
                onClick={copyNarrative}
                className="tabular-ledger text-[11.5px] px-2.5 py-1 rounded-[4px] bg-white border border-[#11161C] text-[#11161C] hover:bg-[#EAE8E1] flex items-center gap-1.5 cursor-pointer"
              >
                {copied ? <Check size={12} strokeWidth={2} /> : <Copy size={12} strokeWidth={1.75} />}
                {copied ? "Copied Claim" : "Copy Claim Text"}
              </button>
            </div>
            <div className="tabular-ledger text-[12px] bg-white border border-[#C5C2B8] rounded-[4px] p-2.5 text-[#11161C] leading-relaxed">
              {item.drafted_dispute_narrative}
            </div>
            {item.prevention_recommendation && (
              <div className="mt-2 flex items-center gap-1.5 text-[12px] text-[#0B4F3F] font-medium">
                <ArrowRight size={13} strokeWidth={1.75} />
                <span>Closed-Loop Prevention: {item.prevention_recommendation}</span>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
