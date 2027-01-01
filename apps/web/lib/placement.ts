/** Immutable half-millimetre edits. Locked devices can only be unlocked. */
export function move<T extends { locked: boolean; x: number; y: number }>(
  p: T,
  axis: "x" | "y",
  value: number,
): T {
  if (p.locked || !Number.isFinite(value)) return p;
  return {
    ...p,
    [axis]: Math.max(0, Math.min(10000, Math.round(value * 2) / 2)),
  };
}
