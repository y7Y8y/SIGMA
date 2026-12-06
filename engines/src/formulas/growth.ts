import { type Computed, fail, isFiniteNumber } from "./common.js";

export function annualGrowth(current: number, previous: number): Computed<number> {
  if (!isFiniteNumber(current) || !isFiniteNumber(previous)) {
    return fail("valeur non numérique ou non finie");
  }
  if (previous === 0) {
    return fail("base nulle : croissance non calculable");
  }
  if (previous < 0) {
    return fail("base négative : croissance non interprétable");
  }
  return { ok: true, value: current / previous - 1 };
}

export function cagr(startValue: number, endValue: number, years: number): Computed<number> {
  if (!isFiniteNumber(startValue) || !isFiniteNumber(endValue) || !isFiniteNumber(years)) {
    return fail("valeur non numérique ou non finie");
  }
  if (years <= 0) {
    return fail("période non positive");
  }
  if (startValue <= 0 || endValue < 0) {
    return fail("base non positive : CAGR non interprétable");
  }
  return { ok: true, value: Math.pow(endValue / startValue, 1 / years) - 1 };
}
