export type Computed<T> = { ok: true; value: T } | { ok: false; reason: string };

export function fail<T>(reason: string): Computed<T> {
  return { ok: false, reason };
}

export function isFiniteNumber(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}
