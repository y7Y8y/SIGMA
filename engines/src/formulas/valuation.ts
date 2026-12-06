import { type Computed, fail, isFiniteNumber } from "./common.js";

function ratio(numerator: number, denominator: number, label: string): Computed<number> {
  if (!isFiniteNumber(numerator) || !isFiniteNumber(denominator)) {
    return fail("valeur non numérique ou non finie");
  }
  if (denominator === 0) {
    return fail(`dénominateur nul : ${label} non calculable`);
  }
  if (denominator < 0) {
    return fail(`dénominateur négatif : ${label} non interprétable`);
  }
  return { ok: true, value: numerator / denominator };
}

export function priceToEarnings(price: number, eps: number): Computed<number> {
  if (!isFiniteNumber(price) || !isFiniteNumber(eps)) {
    return fail("valeur non numérique ou non finie");
  }
  if (price < 0) {
    return fail("cours négatif");
  }
  return ratio(price, eps, "P/E");
}

export function priceToBook(price: number, bookValue: number, sharesOutstanding: number): Computed<number> {
  if (!isFiniteNumber(price) || !isFiniteNumber(bookValue) || !isFiniteNumber(sharesOutstanding)) {
    return fail("valeur non numérique ou non finie");
  }
  if (price < 0) {
    return fail("cours négatif");
  }
  return ratio(price, bookValue / sharesOutstanding, "P/B");
}

export function priceToSales(price: number, revenue: number, sharesOutstanding: number): Computed<number> {
  if (!isFiniteNumber(price) || !isFiniteNumber(revenue) || !isFiniteNumber(sharesOutstanding)) {
    return fail("valeur non numérique ou non finie");
  }
  if (price < 0) {
    return fail("cours négatif");
  }
  return ratio(price, revenue / sharesOutstanding, "P/S");
}

export function netDebtToEbitda(netDebt: number, ebitda: number): Computed<number> {
  if (!isFiniteNumber(netDebt) || !isFiniteNumber(ebitda)) {
    return fail("valeur non numérique ou non finie");
  }
  return ratio(netDebt, ebitda, "dette nette / EBITDA");
}

export function currentRatio(currentAssets: number, currentLiabilities: number): Computed<number> {
  if (!isFiniteNumber(currentAssets) || !isFiniteNumber(currentLiabilities)) {
    return fail("valeur non numérique ou non finie");
  }
  return ratio(currentAssets, currentLiabilities, "ratio de liquidité");
}
