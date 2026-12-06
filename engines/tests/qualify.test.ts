import { describe, expect, it } from "vitest";
import { type DataRecord, qualify } from "../src/d1/qualify.js";

function record(overrides: Partial<DataRecord> = {}): DataRecord {
  return {
    id: "EPS-ETIT-2025",
    concept: "earnings_per_share",
    period: { end: "2025-12-31", type: "FY" },
    value: 50,
    unit: "XOF/share",
    currency: "XOF",
    source: {
      name: "Rapport annuel émetteur",
      authority: "official",
      publishedAt: "2026-03-31",
      acquiredAt: "2026-04-02",
    },
    ...overrides,
  };
}

describe("qualify (D1)", () => {
  it("qualifie une donnée complète et officielle comme usable", () => {
    const q = qualify(record(), { now: "2026-06-01", maxAgeDays: 365 });
    expect(q.status).toBe("usable");
    expect(q.reasons).toHaveLength(0);
  });

  it("refuse une valeur absente : jamais inventée", () => {
    const q = qualify(record({ value: null }), { now: "2026-06-01", maxAgeDays: 365 });
    expect(q.status).toBe("not_usable");
    expect(q.reasons.some((r) => r.includes("absente"))).toBe(true);
  });

  it("signale une donnée périmée en réserve sans la rejeter", () => {
    const q = qualify(record({ source: { name: "s", authority: "official", publishedAt: "2024-03-31", acquiredAt: "2026-04-02" } }), {
      now: "2026-06-01",
      maxAgeDays: 365,
    });
    expect(q.status).toBe("usable_with_reserves");
    expect(q.reasons.some((r) => r.includes("périmée"))).toBe(true);
  });

  it("refuse une devise hors dictionnaire", () => {
    const q = qualify(record({ currency: "EUR" }), { allowedCurrencies: ["XOF"] });
    expect(q.status).toBe("not_usable");
    expect(q.reasons.some((r) => r.includes("EUR"))).toBe(true);
  });

  it("refuse une source non identifiable", () => {
    const q = qualify(record({ source: { name: "?", authority: "unsourced", acquiredAt: "2026-04-02" } }));
    expect(q.status).toBe("not_usable");
  });

  it("met une réserve pour une source secondaire", () => {
    const q = qualify(record({ source: { name: "agrégateur", authority: "aggregator", acquiredAt: "2026-04-02" } }));
    expect(q.status).toBe("usable_with_reserves");
  });

  it("applique le contrôle de plausibilité du dictionnaire", () => {
    const q = qualify(record({ value: -50 }), { plausibility: (v) => v >= 0 });
    expect(q.status).toBe("usable_with_reserves");
    expect(q.reasons.some((r) => r.includes("plausibilité"))).toBe(true);
  });

  it("refuse une valeur non finie", () => {
    const q = qualify(record({ value: Number.POSITIVE_INFINITY }));
    expect(q.status).toBe("not_usable");
  });
});
