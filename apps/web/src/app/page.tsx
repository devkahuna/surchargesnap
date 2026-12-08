import Link from "next/link";
import {
  ArrowRight,
  Check,
  FileText,
  Layers,
  Lock,
  Ruler,
  ShieldCheck,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { Reveal } from "@/components/marketing/Reveal";
import { ScrollShowcase } from "@/components/marketing/ScrollShowcase";
import {
  ScrollParallax,
  RotatingHeadline,
  ScrollBar,
  ScrollProgress,
  ScrollTilt,
  SplitWords,
  TiltCard,
} from "@/components/marketing/motion";

const CARRIERS = [
  "UPS",
  "FedEx",
  "OnTrac",
  "USPS",
  "ShipBob 3PL",
  "Shopify",
  "ShipStation",
  "EDI 210",
];

const PILLARS = [
  {
    icon: ShieldCheck,
    title: "Parcel Audit",
    body:
      "Re-rates every UPS and FedEx line against the 2026 tariff. Catches cubic-cliff, residential, and address-correction overcharges with exact cents.",
    tag: "UPS · FedEx · OnTrac",
  },
  {
    icon: Layers,
    title: "3PL Reconcile",
    body:
      "Matches warehouse receiving, pick, and pack charges to your WMS truth. Flags phantom orders, double-counted pallets, and pre-pack billed as pick-and-pack.",
    tag: "ShipBob · Shopify",
  },
  {
    icon: FileText,
    title: "Contract Vault",
    body:
      "Reads your carrier and 3PL contracts as PDFs and turns discount tiers and accessorial terms into rules the audit engine enforces automatically.",
    tag: "Multimodal PDF",
  },
  {
    icon: Ruler,
    title: "Prevention Lab",
    body:
      "Shows which cartons trigger surcharges before the label prints. Simulate a box change and see the monthly bleed it removes.",
    tag: "Cubic simulator",
  },
];

const STEPS = [
  {
    n: "01",
    title: "Drop in your invoices",
    body: "Upload UPS, FedEx, OnTrac, or 3PL exports. We stitch 180 days of charge lines across invoices by tracking number.",
    icon: UploadCloud,
  },
  {
    n: "02",
    title: "We check every line",
    body: "Deterministic Polars and Decimal math re-rates each charge against WMS truth, scans, and tariff rules. AI never touches the arithmetic.",
    icon: Sparkles,
  },
  {
    n: "03",
    title: "File with proof",
    body: "Each claim ships with a split-screen forensic card, a drafted narrative, and a cutoff clock. Approve the batch and we file it.",
    icon: Check,
  },
];

const CHECKS = [
  "Header invariant verified to the cent on every stitched invoice",
  "Dispute windows tracked per carrier: 180 days US, 60 days FedEx international",
  "Claims below 0.90 confidence route to review, never auto-filed",
  "Full audit trail for every rule, input, and decision",
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#F7F6F2] text-[#11161C] overflow-x-clip">
      <ScrollProgress />
      {/* ---------- Top navigation ---------- */}
      <header className="sticky top-0 z-50 backdrop-blur-md bg-[#F7F6F2]/80 border-b border-[#C5C2B8]/70">
        <div className="mx-auto max-w-[1200px] px-6 h-[64px] flex items-center justify-between">
          <Link href="/" className="flex items-center" aria-label="SurchargeSnap home">
            <img src="/brand/logo-light.svg" alt="SurchargeSnap" className="h-[26px] w-auto" />
          </Link>
          <nav className="hidden md:flex items-center gap-7 text-[14px] font-medium text-[#525860]">
            <a href="#pillars" className="hover:text-[#11161C] transition-colors">Product</a>
            <a href="#how" className="hover:text-[#11161C] transition-colors">How it works</a>
            <a href="#trust" className="hover:text-[#11161C] transition-colors">Security</a>
            <a href="#cubic" className="hover:text-[#11161C] transition-colors">Cubic Lab</a>
          </nav>
          <div className="flex items-center gap-2.5">
            <Link
              href="/app"
              className="hidden sm:inline-flex px-3.5 py-2 text-[14px] font-semibold text-[#11161C] rounded-[6px] hover:bg-[#EAE8E1] transition-colors"
            >
              Log in
            </Link>
            <Link
              href="/app"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-[6px] bg-[#0B4F3F] hover:bg-[#083B2F] text-white text-[14px] font-semibold transition-colors"
            >
              Open the app <ArrowRight size={15} strokeWidth={2} />
            </Link>
          </div>
        </div>
      </header>

      {/* ---------- Hero ---------- */}
      <section className="relative bg-[#11161C] text-[#F7F6F2] overflow-hidden">
        <div
          className="glow-orb pointer-events-none absolute -top-40 -left-32 h-[520px] w-[520px] rounded-full bg-[#0B4F3F] blur-[120px]"
          aria-hidden
        />
        <div
          className="glow-orb pointer-events-none absolute -bottom-48 right-[-120px] h-[460px] w-[460px] rounded-full bg-[#2C4257] blur-[120px]"
          aria-hidden
        />
        <div className="relative mx-auto max-w-[1200px] px-6 pt-20 pb-24 lg:pt-28 grid lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)] gap-14 items-center">
          <div className="hero-enter">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#2A323D] bg-[#182029] px-3 py-1 text-[12px] font-semibold text-[#7CE3C6]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#7CE3C6]" />
              2026 tariff engine live · UPS, FedEx, OnTrac
            </div>
            <h1 className="font-display mt-6 text-[44px] sm:text-[56px] lg:text-[64px] leading-[1.02] font-extrabold">
              Audit every inch.
              <br />
              <span className="text-[#7CE3C6]">
                <RotatingHeadline />
              </span>
            </h1>
            <p className="mt-6 max-w-[520px] text-[17px] leading-relaxed text-[#C5C2B8]">
              SurchargeSnap is the forensic audit layer for mid-market e-commerce. It finds the
              carrier and 3PL overcharges your invoices hide, proves each one with WMS truth, and
              files the disputes before the window closes.
            </p>
            <div className="mt-9 flex flex-wrap items-center gap-3">
              <Link
                href="/app"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-[6px] bg-[#7CE3C6] text-[#11161C] font-semibold text-[15px] hover:bg-[#9BEBD3] transition-colors"
              >
                Run a free audit <ArrowRight size={16} strokeWidth={2} />
              </Link>
              <a
                href="#cubic"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-[6px] border border-[#2A323D] text-[#F7F6F2] font-semibold text-[15px] hover:bg-[#182029] transition-colors"
              >
                See the cubic cliff
              </a>
            </div>
            <div className="mt-10 flex flex-wrap gap-x-8 gap-y-3 text-[13px] text-[#8A8F98]">
              <span className="flex items-center gap-2">
                <Lock size={14} strokeWidth={1.75} /> Money is integer cents, never floats
              </span>
              <span className="flex items-center gap-2">
                <Sparkles size={14} strokeWidth={1.75} /> AI maps schemas, never does math
              </span>
            </div>
          </div>

          {/* Product mockup */}
          <div className="relative hero-enter" style={{ animationDelay: "150ms" }}>
            <div className="float-slow relative">
            <TiltCard className="rounded-[12px] border border-[#2A323D] bg-[#F7F6F2] text-[#11161C] shadow-[0_40px_120px_-30px_rgba(11,79,63,0.6)] overflow-hidden">
              <div className="scan-line" aria-hidden />
              <div className="flex items-center justify-between px-5 py-3.5 border-b border-[#C5C2B8] bg-white">
                <div>
                  <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.08em] text-[#525860] font-semibold">
                    Week 48 · Forensic triage
                  </div>
                  <div className="font-display text-[16px] font-extrabold mt-0.5">Hearth &amp; Cast Cookware Co.</div>
                </div>
                <span className="tabular-ledger text-[10.5px] font-semibold px-2 py-1 rounded-[4px] bg-[#E3F1EC] text-[#0B4F3F]">
                  INVARIANT EXACT
                </span>
              </div>
              <div className="grid grid-cols-2 gap-px bg-[#C5C2B8]">
                <Metric label="Spend audited" value="$64,821.90" tone="ink" />
                <Metric label="Winnable pipeline" value="$4,801.90" tone="spruce" />
                <Metric label="Claims ready" value="118" tone="ink" />
                <Metric label="Expiring under 7d" value="$612.40" tone="amber" />
              </div>
              <div className="px-5 py-4 bg-white">
                <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.08em] text-[#525860] font-semibold mb-2">
                  Top finding
                </div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-[14px] font-semibold">Cubic cliff: box bulge over 10,368 in³</div>
                    <div className="tabular-ledger text-[11.5px] text-[#525860] mt-0.5">
                      1Z999AA10192837465 · AUD-02 · Confidence 0.96
                    </div>
                  </div>
                  <div className="tabular-ledger text-[15px] font-bold text-[#0B4F3F] whitespace-nowrap">+$53.50</div>
                </div>
              </div>
            </TiltCard>
            </div>

            <div className="float-mid absolute -right-5 -top-8 hidden sm:block rounded-[10px] bg-white text-[#11161C] border border-[#C5C2B8] shadow-xl px-4 py-3 w-[220px]">
              <div className="tabular-ledger text-[10px] uppercase tracking-[0.08em] text-[#136C34] font-semibold">
                Settled credit MTD
              </div>
              <div className="tabular-ledger text-[20px] font-bold mt-0.5">$3,412.80</div>
              <div className="text-[11.5px] text-[#525860]">Credit memos matched to claims</div>
            </div>
          </div>
        </div>
      </section>

      {/* ---------- Logo strip (marquee) ---------- */}
      <section className="border-b border-[#C5C2B8] bg-[#F7F6F2] py-7 overflow-hidden">
        <p className="text-center text-[13px] font-medium text-[#525860] mb-5">
          Works with the carriers and systems you already run
        </p>
        <div className="relative">
          <div className="flex w-max marquee-track">
            {[...CARRIERS, ...CARRIERS].map((c, i) => (
              <span
                key={`${c}-${i}`}
                className="tabular-ledger mx-10 text-[18px] font-bold tracking-tight text-[#2C4257]/70 whitespace-nowrap"
              >
                {c}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* ---------- Pillars ---------- */}
      <section id="pillars" className="mx-auto max-w-[1200px] px-6 py-24">
        <Reveal>
          <div className="max-w-[640px]">
            <div className="tabular-ledger text-[12px] uppercase tracking-[0.1em] font-semibold text-[#0B4F3F]">
              The platform
            </div>
            <h2 className="font-display mt-3 text-[38px] sm:text-[44px] leading-[1.08] font-extrabold">
              <SplitWords text="Four audit pillars. One ledger that balances." />
            </h2>
            <p className="mt-4 text-[17px] leading-relaxed text-[#525860]">
              Every pillar writes to the same exact-cent ledger, so a parcel dispute and a 3PL
              receiving error are always comparable.
            </p>
          </div>
        </Reveal>

        <div className="mt-14 grid md:grid-cols-2 gap-5">
          {PILLARS.map((p, i) => {
            const Icon = p.icon;
            return (
              <ScrollTilt key={p.title}>
                <TiltCard className="group h-full rounded-[12px] bg-white border border-[#C5C2B8] p-7 hover:border-[#0B4F3F]">
                  <div className="flex items-center justify-between">
                    <div className="h-11 w-11 rounded-[8px] bg-[#E3F1EC] text-[#0B4F3F] flex items-center justify-center">
                      <Icon size={22} strokeWidth={1.75} />
                    </div>
                    <span className="tabular-ledger text-[11px] font-semibold text-[#525860] bg-[#EAE8E1] px-2 py-1 rounded-[4px]">
                      {p.tag}
                    </span>
                  </div>
                  <h3 className="font-display mt-6 text-[22px] font-extrabold">{p.title}</h3>
                  <p className="mt-2.5 text-[15px] leading-relaxed text-[#525860]">{p.body}</p>
                </TiltCard>
              </ScrollTilt>
            );
          })}
        </div>
      </section>

      {/* ---------- How it works (3D scroll showcase) ---------- */}
      <ScrollShowcase
        steps={STEPS.map(({ n, title, body }) => ({ n, title, body }))}
        eyebrow="How it works"
        heading="From invoice upload to filed claim in three steps."
      />

      {/* ---------- Cubic cliff ---------- */}
      <section id="cubic" className="mx-auto max-w-[1200px] px-6 py-24 grid lg:grid-cols-2 gap-14 items-center">
        <Reveal>
          <div>
            <div className="tabular-ledger text-[12px] uppercase tracking-[0.1em] font-semibold text-[#0B4F3F]">
              Prevention Lab
            </div>
            <h2 className="font-display mt-3 text-[38px] sm:text-[44px] leading-[1.08] font-extrabold">
              <SplitWords text="The cubic cliff is a packaging problem, not a billing problem." />
            </h2>
            <p className="mt-5 text-[16px] leading-relaxed text-[#525860]">
              Once a carton passes 10,368 cubic inches, UPS and FedEx bill it at Additional Handling
              with a 40 lb minimum. A half-inch of bulge is enough to cross the line. We model the
              bulge before the label prints, so you can change the box instead of paying the penalty.
            </p>
            <ul className="mt-7 space-y-3">
              {CHECKS.map((c) => (
                <li key={c} className="flex gap-3 text-[15px] text-[#11161C]">
                  <Check size={18} strokeWidth={2} className="mt-0.5 shrink-0 text-[#0B4F3F]" />
                  <span>{c}</span>
                </li>
              ))}
            </ul>
            <Link
              href="/app?workspace=cubic_lab"
              className="mt-9 inline-flex items-center gap-2 px-5 py-3 rounded-[6px] bg-[#0B4F3F] hover:bg-[#083B2F] text-white font-semibold text-[15px] transition-colors"
            >
              Open the Cubic Lab <ArrowRight size={16} strokeWidth={2} />
            </Link>
          </div>
        </Reveal>

        <Reveal delay={150}>
          <div className="rounded-[12px] bg-white border border-[#C5C2B8] p-7 shadow-[0_30px_80px_-40px_rgba(17,22,28,0.35)] overflow-hidden">
            <div className="tabular-ledger text-[11px] uppercase tracking-[0.08em] font-semibold text-[#525860]">
              Cubic volume vs. 10,368 in³ threshold
            </div>
            <div className="mt-6 space-y-5">
              <Bar label="Nominal 28 × 20 × 18 in" value={10080} max={12000} threshold={10368} tone="spruce" />
              <Bar label="Bulged 29 × 21 × 19 in" value={11571} max={12000} threshold={10368} tone="amber" />
            </div>
            <div className="mt-7 grid grid-cols-2 gap-3">
              <div className="rounded-[8px] bg-[#F7F6F2] p-4">
                <div className="tabular-ledger text-[10.5px] uppercase text-[#525860] font-semibold">Billable weight</div>
                <div className="tabular-ledger text-[20px] font-bold mt-1">40 lb min</div>
              </div>
              <div className="rounded-[8px] bg-[#F7F6F2] p-4">
                <div className="tabular-ledger text-[10.5px] uppercase text-[#525860] font-semibold">Per-box penalty</div>
                <div className="tabular-ledger text-[20px] font-bold mt-1">$53.50</div>
              </div>
            </div>
            <p className="mt-5 text-[12.5px] text-[#525860] leading-relaxed">
              Illustrative calculation from the 2026 UPS cubic rule. Live numbers come from the
              Cubic Lab in the app.
            </p>
          </div>
        </Reveal>
      </section>

      {/* ---------- Trust (dark) ---------- */}
      <section id="trust" className="bg-[#11161C] text-[#F7F6F2] py-24">
        <div className="mx-auto max-w-[1200px] px-6">
          <Reveal>
            <div className="max-w-[680px]">
              <div className="tabular-ledger text-[12px] uppercase tracking-[0.1em] font-semibold text-[#7CE3C6]">
                Security &amp; trust
              </div>
              <h2 className="font-display mt-3 text-[38px] sm:text-[44px] leading-[1.08] font-extrabold">
                <SplitWords text="Built so a finance team can sign off on every number." />
              </h2>
            </div>
          </Reveal>
          <ScrollParallax speed={0.1} rotate={16} className="mx-auto mt-12 w-[200px]">
            <img src="/brand/landing/shield-3d-cutout.png" alt="3D shield with a check mark" className="w-full h-auto drop-shadow-[0_30px_40px_rgba(11,79,63,0.25)]" />
          </ScrollParallax>
          <div className="mt-14 grid md:grid-cols-3 gap-5">
            {[
              {
                title: "Exact money",
                body: "Every amount is integer cents or Decimal. There are no floats in the ledger, and the invariant is checked on every invoice.",
              },
              {
                title: "AI with guardrails",
                body: "Models map schemas and draft narratives. Deterministic code validates every output before it can reach a claim.",
              },
              {
                title: "Tenant isolation",
                body: "Each brand's data is scoped to its own tenant. Credentials and carrier tokens are kept out of the browser.",
              },
            ].map((t, i) => (
              <Reveal key={t.title} delay={i * 100}>
                <div className="h-full rounded-[12px] border border-[#2A323D] bg-[#182029] p-7">
                  <div className="h-10 w-10 rounded-[8px] bg-[#0B4F3F] flex items-center justify-center">
                    <ShieldCheck size={20} strokeWidth={1.75} className="text-[#7CE3C6]" />
                  </div>
                  <h3 className="font-display mt-6 text-[20px] font-extrabold">{t.title}</h3>
                  <p className="mt-2.5 text-[15px] leading-relaxed text-[#9BA1A8]">{t.body}</p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ---------- Closing CTA ---------- */}
      <section className="mx-auto max-w-[1200px] px-6 py-24">
        <Reveal>
          <div className="relative overflow-hidden rounded-[16px] bg-[#0B4F3F] text-white px-8 py-16 sm:px-16 text-center">
            <div
              className="glow-orb pointer-events-none absolute -top-24 left-1/2 -translate-x-1/2 h-[360px] w-[360px] rounded-full bg-[#7CE3C6] blur-[110px] opacity-30"
              aria-hidden
            />
            <h2 className="font-display relative text-[36px] sm:text-[48px] leading-[1.05] font-extrabold">
              <SplitWords text="Find what your carriers owe you this week." />
            </h2>
            <p className="relative mt-4 mx-auto max-w-[560px] text-[17px] text-[#C9E9DF]">
              Upload one week of invoices. We will show you the claims, the proof, and the deadline
              for each one.
            </p>
            <div className="relative mt-9 flex flex-wrap justify-center gap-3">
              <Link
                href="/app"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-[6px] bg-white text-[#0B4F3F] font-semibold text-[15px] hover:bg-[#F7F6F2] transition-colors"
              >
                Run a free audit <ArrowRight size={16} strokeWidth={2} />
              </Link>
            </div>
          </div>
        </Reveal>
      </section>

      {/* ---------- Footer ---------- */}
      <footer className="border-t border-[#C5C2B8] bg-[#F7F6F2]">
        <div className="mx-auto max-w-[1200px] px-6 py-10 flex flex-col sm:flex-row items-center justify-between gap-5">
          <img src="/brand/logo-light.svg" alt="SurchargeSnap" className="h-[22px] w-auto" />
          <div className="flex gap-6 text-[13px] text-[#525860]">
            <a href="#pillars" className="hover:text-[#11161C]">Product</a>
            <a href="#trust" className="hover:text-[#11161C]">Security</a>
            <Link href="/app" className="hover:text-[#11161C]">Dashboard</Link>
          </div>
          <div className="tabular-ledger text-[11.5px] text-[#525860]">© 2026 SurchargeSnap · Ilorin, NG</div>
        </div>
      </footer>
    </div>
  );
}

function Metric({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "ink" | "spruce" | "amber";
}) {
  const color =
    tone === "spruce" ? "text-[#0B4F3F]" : tone === "amber" ? "text-[#9A4406]" : "text-[#11161C]";
  return (
    <div className="bg-white px-5 py-4">
      <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.06em] text-[#525860] font-semibold">
        {label}
      </div>
      <div className={`tabular-ledger text-[20px] font-bold mt-1 ${color}`}>{value}</div>
    </div>
  );
}

function Bar({
  label,
  value,
  max,
  threshold,
  tone,
}: {
  label: string;
  value: number;
  max: number;
  threshold: number;
  tone: "spruce" | "amber";
}) {
  return <ScrollBar label={label} value={value} max={max} threshold={threshold} tone={tone} />;
}
