import { describe, expect, it } from "vitest";
import { classifyUniverse, type StockLiquidity } from "../src/universe/prioritize.js";

function stock(overrides: Partial<StockLiquidity> = {}): StockLiquidity {
  return {
    ticker: "TST",
    windowSessions: 63,
    zeroVolumeSessions: 0,
    medianDailyTradedValueXOF: 10_000_000,
    lastSession: "2026-12-04",
    ...overrides,
  };
}

describe("classifyUniverse", () => {
  it("le cœur est le plus petit ensemble couvrant 80 % des volumes", () => {
    const stocks = [
      stock({ ticker: "T1", medianDailyTradedValueXOF: 45_000_000 }),
      stock({ ticker: "T2", medianDailyTradedValueXOF: 30_000_000 }),
      stock({ ticker: "T3", medianDailyTradedValueXOF: 15_000_000 }),
      stock({ ticker: "T4", medianDailyTradedValueXOF: 10_000_000 }),
    ];
    const r = classifyUniverse(stocks, { today: "2026-12-06" });
    expect(r.core.map((s) => s.ticker)).toEqual(["T1", "T2", "T3"]);
    expect(r.watch.map((s) => s.ticker)).toEqual(["T4"]);
    expect(r.core[2]?.reasons[0]).toContain("90,0 %");
  });

  it("un titre dominant forme à lui seul le cœur", () => {
    const stocks = [
      stock({ ticker: "BIG", medianDailyTradedValueXOF: 100_000_000 }),
      stock({ ticker: "S1", medianDailyTradedValueXOF: 1_000_000 }),
      stock({ ticker: "S2", medianDailyTradedValueXOF: 1_000_000 }),
    ];
    const r = classifyUniverse(stocks, { today: "2026-12-06" });
    expect(r.core.map((s) => s.ticker)).toEqual(["BIG"]);
    expect(r.watch.map((s) => s.ticker)).toEqual(["S1", "S2"]);
  });

  it("la couverture cible est paramétrable", () => {
    const stocks = [
      stock({ ticker: "T1", medianDailyTradedValueXOF: 45_000_000 }),
      stock({ ticker: "T2", medianDailyTradedValueXOF: 30_000_000 }),
      stock({ ticker: "T3", medianDailyTradedValueXOF: 15_000_000 }),
      stock({ ticker: "T4", medianDailyTradedValueXOF: 10_000_000 }),
    ];
    const r = classifyUniverse(stocks, { coreCoverage: 0.5, today: "2026-12-06" });
    expect(r.core.map((s) => s.ticker)).toEqual(["T1", "T2"]);
    expect(r.watch.map((s) => s.ticker)).toEqual(["T3", "T4"]);
  });

  it("aucun volume mesurable : cœur vide, titres actifs en watch", () => {
    const r = classifyUniverse(
      [
        stock({ ticker: "Z1", medianDailyTradedValueXOF: 0 }),
        stock({ ticker: "Z2", medianDailyTradedValueXOF: 0 }),
      ],
      { today: "2026-12-06" },
    );
    expect(r.core).toHaveLength(0);
    expect(r.watch.map((s) => s.ticker)).toEqual(["Z1", "Z2"]);
  });

  it("déclasse un titre à trop nombreuses séances sans transaction", () => {
    const r = classifyUniverse(
      [
        stock({ ticker: "LIQ" }),
        stock({ ticker: "ILL", zeroVolumeSessions: 40, medianDailyTradedValueXOF: 999_999_999 }),
      ],
      { today: "2026-12-06" },
    );
    expect(r.inactive.map((s) => s.ticker)).toContain("ILL");
    expect(r.core.map((s) => s.ticker)).toContain("LIQ");
    expect(r.inactive.find((s) => s.ticker === "ILL")?.reasons.some((x) => x.includes("sans transaction"))).toBe(true);
  });

  it("déclasse un titre dont la dernière séance est trop ancienne", () => {
    const r = classifyUniverse(
      [
        stock({ ticker: "LIVE" }),
        stock({ ticker: "DEAD", lastSession: "2026-05-01", medianDailyTradedValueXOF: 999_999_999 }),
      ],
      { today: "2026-12-06" },
    );
    expect(r.inactive.map((s) => s.ticker)).toContain("DEAD");
    expect(r.inactive.find((s) => s.ticker === "DEAD")?.reasons.some((x) => x.includes("décoté"))).toBe(true);
  });

  it("déclasse un historique trop court", () => {
    const r = classifyUniverse([stock({ ticker: "NEW", windowSessions: 25, zeroVolumeSessions: 0 })], {
      today: "2026-12-06",
    });
    expect(r.inactive.map((s) => s.ticker)).toContain("NEW");
  });

  it("refuse de classer sans données : jamais devinées", () => {
    const r = classifyUniverse([stock({ ticker: "VOID", windowSessions: null, medianDailyTradedValueXOF: null })], {
      today: "2026-12-06",
    });
    expect(r.inactive.map((s) => s.ticker)).toContain("VOID");
    expect(r.inactive[0]?.reasons[0]).toContain("jamais devinées");
  });

  it("trie le cœur par liquidité médiane décroissante", () => {
    const stocks = [
      stock({ ticker: "A", medianDailyTradedValueXOF: 100 }),
      stock({ ticker: "B", medianDailyTradedValueXOF: 300 }),
      stock({ ticker: "C", medianDailyTradedValueXOF: 200 }),
    ];
    const r = classifyUniverse(stocks, { today: "2026-12-06" });
    expect(r.core.map((s) => s.ticker)).toEqual(["B", "C"]);
    expect(r.watch.map((s) => s.ticker)).toEqual(["A"]);
  });
});
