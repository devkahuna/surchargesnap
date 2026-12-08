"use client";

import { useEffect, useState } from "react";
import { Calculator, AlertCircle, CheckCircle2 } from "lucide-react";
import type { CubicSimulationResponse } from "@/lib/types";
import { formatCentsUSD } from "@/lib/format";

export function CubicCliffCalculator() {
  const [lengthIn, setLengthIn] = useState(28.0);
  const [widthIn, setWidthIn] = useState(20.0);
  const [heightIn, setHeightIn] = useState(18.0);
  const [weightLb, setWeightLb] = useState(30.0);
  const [bulgeIn, setBulgeIn] = useState(0.3);
  const [monthlyVol, setMonthlyVol] = useState(82);
  const [divisor, setDivisor] = useState(139);
  const [carrier, setCarrier] = useState<"UPS" | "FedEx">("UPS");
  const [result, setResult] = useState<CubicSimulationResponse | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/v1/tools/simulate-cubic-cliff", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        length_in: lengthIn,
        width_in: widthIn,
        height_in: heightIn,
        actual_weight_lb: weightLb,
        monthly_volume: monthlyVol,
        dim_divisor: divisor,
        carrier,
        cardboard_bulge_in: bulgeIn,
      }),
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) setResult(data);
      })
      .catch(() => {});
    return () => controller.abort();
  }, [lengthIn, widthIn, heightIn, weightLb, bulgeIn, monthlyVol, divisor, carrier]);

  return (
    <div className="space-y-5">
      <div className="bg-white border border-[#C5C2B8] rounded-[12px] p-5">
        <div className="flex items-center justify-between border-b border-[#EAE8E1] pb-3.5 mb-4">
          <div>
            <span className="tabular-ledger text-[11px] font-semibold uppercase tracking-[0.08em] text-[#0B4F3F]">
              Pillar 04 · Pre-Ship Surcharge Prevention Engine
            </span>
            <h2 className="font-display text-[20px] font-bold text-[#11161C] mt-0.5">
              2026 Fractional-Inch &amp; 10,368 / 17,280 cu in Cliff Simulator
            </h2>
          </div>
          <span className="tabular-ledger text-[11.5px] px-2.5 py-1 rounded-[3px] bg-[#EAE8E1] text-[#11161C] font-semibold flex items-center gap-1.5">
            <Calculator size={14} strokeWidth={1.75} />
            LIVE FASTAPI DECIMAL ENGINE
          </span>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">Box Length (in)</span>
            <input
              type="number"
              step="0.1"
              value={lengthIn}
              onChange={(e) => setLengthIn(Number(e.target.value) || 1)}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            />
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">Box Width (in)</span>
            <input
              type="number"
              step="0.1"
              value={widthIn}
              onChange={(e) => setWidthIn(Number(e.target.value) || 1)}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            />
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">Box Height (in)</span>
            <input
              type="number"
              step="0.1"
              value={heightIn}
              onChange={(e) => setHeightIn(Number(e.target.value) || 1)}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            />
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">Scale Weight (lb)</span>
            <input
              type="number"
              step="0.5"
              value={weightLb}
              onChange={(e) => setWeightLb(Number(e.target.value) || 1)}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            />
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#C9331A]">
              Transit Box Bulge (+{bulgeIn.toFixed(1)}&quot;)
            </span>
            <input
              type="range"
              min="0"
              max="1.5"
              step="0.1"
              value={bulgeIn}
              onChange={(e) => setBulgeIn(Number(e.target.value))}
              className="mt-3 w-full accent-[#0B4F3F]"
            />
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">Monthly Shipments</span>
            <input
              type="number"
              value={monthlyVol}
              onChange={(e) => setMonthlyVol(Math.max(1, Number(e.target.value) || 1))}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            />
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">DIM Divisor</span>
            <select
              value={divisor}
              onChange={(e) => setDivisor(Number(e.target.value))}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            >
              <option value={139}>139 (Published 2026)</option>
              <option value={166}>166 (Negotiated Tier)</option>
              <option value={194}>194 (Enterprise Waiver)</option>
            </select>
          </label>
          <label className="block">
            <span className="text-[12px] font-medium text-[#525860]">Carrier Ruleset</span>
            <select
              value={carrier}
              onChange={(e) => setCarrier(e.target.value as "UPS" | "FedEx")}
              className="tabular-ledger mt-1 w-full px-3 py-2 bg-white border border-[#C5C2B8] rounded-[4px] text-[14px]"
            >
              <option value="UPS">UPS 2026 Tariff</option>
              <option value="FedEx">FedEx 2026 Tariff</option>
            </select>
          </label>
        </div>
      </div>

      {result && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-white border border-[#C5C2B8] rounded-[12px] p-4">
            <div className="tabular-ledger text-[11px] font-semibold uppercase text-[#0B4F3F] mb-2">
              Nominal WMS Carton (Before Transit Bulge)
            </div>
            <div className="tabular-ledger text-[22px] font-bold text-[#11161C]">
              {result.nominal_rounded_dims.join(" × ")} in ·{" "}
              {result.nominal_cubic_in.toLocaleString()} cu in
            </div>
            <div className="tabular-ledger text-[13px] text-[#525860] mt-1">
              Billable Weight: <strong className="text-[#11161C]">{result.nominal_billable_lb} lb</strong> ·{" "}
              {result.nominal_triggers_surcharge ? (
                <span className="text-[#9A4406] font-semibold">Already Above Threshold</span>
              ) : (
                <span className="text-[#136C34] font-semibold">Surcharge-Free (&le;10,368 cu in)</span>
              )}
            </div>
          </div>

          <div
            className={`border rounded-[12px] p-4 ${
              result.per_box_penalty_cents > 0
                ? "bg-[#FFF8F6] border-[#C9331A]"
                : "bg-white border-[#C5C2B8]"
            }`}
          >
            <div className="tabular-ledger text-[11px] font-semibold uppercase text-[#C9331A] mb-2">
              Hub Laser Scan (+{bulgeIn.toFixed(1)}&quot; Bulge + Whole-Inch Ceiling)
            </div>
            <div className="tabular-ledger text-[22px] font-bold text-[#C9331A]">
              {result.bulged_rounded_dims.join(" × ")} in ·{" "}
              {result.bulged_cubic_in.toLocaleString()} cu in
            </div>
            <div className="tabular-ledger text-[13px] text-[#11161C] mt-1">
              Billable Weight: <strong>{result.bulged_billable_lb} lb</strong> · Per-Box Penalty:{" "}
              <strong className="text-[#C9331A]">
                {formatCentsUSD(result.per_box_penalty_cents, true)}
              </strong>
            </div>
          </div>

          <div className="md:col-span-2 bg-[#11161C] text-[#F7F6F2] rounded-[12px] p-5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-start gap-3 max-w-2xl">
              {result.per_box_penalty_cents > 0 ? (
                <AlertCircle size={20} strokeWidth={1.75} className="text-[#FF7A66] shrink-0 mt-0.5" />
              ) : (
                <CheckCircle2 size={20} strokeWidth={1.75} className="text-[#7CE3C6] shrink-0 mt-0.5" />
              )}
              <div>
                <div className="tabular-ledger text-[11px] uppercase tracking-[0.08em] text-[#7CE3C6] font-semibold">
                  Forensic Packaging Prescription
                </div>
                <p className="text-[13.5px] text-[#EAE8E1] mt-1">{result.prescriptive_fix}</p>
              </div>
            </div>

            <div className="text-right">
              <div className="tabular-ledger text-[11px] text-[#9BA1A8] uppercase">
                Annualized Margin Bleed
              </div>
              <div className="tabular-ledger text-[26px] font-bold text-[#FF7A66]">
                {formatCentsUSD(result.projected_annual_bleed_cents)} / yr
              </div>
              <div className="tabular-ledger text-[12px] text-[#7CE3C6]">
                ({formatCentsUSD(result.projected_monthly_bleed_cents)} / mo across {monthlyVol} boxes)
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
