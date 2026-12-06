import { type Computed, fail, isFiniteNumber } from "./common.js";

export function earningsPerShare(netIncome: number, sharesOutstanding: number): Computed<number> {
  if (!isFiniteNumber(netIncome) || !isFiniteNumber(sharesOutstanding)) {
    return fail("valeur non numérique ou non finie");
  }
  if (sharesOutstanding <= 0) {
    return fail("nombre d'actions non positif");
  }
  return { ok: true, value: netIncome / sharesOutstanding };
}

export function dividendPerShare(totalDividend: number, sharesOutstanding: number): Computed<number> {
  if (!isFiniteNumber(totalDividend) || !isFiniteNumber(sharesOutstanding)) {
    return fail("valeur non numérique ou non finie");
  }
  if (sharesOutstanding <= 0) {
    return fail("nombre d'actions non positif");
  }
  return { ok: true, value: totalDividend / sharesOutstanding };
}

export function payoutRatio(dividends: number, netIncome: number): Computed<number> {
  if (!isFiniteNumber(dividends) || !isFiniteNumber(netIncome)) {
    return fail("valeur non numérique ou non finie");
  }
  if (netIncome <= 0) {
    return fail("résultat non positif : taux de distribution non interprétable");
  }
  if (dividends < 0) {
    return fail("dividendes négatifs");
  }
  return { ok: true, value: dividends / netIncome };
}

export function dividendYield(dividendPerShare: number, price: number): Computed<number> {
  if (!isFiniteNumber(dividendPerShare) || !isFiniteNumber(price)) {
    return fail("valeur non numérique ou non finie");
  }
  if (price <= 0) {
    return fail("cours non positif");
  }
  return { ok: true, value: dividendPerShare / price };
}
