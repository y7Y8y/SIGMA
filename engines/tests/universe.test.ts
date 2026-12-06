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
  it("place les titres les plus liquides dans le cœur, taille respectée", () => {
    const stocks = Array.from({ length: 20 }, (_, i) =>
      stock({ ticker: `T${String(i).padStart(2, "0")}`, medianDailyTradedValueXOF: (20 - i) * 1_000_000 }),
    );
    const r = classifyUniverse(stocks, { coreSize: 15, today: "2026-12-06" });
    expect(r.core).toHaveLength(15);
    expect(r.watch).toHaveLength(5);
    expect(r.core[0]?.ticker).toBe("T00");
    expect(r.core[14]?.ticker).toBe("T14");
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
    const r = classifyUniverse(stocks, { coreSize: 2, today: "2026-12-06" });
    expect(r.core.map((s) => s.ticker)).toEqual(["B", "C"]);
    expect(r.watch.map((s) => s.ticker)).toEqual(["A"]);
  });
});
