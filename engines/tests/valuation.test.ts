import { describe, expect, it } from "vitest";
import { currentRatio, netDebtToEbitda, priceToBook, priceToEarnings, priceToSales } from "../src/formulas/valuation.js";

describe("priceToEarnings", () => {
  it("cas de référence : cours 400 XOF, BPA 50 XOF -> 8", () => {
    expect(priceToEarnings(400, 50)).toEqual({ ok: true, value: 8 });
  });

  it("refuse un BPA négatif (non interprétable)", () => {
    const r = priceToEarnings(400, -50);
    expect(r.ok).toBe(false);
  });
});

describe("priceToBook", () => {
  it("cas de référence : 1000 Mds XOF de fonds propres, 500 M actions (BVPS 2000 XOF), cours 400 -> 0.2", () => {
    const r = priceToBook(400, 1000e9, 500e6);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.2, 12);
  });
});

describe("priceToSales", () => {
  it("cas de référence : 500 Mds XOF de CA, 500 M actions, cours 400 -> 0.4", () => {
    const r = priceToSales(400, 500e9, 500e6);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.4, 12);
  });
});

describe("netDebtToEbitda", () => {
  it("cas de référence : dette nette 120 Mds, EBITDA 60 Mds -> 2", () => {
    expect(netDebtToEbitda(120e9, 60e9)).toEqual({ ok: true, value: 2 });
  });

  it("accepte une dette nette négative (trésorerie nette)", () => {
    expect(netDebtToEbitda(-10e9, 60e9).ok).toBe(true);
  });

  it("refuse un EBITDA nul", () => {
    expect(netDebtToEbitda(120e9, 0).ok).toBe(false);
  });
});

describe("currentRatio", () => {
  it("cas de référence : actif courant 150, passif courant 100 -> 1.5", () => {
    expect(currentRatio(150e9, 100e9)).toEqual({ ok: true, value: 1.5 });
  });
});
