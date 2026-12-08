"use client";

import {
  FileSpreadsheet,
  Ruler,
  UploadCloud,
} from "lucide-react";

export type ActiveWorkspace = "triage" | "cubic_lab" | "ingest";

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
    { id: "ingest", label: "CSV Invariant Check", icon: UploadCloud },
  ];

  return (
    <aside
      className={`fixed inset-y-0 left-0 z-50 w-[272px] overflow-y-auto lg:static lg:z-auto lg:w-[236px] lg:translate-x-0 shrink-0 bg-[#11161C] text-[#F7F6F2] border-r border-[#2A323D] flex flex-col min-h-screen transition-transform duration-300 ease-out ${
        open ? "translate-x-0" : "-translate-x-full"
      }`}
    >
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
          Audit Every Inch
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
      </div>
    </aside>
  );
}
