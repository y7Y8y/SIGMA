import { type Computed, fail, isFiniteNumber } from "./common.js";

export interface PeriodInput {
  startValue: number;
  endValue: number;
  externalFlow: number;
}

export function timeWeightedReturn(periods: readonly PeriodInput[]): Computed<number> {
  if (periods.length === 0) {
    return fail("aucune sous-période");
  }
  let growth = 1;
  for (const p of periods) {
    if (!isFiniteNumber(p.startValue) || !isFiniteNumber(p.endValue) || !isFiniteNumber(p.externalFlow)) {
      return fail("valeur non numérique ou non finie");
    }
    if (p.startValue <= 0) {
      return fail("valeur de départ non positive dans une sous-période");
    }
    const endAfterFlow = p.endValue - p.externalFlow;
    if (endAfterFlow < 0) {
      return fail("valeur après flux négative : flux incohérent");
    }
    growth *= endAfterFlow / p.startValue;
  }
  return { ok: true, value: growth - 1 };
}

export interface CashFlow {
  time: number;
  amount: number;
}

function npv(cashFlows: readonly CashFlow[], rate: number): number {
  let total = 0;
  for (const cf of cashFlows) {
    total += cf.amount / Math.pow(1 + rate, cf.time);
  }
  return total;
}

export function moneyWeightedReturn(cashFlows: readonly CashFlow[]): Computed<number> {
  if (cashFlows.length < 2) {
    return fail("au moins deux flux requis");
  }
  for (const cf of cashFlows) {
    if (!isFiniteNumber(cf.amount) || !isFiniteNumber(cf.time) || cf.time < 0) {
      return fail("flux invalide");
    }
  }
  const hasOutflow = cashFlows.some((cf) => cf.amount < 0);
  const hasInflow = cashFlows.some((cf) => cf.amount > 0);
  if (!hasOutflow || !hasInflow) {
    return fail("flux d'un seul signe : MWR non calculable");
  }

  let low = -0.9999999;
  let high = 100;
  let fLow = npv(cashFlows, low);
  const fHigh = npv(cashFlows, high);
  if (fLow === 0) return { ok: true, value: low };
  if (fHigh === 0) return { ok: true, value: high };
  if (fLow * fHigh > 0) {
    return fail("pas de racine dans la plage de taux couverte");
  }

  for (let i = 0; i < 300; i++) {
    const mid = (low + high) / 2;
    const fMid = npv(cashFlows, mid);
    if (Math.abs(fMid) < 1e-12 || (high - low) / 2 < 1e-12) {
      return { ok: true, value: mid };
    }
    if (fLow * fMid < 0) {
      high = mid;
    } else {
      low = mid;
      fLow = fMid;
    }
  }
  return { ok: true, value: (low + high) / 2 };
}
