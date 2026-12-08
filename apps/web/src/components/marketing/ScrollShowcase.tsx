"use client";

import { useEffect, useRef, useState } from "react";

type Step = { n: string; title: string; body: string };

const STACK_CARDS = [
  { eyebrow: "01 · Ingest", title: "6 charge lines", detail: "UPS 250-col · invoice ULN-0563196946" },
  { eyebrow: "02 · Verify", title: "Verified to the cent", detail: "Line sum matches the invoice summary" },
  { eyebrow: "03 · File", title: "118 claims ready", detail: "$3,900.40 queued with proof attached" },
];

/** Fraction of the remaining distance covered per frame. Lower = floatier, higher = snappier. */
const EASE = 0.1;
const SETTLE = 0.0005;

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));

/**
 * Pose of card `i` for a continuous deck position `q` (0 = card 0 in front, 1 = card 1 in front ...).
 * Cards not yet reached sit behind the front card. The card that has just been passed lifts up,
 * tilts back, and fades out, so scrolling moves the deck from one step to the next.
 */
function cardPose(i: number, q: number, mobile: boolean) {
  const r = i - q;
  const dy = mobile ? 20 : 62;
  const dz = mobile ? 14 : 50;
  const lift = mobile ? 34 : 150;
  const push = mobile ? 40 : 160;
  let y: number;
  let z: number;
  let s: number;
  let o: number;
  let rx = 0;
  let zi: number;
  if (r >= 0) {
    y = r * dy - dy * 0.5;
    z = -r * dz;
    s = 1 - 0.05 * r;
    o = Math.max(0.35, 1 - 0.35 * r);
    zi = 100 - Math.round(r * 10);
  } else {
    const t = Math.min(1, -r);
    y = -t * lift - dy * 0.5;
    z = t * push;
    s = 1 - 0.04 * t;
    o = 1 - t;
    rx = -t * 14;
    zi = 200;
  }
  return {
    transform: `translate(-50%, -50%) translate3d(0, ${y.toFixed(2)}px, ${z.toFixed(2)}px) rotateX(${rx.toFixed(2)}deg) scale(${s.toFixed(4)})`,
    opacity: o.toFixed(3),
    zIndex: zi,
  };
}

/**
 * Scroll showcase.
 * Scroll positions are read once per scroll event and eased toward inside a single rAF loop,
 * so the deck, the stack tilt, and the step reel glide instead of snapping to each wheel tick.
 * Desktop: the section pins; the card deck moves card to card and the step list reels 01 → 02 → 03.
 * Mobile: the deck sticks in a solid band under the header; steps scroll beneath a clean edge.
 * Reduced motion: everything is static.
 */
export function ScrollShowcase({
  steps,
  eyebrow,
  heading,
}: {
  steps: Step[];
  eyebrow: string;
  heading: string;
}) {
  const outer = useRef<HTMLElement>(null);
  const stack = useRef<HTMLDivElement>(null);
  const cardRefs = useRef<(HTMLDivElement | null)[]>([]);
  const reel = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLOListElement>(null);
  const [active, setActive] = useState(0);
  const [pinned, setPinned] = useState(false);
  const [reduced, setReduced] = useState(false);

  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    const desktop = window.matchMedia("(min-width: 1024px)");
    const n = Math.min(STACK_CARDS.length, steps.length);

    // Targets (set by scroll) and eased current values (drawn each frame).
    let targetQ = 0;
    let targetP = 0;
    let curQ = 0;
    let curP = 0;
    let isDesk = false;
    let raf = 0;
    let centers: number[] = [];

    const measureCenters = () => {
      const ol = list.current;
      if (!ol) return;
      centers = Array.from(ol.children).map((c) => {
        const li = c as HTMLElement;
        return li.offsetTop + li.offsetHeight / 2;
      });
    };

    const draw = (q: number, p: number) => {
      cardRefs.current.forEach((c, i) => {
        if (!c) return;
        const pose = cardPose(i, q, !isDesk);
        c.style.transform = pose.transform;
        c.style.opacity = pose.opacity;
        c.style.zIndex = String(pose.zIndex);
      });

      const ol = list.current;
      const win = reel.current;
      if (ol) {
        if (isDesk && win && centers.length === n) {
          // Interpolate the centre between the two neighbouring steps so the reel moves continuously.
          const i0 = Math.min(n - 1, Math.floor(q));
          const i1 = Math.min(n - 1, i0 + 1);
          const f = q - i0;
          const center = centers[i0] + (centers[i1] - centers[i0]) * f;
          ol.style.transform = `translate3d(0, ${(win.clientHeight / 2 - center).toFixed(2)}px, 0)`;
        } else {
          ol.style.transform = "none";
        }
      }

      if (stack.current) {
        const amp = isDesk ? 1 : 0.5;
        const rotY = -24 * amp + p * 48 * amp;
        const rotX = (14 - p * 10) * amp;
        stack.current.style.transform = `rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg)`;
      }
    };

    const tick = () => {
      curQ += (targetQ - curQ) * EASE;
      curP += (targetP - curP) * EASE;
      const settled = Math.abs(targetQ - curQ) < SETTLE && Math.abs(targetP - curP) < SETTLE;
      if (settled) {
        curQ = targetQ;
        curP = targetP;
      }
      draw(curQ, curP);
      setActive(Math.min(n - 1, Math.max(0, Math.round(curQ))));
      raf = settled ? 0 : requestAnimationFrame(tick);
    };

    const start = () => {
      if (!raf) raf = requestAnimationFrame(tick);
    };

    const measure = () => {
      const el = outer.current;
      const ol = list.current;
      if (!el || !ol) return;
      const isReduced = reduce.matches;
      isDesk = desktop.matches && !isReduced;
      setReduced(isReduced);
      setPinned(isDesk);

      if (isReduced) {
        targetQ = 0;
        targetP = 0;
        curQ = 0;
        curP = 0;
        draw(0, 0);
        setActive(0);
        return;
      }

      if (isDesk) {
        const total = el.offsetHeight - window.innerHeight;
        targetP = clamp01(-el.getBoundingClientRect().top / Math.max(1, total));
      } else {
        const r = ol.getBoundingClientRect();
        targetP = clamp01((window.innerHeight * 0.6 - r.top) / Math.max(1, r.height));
      }
      targetQ = targetP * (n - 1);
      measureCenters();
      start();
    };

    const onScroll = () => measure();
    const onResize = () => {
      measureCenters();
      measure();
    };

    measure();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onResize);
    reduce.addEventListener("change", onResize);
    desktop.addEventListener("change", onResize);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onResize);
      reduce.removeEventListener("change", onResize);
      desktop.removeEventListener("change", onResize);
      if (raf) cancelAnimationFrame(raf);
    };
  }, [steps.length]);

  return (
    <section
      id="how"
      ref={outer}
      className="relative bg-[#EFEDE6] border-y border-[#C5C2B8]"
      style={{ height: pinned ? `${steps.length * 75 + 100}vh` : "auto" }}
    >
      <div className={pinned ? "sticky top-0 h-screen flex items-center" : "py-20 sm:py-24"}>
        <div className="mx-auto w-full max-w-[1200px] px-5 sm:px-6 grid lg:grid-cols-2 gap-10 lg:gap-14 items-center">
          {/* Mobile: solid band that sticks under the header; content scrolls beneath a clean edge. */}
          <div className="sticky top-[64px] z-10 -mx-5 px-5 pt-3 pb-4 bg-[#EFEDE6] sm:-mx-6 sm:px-6 lg:static lg:z-auto lg:m-0 lg:p-0 lg:bg-transparent">
            <div
              className="relative h-[200px] sm:h-[300px] lg:h-[360px] rounded-[16px] bg-[#11161C] flex items-center justify-center overflow-hidden shadow-[0_18px_40px_-24px_rgba(17,22,28,0.6)]"
              style={{ perspective: "1200px" }}
            >
              <div aria-hidden className="pointer-events-none absolute inset-0 bg-[radial-gradient(60%_60%_at_50%_45%,rgba(124,227,198,0.14),rgba(17,22,28,0)_70%)]" />
              <div ref={stack} className="relative h-full w-full will-change-transform" style={{ transformStyle: "preserve-3d", transform: "rotateX(14deg) rotateY(-24deg)" }}>
                {STACK_CARDS.map((card, i) => (
                  <div
                    key={card.title}
                    ref={(el) => {
                      cardRefs.current[i] = el;
                    }}
                    className="absolute left-1/2 top-1/2 w-[72%] sm:w-[78%] max-w-[330px] rounded-[14px] border border-[#2A323D] bg-white p-4 sm:p-5 shadow-[0_24px_50px_-20px_rgba(0,0,0,0.6)] will-change-transform"
                    style={cardPose(i, 0, false)}
                  >
                    <div className="tabular-ledger text-[10.5px] uppercase tracking-[0.08em] font-semibold text-[#0B4F3F]">{card.eyebrow}</div>
                    <div className="font-display mt-2 text-[17px] sm:text-[19px] font-extrabold text-[#11161C]">{card.title}</div>
                    <div className="mt-1 text-[12px] sm:text-[12.5px] text-[#525860]">{card.detail}</div>
                  </div>
                ))}
              </div>
            </div>
            {/* Soft fade so text dissolves under the band rather than being cut off. */}
            <div
              aria-hidden
              className="lg:hidden pointer-events-none absolute left-0 right-0 top-full h-6"
              style={{ background: "linear-gradient(to bottom, #EFEDE6, rgba(239,237,230,0))" }}
            />
          </div>
          <div>
            <div className="tabular-ledger text-[12px] uppercase tracking-[0.1em] font-semibold text-[#0B4F3F]">{eyebrow}</div>
            <h2 className="font-display mt-3 text-[30px] sm:text-[44px] leading-[1.08] font-extrabold">{heading}</h2>
            <div
              ref={reel}
              className="mt-8 sm:mt-10"
              style={
                pinned
                  ? {
                      height: 260,
                      overflow: "hidden",
                      maskImage: "linear-gradient(to bottom, transparent, #000 18%, #000 82%, transparent)",
                      WebkitMaskImage: "linear-gradient(to bottom, transparent, #000 18%, #000 82%, transparent)",
                    }
                  : undefined
              }
            >
              <ol ref={list} className="relative space-y-6 sm:space-y-7 will-change-transform">
                {steps.map((s, i) => {
                  const on = i === active;
                  const dim = reduced ? 1 : pinned ? 0.28 : 0.55;
                  return (
                    <li
                      key={s.n}
                      className="flex gap-5 transition-[opacity,transform] duration-500 ease-out"
                      style={{ opacity: on ? 1 : dim, transform: pinned && !on ? "scale(0.97)" : "none", transformOrigin: "left center" }}
                    >
                      <div className="flex flex-col items-center">
                        <span
                          className={`tabular-ledger h-9 w-9 shrink-0 rounded-full flex items-center justify-center text-[12px] font-bold transition-colors duration-500 ${
                            on ? "bg-[#0B4F3F] text-white" : "bg-white border border-[#C5C2B8] text-[#525860]"
                          }`}
                        >
                          {s.n}
                        </span>
                        {i < steps.length - 1 && <span className="mt-2 w-px flex-1 bg-[#C5C2B8]" />}
                      </div>
                      <div>
                        <h3 className="font-display text-[20px] sm:text-[21px] font-extrabold">{s.title}</h3>
                        <p className="mt-2 text-[15px] leading-relaxed text-[#525860]">{s.body}</p>
                      </div>
                    </li>
                  );
                })}
              </ol>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
