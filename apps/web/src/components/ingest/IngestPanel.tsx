"use client";

import { useEffect, useRef, useState } from "react";
import { FileUp, Layers, RotateCcw, ShieldCheck, TriangleAlert } from "lucide-react";
import { TiltCard } from "@/components/marketing/motion";
import { formatCentsUSD } from "@/lib/format";

type InvoiceCheck = {
  invoice_number: string;
  computed_cents: number;
  expected_cents: number | null;
  delta_cents: number | null;
  status: "verified" | "mismatch" | "no_summary";
};

type FileResult = {
  filename: string;
  family: string | null;
  mapping_origin: string | null;
  status: "parsed" | "needs_mapping" | "rejected";
  message: string;
  rows_read: number;
  charge_lines: number;
  skipped_rows: number;
  total_billed_cents: number;
  invoice_checks: InvoiceCheck[];
};

export type IngestStatus = {
  has_data: boolean;
  invoices: number;
  charge_lines: number;
  stitched_shipments: number;
  verified: number;
  mismatched: number;
  no_summary: number;
  total_billed_cents: number;
};

export const INGEST_CHANGED = "ingest:changed";

type BatchReport = { files: FileResult[]; lines_added: number; shipments_stitched: number };

type Shipment = {
  tracking_number: string;
  invoice_numbers: string[];
  line_count: number;
  total_cents: number;
  lagged: boolean;
  within_180_day_window: boolean;
};

const FAMILY_LABEL: Record<string, string> = {
  ups_billing_v61: "UPS Billing 250-col (v6.1)",
  fedex_fbo: "FedEx Billing Online CSV",
  edi_210: "ANSI X12 EDI 210",
  generic_csv: "Generic carrier CSV",
  "3pl_xlsx": "3PL workbook (.xlsx)",
};

export function IngestPanel() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [report, setReport] = useState<BatchReport | null>(null);
  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);

  const loadShipments = () =>
    fetch("/api/v1/ingest/shipments")
      .then((r) => r.json())
      .then((data: Shipment[]) => setShipments(data))
      .catch(() => setShipments([]));

  useEffect(() => {
    loadShipments();
  }, []);

  const upload = async (files: FileList | File[]) => {
    const list = Array.from(files);
    if (list.length === 0) return;
    setBusy(true);
    setError(null);
    const form = new FormData();
    list.forEach((f) => form.append("files", f, f.name));
    try {
      const res = await fetch("/api/v1/ingest/files", { method: "POST", body: form });
      if (!res.ok) throw new Error(`Upload failed (${res.status})`);
      setReport(await res.json());
      await loadShipments();
      window.dispatchEvent(new Event(INGEST_CHANGED));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    await fetch("/api/v1/ingest/store", { method: "DELETE" });
    setReport(null);
    await loadShipments();
    window.dispatchEvent(new Event(INGEST_CHANGED));
  };

  const verifiedCount =
    report?.files.reduce((n, f) => n + f.invoice_checks.filter((c) => c.status === "verified").length, 0) ?? 0;
  const mismatchCount =
    report?.files.reduce((n, f) => n + f.invoice_checks.filter((c) => c.status === "mismatch").length, 0) ?? 0;

  return (
    <div className="space-y-5">
      {/* Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          upload(e.dataTransfer.files);
        }}
        className={`rounded-[12px] border-2 border-dashed p-8 text-center transition-colors duration-200 ${
          dragging ? "border-[#0B4F3F] bg-[#E3F1EC]" : "border-[#C5C2B8] bg-white"
        }`}
      >
        <FileUp size={28} strokeWidth={1.75} className="mx-auto text-[#0B4F3F]" />
        <h2 className="font-display mt-3 text-[20px] font-extrabold">Drop carrier and 3PL files</h2>
        <p className="mt-1 text-[14px] text-[#525860]">
          UPS billing CSV, FedEx Billing Online CSV, X12 EDI 210, or 3PL .xlsx. Several files at once.
        </p>
        <div className="mt-5 flex flex-wrap justify-center gap-2.5">
          <button
            onClick={() => inputRef.current?.click()}
            disabled={busy}
            className="px-4 py-2 rounded-[8px] bg-[#0B4F3F] hover:bg-[#083B2F] disabled:opacity-60 text-white text-[13px] font-semibold transition-colors cursor-pointer"
          >
            {busy ? "Parsing..." : "Choose files"}
          </button>
          <button
            onClick={reset}
            className="px-4 py-2 rounded-[8px] bg-white border border-[#C5C2B8] text-[#11161C] text-[13px] font-semibold hover:bg-[#EAE8E1] transition-colors cursor-pointer flex items-center gap-2"
          >
            <RotateCcw size={14} strokeWidth={1.75} /> Clear store
          </button>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".csv,.xlsx,.edi,.x12,.txt"
            className="hidden"
            onChange={(e) => e.target.files && upload(e.target.files)}
          />
        </div>
        {error && <p className="mt-4 text-[13px] text-[#C9331A] font-medium">{error}</p>}
      </div>

      {/* Batch result */}
      {report && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <TiltCard className="bg-white border border-[#E2DFD6] rounded-[12px] p-5">
            <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.08em] text-[#525860] font-semibold">Lines added</div>
            <div className="tabular-ledger text-[26px] font-bold mt-1">{report.lines_added.toLocaleString("en-US")}</div>
          </TiltCard>
          <TiltCard className="bg-white border border-[#E2DFD6] rounded-[12px] p-5">
            <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.08em] text-[#136C34] font-semibold">Invoices verified to the cent</div>
            <div className="tabular-ledger text-[26px] font-bold mt-1 text-[#136C34]">{verifiedCount}</div>
          </TiltCard>
          <TiltCard className="bg-white border border-[#E2DFD6] rounded-[12px] p-5">
            <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.08em] text-[#9A4406] font-semibold">Invariant mismatches</div>
            <div className="tabular-ledger text-[26px] font-bold mt-1 text-[#9A4406]">{mismatchCount}</div>
          </TiltCard>
        </div>
      )}

      {report && (
        <div className="bg-white border border-[#E2DFD6] rounded-[12px] overflow-hidden">
          <div className="px-5 py-3.5 border-b border-[#E2DFD6] flex items-center gap-2 text-[14px] font-semibold">
            <ShieldCheck size={16} strokeWidth={1.75} className="text-[#0B4F3F]" /> File results
          </div>
          <div className="divide-y divide-[#EAE8E1]">
            {report.files.map((f) => (
              <div key={f.filename} className="px-5 py-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold text-[14px]">{f.filename}</div>
                  <span
                    className={`tabular-ledger text-[11px] font-semibold px-2 py-0.5 rounded-[4px] ${
                      f.status === "parsed"
                        ? "bg-[#E3F1EC] text-[#0B4F3F]"
                        : "bg-[#FEF3C7] text-[#9A4406]"
                    }`}
                  >
                    {f.status === "parsed" ? "PARSED" : f.status === "needs_mapping" ? "NEEDS MAPPING" : "REJECTED"}
                  </span>
                </div>
                <div className="mt-1 text-[12.5px] text-[#525860]">
                  {f.family ? FAMILY_LABEL[f.family] ?? f.family : "Unclassified"}
                  {f.mapping_origin && ` · mapping: ${f.mapping_origin}`} · {f.message}
                </div>
                {f.status === "parsed" && (
                  <div className="mt-2 tabular-ledger text-[12px] text-[#11161C]">
                    {f.charge_lines} charge lines · {formatCentsUSD(f.total_billed_cents)} billed
                    {f.skipped_rows > 0 && <span className="text-[#9A4406]"> · {f.skipped_rows} rows skipped</span>}
                  </div>
                )}
                {f.invoice_checks.length > 0 && (
                  <div className="mt-3 grid gap-2">
                    {f.invoice_checks.map((c) => (
                      <div
                        key={c.invoice_number}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-[8px] bg-[#F7F6F2] px-3 py-2 tabular-ledger text-[12px]"
                      >
                        <span className="font-semibold">{c.invoice_number}</span>
                        <span>Lines {formatCentsUSD(c.computed_cents)}</span>
                        {c.status === "verified" && <span className="text-[#136C34] font-semibold">✓ Verified to the cent</span>}
                        {c.status === "mismatch" && (
                          <span className="text-[#9A4406] font-semibold flex items-center gap-1.5">
                            <TriangleAlert size={13} strokeWidth={2} /> Summary {formatCentsUSD(c.expected_cents ?? 0)} · off by{" "}
                            {formatCentsUSD(c.delta_cents ?? 0, true)}
                          </span>
                        )}
                        {c.status === "no_summary" && <span className="text-[#525860]">No summary row in file</span>}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Stitched shipments */}
      <div className="bg-white border border-[#E2DFD6] rounded-[12px] overflow-hidden">
        <div className="px-5 py-3.5 border-b border-[#E2DFD6] flex items-center justify-between">
          <div className="flex items-center gap-2 text-[14px] font-semibold">
            <Layers size={16} strokeWidth={1.75} className="text-[#0B4F3F]" /> 180-day tracking stitcher
          </div>
          <span className="tabular-ledger text-[12px] text-[#525860]">{shipments.length} shipments</span>
        </div>
        {shipments.length === 0 ? (
          <div className="px-5 py-8 text-center text-[13.5px] text-[#525860]">
            No stitched shipments yet. Drop a file above to start.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-[13px]">
              <thead>
                <tr className="bg-[#11161C] text-[#F7F6F2] tabular-ledger text-[11px] uppercase tracking-[0.04em]">
                  <th className="py-2.5 px-4">Tracking</th>
                  <th className="py-2.5 px-3">Invoices</th>
                  <th className="py-2.5 px-3 text-right">Lines</th>
                  <th className="py-2.5 px-3 text-right">Total</th>
                  <th className="py-2.5 px-4">Flags</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAE8E1]">
                {shipments.map((s) => (
                  <tr key={s.tracking_number} className="hover:bg-[#F7F6F2] transition-colors">
                    <td className="py-2.5 px-4 tabular-ledger font-semibold">{s.tracking_number || "(no tracking)"}</td>
                    <td className="py-2.5 px-3 tabular-ledger text-[#525860]">{s.invoice_numbers.join(", ")}</td>
                    <td className="py-2.5 px-3 tabular-ledger text-right">{s.line_count}</td>
                    <td className="py-2.5 px-3 tabular-ledger text-right">{formatCentsUSD(s.total_cents)}</td>
                    <td className="py-2.5 px-4 space-x-1.5">
                      {s.lagged && (
                        <span className="tabular-ledger text-[10.5px] font-semibold px-1.5 py-0.5 rounded-[4px] bg-[#E3F1EC] text-[#0B4F3F]">
                          LAGGED
                        </span>
                      )}
                      {!s.within_180_day_window && (
                        <span className="tabular-ledger text-[10.5px] font-semibold px-1.5 py-0.5 rounded-[4px] bg-[#FEF3C7] text-[#9A4406]">
                          OUTSIDE 180D
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
