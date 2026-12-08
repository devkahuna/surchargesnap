export function formatCentsUSD(cents: number, showPlus = false): string {
  const sign = cents < 0 ? "-" : showPlus && cents > 0 ? "+" : "";
  const abs = Math.abs(cents) / 100;
  return `${sign}$${abs.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatDims(d: { length_in: number; width_in: number; height_in: number } | null): string {
  if (!d) return "NO SCAN";
  return `${d.length_in.toFixed(1)} × ${d.width_in.toFixed(1)} × ${d.height_in.toFixed(1)} in`;
}

export function calcRoundedCubic(d: { length_in: number; width_in: number; height_in: number } | null): number | null {
  if (!d) return null;
  return Math.ceil(d.length_in) * Math.ceil(d.width_in) * Math.ceil(d.height_in);
}
