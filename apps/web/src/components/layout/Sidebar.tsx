"use client";

import {
  FileSpreadsheet,
  Layers,
  Ruler,
  FileText,
  ShieldCheck,
  UploadCloud,
  CheckCircle2,
} from "lucide-react";

export type ActiveWorkspace = "triage" | "cubic_lab" | "ingest" | "roadmap";

interface SidebarProps {
  active: ActiveWorkspace;
  onSelect: (w: ActiveWorkspace) => void;
  readyCount: number;
  open?: boolean;
}

export function Sidebar({ active, onSelect, readyCount, open = false }: SidebarProps) {
  const navItems: Array<{
    id: ActiveWorkspace;
    label: string;
    badge?: string;
    icon: React.ComponentType<{ size?: number; strokeWidth?: number; className?: string }>;
  }> = [
    { id: "triage", label: "Forensic Triage", badge: `${readyCount}`, icon: FileSpreadsheet },
    { id: "cubic_lab", label: "2026 Cubic Cliff Lab", badge: "LIVE", icon: Ruler },
    { id: "ingest", label: "CSV Invariant Check", badge: "POLARS", icon: UploadCloud },
    { id: "roadmap", label: "8-Step Build Tracker", badge: "1 / 8", icon: Layers },
  ];

  return (
    <aside
      className={`fixed inset-y-0 left-0 z-50 w-[272px] overflow-y-auto lg:static lg:z-auto lg:w-[236px] lg:translate-x-0 shrink-0 bg-[#11161C] text-[#F7F6F2] border-r border-[#2A323D] flex flex-col justify-between min-h-screen transition-transform duration-300 ease-out ${
        open ? "translate-x-0" : "-translate-x-full"
      }`}
    >
      <div>
        {/* Brand Lockup Header */}
        <div className="px-4 py-4 border-b border-[#2A323D]">
          <a href="/" className="inline-block" aria-label="Back to SurchargeSnap home">
            <img
              src="/brand/logo-dark.svg"
              alt="SurchargeSnap"
              className="h-[30px] w-auto block"
            />
          </a>
          <div className="tabular-ledger text-[10px] tracking-[0.12em] text-[#7CE3C6] mt-2 uppercase">
            Audit Every Inch · v0.1
          </div>
        </div>

        {/* Workspace Navigation */}
        <div className="px-2.5 py-4">
          <div className="tabular-ledger text-[10px] font-semibold uppercase tracking-[0.08em] text-[#8A8F98] px-2.5 mb-2">
            Audit Workspaces
          </div>
          <nav className="space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isSelected = active === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => onSelect(item.id)}
                  className={`w-full flex items-center justify-between px-2.5 py-2 text-[13px] font-medium rounded-[10px] transition-all duration-200 cursor-pointer ${
                    isSelected
                      ? "bg-[#0B4F3F] text-white font-semibold"
                      : "text-[#C5C2B8] hover:bg-[#182029] hover:text-[#F7F6F2]"
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon size={16} strokeWidth={1.75} />
                    <span className="whitespace-nowrap">{item.label}</span>
                  </span>
                  {item.badge && (
                    <span
                      className={`tabular-ledger text-[10.5px] whitespace-nowrap shrink-0 px-1.5 py-0.5 rounded-[3px] font-semibold ${
                        isSelected
                          ? "bg-[#083B2F] text-[#7CE3C6]"
                          : "bg-[#182029] text-[#9BA1A8] border border-[#2A323D]"
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* 4-Pillar Coverage Status */}
          <div className="mt-6 pt-5 border-t border-[#2A323D] px-2.5">
            <div className="tabular-ledger text-[10px] font-semibold uppercase tracking-[0.08em] text-[#8A8F98] mb-2.5">
              Active Audit Pillars
            </div>
            <div className="space-y-2 text-[12px] text-[#C5C2B8]">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <ShieldCheck size={14} strokeWidth={1.75} className="text-[#7CE3C6]" />
                  Parcel Audit
                </span>
                <span className="tabular-ledger text-[10.5px] text-[#7CE3C6]">UPS·FDX</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <CheckCircle2 size={14} strokeWidth={1.75} className="text-[#7CE3C6]" />
                  3PL Reconcile
                </span>
                <span className="tabular-ledger text-[10.5px] text-[#7CE3C6]">ShipBob</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2">
                  <FileText size={14} strokeWidth={1.75} className="text-[#BAE6FD]" />
                  Contract Vault
                </span>
                <span className="tabular-ledger text-[10.5px] text-[#BAE6FD]">2 PDFs</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Engine Invariant Footer */}
      <div className="p-3.5 border-t border-[#2A323D] bg-[#0D1116]">
        <div className="flex items-center justify-between mb-1">
          <span className="tabular-ledger text-[10.5px] font-semibold text-[#7CE3C6]">
            ● ENGINE: DECIMAL-EXACT
          </span>
          <span className="tabular-ledger text-[10px] text-[#8A8F98]">POLARS</span>
        </div>
        <div className="text-[11px] text-[#9BA1A8] leading-tight">
          Tenant: Hearth &amp; Cast Cookware Co.
        </div>
      </div>
    </aside>
  );
}
