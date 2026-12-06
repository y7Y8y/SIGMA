import { describe, expect, it } from "vitest";
import { dividendPerShare, dividendYield, earningsPerShare, payoutRatio } from "../src/formulas/perShare.js";

describe("earningsPerShare", () => {
  it("cas de référence : 25 Mds XOF pour 500 M actions = 50 XOF", () => {
    expect(earningsPerShare(25e9, 500e6)).toEqual({ ok: true, value: 50 });
  });

  it("refuse un nombre d'actions non positif", () => {
    expect(earningsPerShare(25e9, 0).ok).toBe(false);
  });
});

describe("dividendPerShare", () => {
  it("cas de référence : 10 Mds XOF pour 500 M actions = 20 XOF", () => {
    expect(dividendPerShare(10e9, 500e6)).toEqual({ ok: true, value: 20 });
  });
});

describe("payoutRatio", () => {
  it("cas de référence : 10 Mds distribués pour 25 Mds de résultat = 40 %", () => {
    const r = payoutRatio(10e9, 25e9);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.4, 12);
  });

  it("refuse un résultat non positif", () => {
    expect(payoutRatio(10e9, -5e9).ok).toBe(false);
    expect(payoutRatio(10e9, 0).ok).toBe(false);
  });
});

describe("dividendYield", () => {
  it("cas de référence : 20 XOF pour un cours de 400 XOF = 5 %", () => {
    const r = dividendYield(20, 400);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.05, 12);
  });

  it("refuse un cours non positif", () => {
    expect(dividendYield(20, 0).ok).toBe(false);
  });
});
