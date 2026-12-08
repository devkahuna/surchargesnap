"use client";

import { useEffect, useRef, useState, type CSSProperties, type MouseEvent, type ReactNode } from "react";

const REDUCE_QUERY = "(prefers-reduced-motion: reduce)";

function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia(REDUCE_QUERY).matches;
}

/* ------------------------------------------------------------------ */
/* Visibility hook: fires once when the element enters the viewport.   */
/* ------------------------------------------------------------------ */
export function useInView<T extends Element>(threshold = 0.2) {
  const ref = useRef<T>(null);
  const [inView, setInView] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (prefersReducedMotion()) {
      setInView(true);
      return;
    }
    const obs = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setInView(true);
          obs.disconnect();
        }
      },
      { threshold, rootMargin: "0px 0px -60px 0px" }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, [threshold]);

  return [ref, inView] as const;
}

/* ------------------------------------------------------------------ */
/* ScrollTilt: 3D scroll-linked entrance. The element rotates on X,    */
/* rises and scales up as it moves through the viewport, then settles. */
/* ------------------------------------------------------------------ */
export function ScrollTilt({ children, className = "" }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    let frame = 0;

    const update = () => {
      frame = 0;
      const rect = el.getBoundingClientRect();
      const vh = window.innerHeight;
      // 1 = centre at bottom edge of viewport, 0 = centre at top edge
      const pos = (rect.top + rect.height / 2) / vh;
      const k = Math.min(1, Math.max(0, (1 - pos) / 0.45));
      const e = 1 - Math.pow(1 - k, 3); // ease-out cubic
      el.style.transform = `perspective(1100px) rotateX(${((1 - e) * 24).toFixed(2)}deg) translate3d(0, ${((1 - e) * 64).toFixed(1)}px, 0) scale(${(0.92 + 0.08 * e).toFixed(4)})`;
      el.style.opacity = (0.2 + 0.8 * e).toFixed(3);
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <div ref={ref} className={`scroll-3d ${className}`}>
      {children}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* TiltCard: pointer-driven 3D tilt with a light glare that follows    */
/* the cursor. Resets smoothly on leave.                               */
/* ------------------------------------------------------------------ */
export function TiltCard({
  children,
  className = "",
  max = 9,
}: {
  children: ReactNode;
  className?: string;
  max?: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const frame = useRef(0);

  const onMove = (e: MouseEvent<HTMLDivElement>) => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    const clientX = e.clientX;
    const clientY = e.clientY;
    cancelAnimationFrame(frame.current);
    frame.current = requestAnimationFrame(() => {
      const r = el.getBoundingClientRect();
      const px = (clientX - r.left) / r.width;
      const py = (clientY - r.top) / r.height;
      el.classList.add("is-tilting");
      el.style.setProperty("--rx", `${((0.5 - py) * max).toFixed(2)}deg`);
      el.style.setProperty("--ry", `${((px - 0.5) * max).toFixed(2)}deg`);
      el.style.setProperty("--gx", `${(px * 100).toFixed(1)}%`);
      el.style.setProperty("--gy", `${(py * 100).toFixed(1)}%`);
      el.style.setProperty("--glare-o", "1");
    });
  };

  const onLeave = () => {
    const el = ref.current;
    if (!el) return;
    cancelAnimationFrame(frame.current);
    el.classList.remove("is-tilting");
    el.style.setProperty("--rx", "0deg");
    el.style.setProperty("--ry", "0deg");
    el.style.setProperty("--glare-o", "0");
  };

  return (
    <div ref={ref} onMouseMove={onMove} onMouseLeave={onLeave} className={`tilt-card relative ${className}`}>
      <div className="glare" aria-hidden />
      {children}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* RotatingHeadline: cycles phrases in a shared grid cell so the line  */
/* never reflows. Each swap rolls the old phrase up and the new one in  */
/* on the X axis. Holds 3.2s, transitions 0.9s.                         */
/* ------------------------------------------------------------------ */
const ROTATING_PHRASES = [
  "Keep every point.",
  "Find every overcharge.",
  "Win back every dollar.",
  "File before the window closes.",
];

export function RotatingHeadline() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (prefersReducedMotion()) return;
    const id = window.setInterval(() => {
      setIndex((prev) => (prev + 1) % ROTATING_PHRASES.length);
    }, 3200);
    return () => window.clearInterval(id);
  }, []);

  const prev = (index - 1 + ROTATING_PHRASES.length) % ROTATING_PHRASES.length;

  return (
    <span className="rotate-slot" aria-live="polite">
      {ROTATING_PHRASES.map((phrase, i) => (
        <span
          key={phrase}
          aria-hidden={i !== index}
          className={i === index ? "is-active" : i === prev ? "is-prev" : ""}
        >
          {phrase}
        </span>
      ))}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* SplitWords: headings that reveal one word at a time with a 3D flip.  */
/* ------------------------------------------------------------------ */
export function SplitWords({ text, className = "" }: { text: string; className?: string }) {
  const [ref, inView] = useInView<HTMLSpanElement>(0.3);
  const words = text.split(" ");
  return (
    <span ref={ref} className={`split-words ${inView ? "is-visible" : ""} ${className}`}>
      {words.map((word, i) => (
        <span key={`${word}-${i}`} className="split-word" style={{ ["--i" as string]: i } as CSSProperties}>
          {word}
          {i < words.length - 1 ? "\u00A0" : ""}
        </span>
      ))}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* ScrollBar: horizontal bar that grows from zero once it is visible.  */
/* ------------------------------------------------------------------ */
export function ScrollBar({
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
  const [ref, inView] = useInView<HTMLDivElement>(0.4);
  const pct = Math.min(100, (value / max) * 100);
  const thresholdPct = (threshold / max) * 100;
  const fill = tone === "spruce" ? "bg-[#0B4F3F]" : "bg-[#9A4406]";
  return (
    <div ref={ref}>
      <div className="flex justify-between tabular-ledger text-[12px] font-semibold text-[#11161C] mb-2">
        <span>{label}</span>
        <span>{value.toLocaleString("en-US")} in³</span>
      </div>
      <div className="relative h-3 rounded-full bg-[#EAE8E1] overflow-visible">
        <div
          className={`h-full rounded-full ${fill}`}
          style={{
            width: inView ? `${pct}%` : "0%",
            transition: "width 1400ms cubic-bezier(.2,.7,.2,1) 250ms",
          }}
        />
        <div
          className="absolute top-[-4px] bottom-[-4px] w-[2px] bg-[#11161C]"
          style={{ left: `${thresholdPct}%` }}
          aria-hidden
        />
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* ScrollProgress: thin top bar + --scroll CSS variable for parallax.   */
/* ------------------------------------------------------------------ */
export function ScrollProgress() {
  useEffect(() => {
    let frame = 0;
    const update = () => {
      frame = 0;
      const root = document.documentElement;
      const max = root.scrollHeight - window.innerHeight;
      const p = max > 0 ? window.scrollY / max : 0;
      root.style.setProperty("--sp", p.toFixed(4));
      root.style.setProperty("--scroll", String(Math.round(window.scrollY)));
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, []);

  return <div className="scroll-progress" aria-hidden />;
}

/* ------------------------------------------------------------------ */
/* ScrollParallax: image drifts vertically and turns on Y as its       */
/* section passes through the viewport.                                */
/* ------------------------------------------------------------------ */
export function ScrollParallax({
  children,
  speed = 0.12,
  rotate = 14,
  className = "",
}: {
  children: ReactNode;
  speed?: number;
  rotate?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    let frame = 0;
    const update = () => {
      frame = 0;
      const rect = el.getBoundingClientRect();
      const vh = window.innerHeight;
      const offset = rect.top + rect.height / 2 - vh / 2; // 0 when centred
      const t = Math.max(-1, Math.min(1, offset / vh));
      el.style.transform = `perspective(1200px) translate3d(0, ${(offset * speed * -1).toFixed(1)}px, 0) rotateY(${(t * rotate * -1).toFixed(2)}deg)`;
    };
    const onScroll = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, [speed, rotate]);

  return (
    <div ref={ref} className={`will-change-transform ${className}`}>
      {children}
    </div>
  );
}
