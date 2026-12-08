import { describe, expect, it } from "vitest";
import {
  type Dataset,
  type DatasetCompany,
  type StatementRecord,
  type StatementValue,
  coverage,
  indicativePer,
  isHumanVerified,
  qualifyStatement,
  toDataRecord,
} from "../src/dataset.js";

function value(overrides: Partial<StatementValue> = {}): StatementValue {
  return {
    id: "SNTS-revenue-2025",
    concept: "revenue",
    value: 306786,
    unit: "M XOF",
    confidence: { score: 1, level: "high", reasons: ["label-unique:pass"] },
    checks: [{ id: "label-unique", pass: true, detail: "1 ligne(s)" }],
    ...overrides,
  };
}

function record(overrides: Partial<StatementRecord> = {}): StatementRecord {
  return {
    year: 2025,
    periodEnd: "2025-12-31",
    document: "SNTS-FY2025-FR",
    provenance: {
      url: "https://www.brvm.org/exemple.pdf",
      sha256: "ab12",
      publishedAt: "2026-05-20",
      acquiredAt: "2026-12-07",
    },
    extraction: { found: 11, total: 11, rate: "100%", date: "2026-12-07" },
    verification: "agent_extracted",
    values: [value()],
    notEvaluated: [],
    ...overrides,
  };
}

function company(overrides: Partial<DatasetCompany> = {}): DatasetCompany {
  return {
    ticker: "SNTS",
    tier: "core",
    name: "Sonatel",
    medianDailyTradedValueXOF: 851874210,
    records: [record()],
    ...overrides,
  };
}

describe("dataset (P1 — données réelles dans le site)", () => {
  it("convertit une valeur extraite en DataRecord officielle et traçable", () => {
    const r = toDataRecord(company(), record(), value());
    expect(r.id).toBe("SNTS-revenue-2025");
    expect(r.currency).toBe("XOF");
    expect(r.period).toEqual({ end: "2025-12-31", type: "FY" });
    expect(r.source.authority).toBe("official");
    expect(r.source.url).toBe("https://www.brvm.org/exemple.pdf");
    expect(r.source.acquiredAt).toBe("2026-12-07");
  });

  it("mappe l'unité USD vers la devise USD pour le contrôle du dictionnaire D1", () => {
    const v = value({ unit: "k USD", valueUsd: 500 });
    const r = toDataRecord(company(), record(), v);
    expect(r.currency).toBe("USD");
  });

  it("qualifie une valeur officielle récente comme usable (D1 réel)", () => {
    const q = qualifyStatement(company(), record(), value(), { now: "2026-12-07", maxAgeDays: 400 });
    expect(q.status).toBe("usable");
    expect(q.reasons).toHaveLength(0);
  });

  it("dégrade en réserve une valeur dont la publication est ancienne (D1 freshness)", () => {
    const rec = record({ provenance: { publishedAt: "2024-06-01", acquiredAt: "2026-12-07" } });
    const q = qualifyStatement(company(), rec, value(), { now: "2026-12-07", maxAgeDays: 400 });
    expect(q.status).toBe("usable_with_reserves");
    expect(q.reasons.some((r) => r.includes("périm"))).toBe(true);
  });

  it("n'évalue jamais un concept absent : les non évalués sont comptés, pas devinés", () => {
    const rec = record({ notEvaluated: [{ id: "X", concept: "dividend_per_share", status: "non évalué", reason: "absent" }] });
    const c = coverage({ generatedAt: "2026-12-07", companies: [company({ records: [rec] })] });
    expect(c.nonEvaluated).toBe(1);
    expect(c.values).toBe(1);
    expect(c.extractionRate).toBe(1);
  });

  it("mesure la couverture : taux d'extraction, confiance high, vérification humaine", () => {
    const two = company({
      records: [
        record({ extraction: { found: 11, total: 11, rate: "100%", date: "2026-12-07" } }),
        record({ year: 2024, periodEnd: "2024-12-31", extraction: { found: 8, total: 10, rate: "80%", date: "2026-12-07" }, verification: { status: "human_verified", date: "2026-12-07" } }),
      ],
    });
    const c = coverage({ generatedAt: "2026-12-07", companies: [two, company({ ticker: "BOAC", records: [] })] });
    expect(c.companies).toBe(2);
    expect(c.companiesExtracted).toBe(1);
    expect(c.records).toBe(2);
    expect(c.values).toBe(2);
    expect(c.highConfidence).toBe(2);
    expect(c.humanVerified).toBe(1);
    expect(c.extractionRate).toBeCloseTo(19 / 21);
  });

  it("tolère une valeur d'ancien format sans confiance ni checks : pas de crash, pas de confiance haute", () => {
    const legacy: Partial<StatementValue> = {
      id: "SNTS-revenue-2025",
      concept: "revenue",
      value: 306786,
      unit: "M XOF",
    };
    const rec = record({ values: [legacy as StatementValue, value()] });
    const c = coverage({ generatedAt: "2026-12-07", companies: [company({ records: [rec] })] });
    expect(c.values).toBe(2);
    expect(c.highConfidence).toBe(1);
    expect(c.nonEvaluated).toBe(0);
  });

  it("calcule un P/E indicatif uniquement sur des entrées finies et positives", () => {
    expect(indicativePer(4000, 342)).toBeCloseTo(4000 / 342);
    expect(indicativePer(null, 342)).toBeNull();
    expect(indicativePer(4000, null)).toBeNull();
    expect(indicativePer(4000, 0)).toBeNull();
    expect(indicativePer(4000, -342)).toBeNull();
    expect(indicativePer(Number.NaN, 342)).toBeNull();
  });

  it("tolère une entreprise sans bloc marché, actions ou valorisation (dataset partiel)", () => {
    const partial = company({ market: null, shares: null, valuation: null });
    expect(partial.valuation?.indicativePER ?? null).toBeNull();
    expect(partial.market?.lastClose ?? null).toBeNull();
    expect(partial.shares?.status ?? "not_derivable").toBe("not_derivable");
  });

  it("distingue vérification humaine et réserve agent_extracted", () => {
    expect(isHumanVerified({ status: "human_verified" })).toBe(true);
    expect(isHumanVerified("agent_extracted — réserve")).toBe(false);
    expect(isHumanVerified(null)).toBe(false);
  });
});
