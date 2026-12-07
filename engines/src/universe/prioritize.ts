export interface StockLiquidity {
  ticker: string;
  sharesOutstanding?: number | null;
  lastSession?: string | null;
  sessions?: number | null;
  windowSessions?: number | null;
  zeroVolumeSessions?: number | null;
  avgDailyTradedValueXOF?: number | null;
  medianDailyTradedValueXOF?: number | null;
}

export type Tier = "core" | "watch" | "inactive";

export interface PrioritizeOptions {
  /** Part (0 < x <= 1) des volumes du marché devant être couverte par le cœur. */
  coreCoverage?: number;
  today?: string;
  maxLastSessionAgeDays?: number;
  maxZeroVolumeRatio?: number;
  minWindowSessions?: number;
}

export interface ClassifiedStock extends StockLiquidity {
  tier: Tier;
  reasons: string[];
}

export interface UniverseClassification {
  core: ClassifiedStock[];
  watch: ClassifiedStock[];
  inactive: ClassifiedStock[];
}

const DAY_MS = 86_400_000;

function ageInDays(today: string, lastSession: string): number | null {
  const t = Date.parse(today);
  const l = Date.parse(lastSession);
  if (Number.isNaN(t) || Number.isNaN(l)) return null;
  return Math.round((t - l) / DAY_MS);
}

export function classifyUniverse(
  stocks: readonly StockLiquidity[],
  options: PrioritizeOptions = {},
): UniverseClassification {
  const coreCoverage = options.coreCoverage ?? 0.8;
  const maxZeroVolumeRatio = options.maxZeroVolumeRatio ?? 0.1;
  const minWindowSessions = options.minWindowSessions ?? 40;
  const maxLastSessionAgeDays = options.maxLastSessionAgeDays ?? 30;

  const classified: ClassifiedStock[] = stocks.map((stock) => {
    const reasons: string[] = [];
    const window = stock.windowSessions ?? null;
    const zero = stock.zeroVolumeSessions ?? null;
    const median = stock.medianDailyTradedValueXOF ?? null;

    if (median === null || window === null) {
      reasons.push("données de liquidité absentes : jamais devinées");
      return { ...stock, tier: "inactive", reasons };
    }

    if (window < minWindowSessions) {
      reasons.push(`historique trop court (${window} séances sur la fenêtre)`);
    }

    if (zero !== null && zero / window > maxZeroVolumeRatio) {
      reasons.push(`${zero}/${window} séances sans transaction sur la fenêtre`);
    }

    if (options.today && stock.lastSession) {
      const age = ageInDays(options.today, stock.lastSession);
      if (age !== null && age > maxLastSessionAgeDays) {
        reasons.push(`dernière séance il y a ${age} jours : titre décoté ou suspendu ?`);
      }
    }

    return reasons.length > 0
      ? { ...stock, tier: "inactive", reasons }
      : { ...stock, tier: "watch", reasons };
  });

  const active = classified
    .filter((s) => s.tier === "watch")
    .sort((a, b) => (b.medianDailyTradedValueXOF ?? 0) - (a.medianDailyTradedValueXOF ?? 0));

  const volumes = active.map((s) => Math.max(s.medianDailyTradedValueXOF ?? 0, 0));
  const totalVolume = volumes.reduce((sum, v) => sum + v, 0);
  let cumulative = 0;
  const coreCount =
    totalVolume > 0
      ? volumes.findIndex((v) => (cumulative += v) >= coreCoverage * totalVolume) + 1
      : 0;

  const coreTickers = new Set(active.slice(0, coreCount).map((s) => s.ticker));
  let coreVolume = 0;
  for (const stock of active) {
    if (coreTickers.has(stock.ticker)) {
      coreVolume += Math.max(stock.medianDailyTradedValueXOF ?? 0, 0);
      const coveragePct =
        totalVolume > 0 ? ((coreVolume / totalVolume) * 100).toFixed(1).replace(".", ",") : "0";
      stock.tier = "core";
      stock.reasons = [
        `liquidité médiane ${(stock.medianDailyTradedValueXOF ?? 0).toLocaleString("fr-FR")} XOF/jour : dans le cœur (couverture cumulée ${coveragePct} % des volumes du marché)`,
      ];
    }
  }

  return {
    core: classified.filter((s) => s.tier === "core"),
    watch: classified.filter((s) => s.tier === "watch"),
    inactive: classified.filter((s) => s.tier === "inactive"),
  };
}
