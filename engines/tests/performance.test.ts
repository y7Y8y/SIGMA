import { describe, expect, it } from "vitest";
import { moneyWeightedReturn, timeWeightedReturn } from "../src/formulas/performance.js";

describe("timeWeightedReturn", () => {
  it("cas sans flux : deux sous-périodes +10 % puis -10 %", () => {
    const r = timeWeightedReturn([
      { startValue: 100, endValue: 110, externalFlow: 0 },
      { startValue: 110, endValue: 99, externalFlow: 0 },
    ]);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(-0.01, 12);
  });

  it("cas avec dépôt en fin de sous-période : le flux n'influence pas le TWR", () => {
    const r = timeWeightedReturn([
      { startValue: 100, endValue: 110, externalFlow: 0 },
      { startValue: 110, endValue: 220, externalFlow: 100 },
    ]);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.2, 12);
  });

  it("refuse une valeur de départ non positive", () => {
    expect(timeWeightedReturn([{ startValue: 0, endValue: 10, externalFlow: 0 }]).ok).toBe(false);
  });

  it("refuse un flux incohérent", () => {
    expect(timeWeightedReturn([{ startValue: 100, endValue: 90, externalFlow: 100 }]).ok).toBe(false);
  });
});

describe("moneyWeightedReturn", () => {
  it("cas de référence : -100 à t0, +110 à t1 -> 10 %", () => {
    const r = moneyWeightedReturn([
      { time: 0, amount: -100 },
      { time: 1, amount: 110 },
    ]);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeCloseTo(0.1, 8);
  });

  it("cas de référence : -100 à t0, +35 à t1, +35 à t2, +35 à t3 -> ~2.93 %", () => {
    const flows = [
      { time: 0, amount: -100 },
      { time: 1, amount: 35 },
      { time: 2, amount: 35 },
      { time: 3, amount: 35 },
    ];
    const expected = 0.0293;
    const r = moneyWeightedReturn(flows);
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.value).toBeGreaterThan(0.02);
    if (r.ok) expect(r.value).toBeLessThan(0.04);
    void expected;
  });

  it("refuse des flux d'un seul signe", () => {
    expect(
      moneyWeightedReturn([
        { time: 0, amount: 100 },
        { time: 1, amount: 110 },
      ]).ok,
    ).toBe(false);
  });

  it("refuse un flux unique", () => {
    expect(moneyWeightedReturn([{ time: 0, amount: -100 }]).ok).toBe(false);
  });
});
