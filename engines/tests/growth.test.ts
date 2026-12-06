import { describe, expect, it } from "vitest";
import { annualGrowth, cagr } from "../src/formulas/growth.js";

describe("annualGrowth", () => {
  it("calcule une croissance simple", () => {
    const r = annualGrowth(110, 100);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.1, 12);
  });

  it("refuse une base nulle", () => {
    const r = annualGrowth(110, 0);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.reason).toContain("base nulle");
  });

  it("refuse une base négative", () => {
    const r = annualGrowth(110, -50);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.reason).toContain("non interprétable");
  });

  it("refuse une valeur non finie", () => {
    expect(annualGrowth(Number.NaN, 100).ok).toBe(false);
    expect(annualGrowth(110, Number.POSITIVE_INFINITY).ok).toBe(false);
  });
});

describe("cagr", () => {
  it("calcule un CAGR sur plusieurs années", () => {
    const r = cagr(100, 200, 5);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(Math.pow(2, 1 / 5) - 1, 12);
  });

  it("refuse une période non positive", () => {
    expect(cagr(100, 200, 0).ok).toBe(false);
  });

  it("refuse une base négative", () => {
    expect(cagr(-100, 200, 5).ok).toBe(false);
  });
});
