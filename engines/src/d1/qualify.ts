export type SourceAuthority = "official" | "aggregator" | "unsourced";

export interface DataSource {
  name: string;
  authority: SourceAuthority;
  url?: string;
  publishedAt?: string;
  acquiredAt: string;
}

export interface DataRecord {
  id: string;
  concept: string;
  period: {
    end: string;
    type: "FY" | "H1" | "Q1" | "Q3";
  };
  value: number | null;
  unit: string;
  currency: string;
  source: DataSource;
}

export type QualificationStatus = "usable" | "usable_with_reserves" | "not_usable";

export interface Check {
  name: string;
  passed: boolean;
  blocking: boolean;
  detail: string;
}

export interface Qualification {
  status: QualificationStatus;
  checks: Check[];
  reasons: string[];
}

export interface QualifyOptions {
  now?: string;
  maxAgeDays?: number;
  allowedCurrencies?: readonly string[];
  plausibility?: (value: number) => boolean;
}

const DAY_MS = 86_400_000;

function daysBetween(isoA: string, isoB: string): number | null {
  const a = Date.parse(isoA);
  const b = Date.parse(isoB);
  if (Number.isNaN(a) || Number.isNaN(b)) return null;
  return (a - b) / DAY_MS;
}

export function qualify(record: DataRecord, options: QualifyOptions = {}): Qualification {
  const checks: Check[] = [];
  const reasons: string[] = [];
  let hasReserve = false;

  checks.push({
    name: "completeness",
    passed: record.id !== "" && record.concept !== "" && record.period.end !== "" && record.source.acquiredAt !== "",
    blocking: true,
    detail: "identifiant, concept, fin de période et date d'acquisition requis",
  });
  checks.push({
    name: "completeness-value",
    passed: record.value !== null,
    blocking: true,
    detail: "valeur requise (une absence est explicite, jamais inventée)",
  });
  if (record.value === null) {
    reasons.push("valeur absente : donnée non utilisable");
  }

  if (record.value !== null && !Number.isFinite(record.value)) {
    checks.push({ name: "numeric-plausibility", passed: false, blocking: true, detail: "valeur non finie" });
    reasons.push("valeur non finie : donnée non utilisable");
  } else if (record.value !== null && options.plausibility) {
    const plausible = options.plausibility(record.value);
    checks.push({
      name: "numeric-plausibility",
      passed: plausible,
      blocking: false,
      detail: "contrôle de plausibilité du dictionnaire",
    });
    if (!plausible) {
      hasReserve = true;
      reasons.push("valeur hors plausibilité : à examiner avant usage");
    }
  }

  if (options.maxAgeDays !== undefined) {
    const reference = options.now ?? record.source.acquiredAt;
    const age = daysBetween(reference, record.source.publishedAt ?? record.source.acquiredAt);
    if (age === null) {
      checks.push({ name: "freshness", passed: false, blocking: false, detail: "date illisible" });
      hasReserve = true;
      reasons.push("date de publication illisible : fraîcheur invérifiable");
    } else if (age > options.maxAgeDays) {
      checks.push({
        name: "freshness",
        passed: false,
        blocking: false,
        detail: `donnée datée de ${Math.round(age)} jours (seuil ${options.maxAgeDays})`,
      });
      hasReserve = true;
      reasons.push("donnée potentiellement périmée : réserve d'usage");
    } else {
      checks.push({ name: "freshness", passed: true, blocking: false, detail: "fraîcheur dans le seuil" });
    }
  }

  if (options.allowedCurrencies && options.allowedCurrencies.length > 0) {
    const allowed = options.allowedCurrencies.includes(record.currency);
    checks.push({
      name: "unit-consistency",
      passed: allowed && record.unit !== "",
      blocking: true,
      detail: `devise ${record.currency} vs dictionnaire [${options.allowedCurrencies.join(", ")}]`,
    });
    if (!allowed) reasons.push(`devise ${record.currency} hors périmètre du dictionnaire`);
    if (record.unit === "") reasons.push("unité absente");
  } else if (record.unit === "") {
    checks.push({ name: "unit-consistency", passed: false, blocking: true, detail: "unité absente" });
    reasons.push("unité absente");
  }

  if (record.source.authority === "unsourced") {
    checks.push({ name: "source-authority", passed: false, blocking: true, detail: "source non identifiable" });
    reasons.push("source non identifiable : donnée rejetée");
  } else if (record.source.authority === "aggregator") {
    checks.push({
      name: "source-authority",
      passed: true,
      blocking: false,
      detail: "source secondaire : recoupement recommandé",
    });
    hasReserve = true;
    reasons.push("source secondaire : recoupement avec une source officielle recommandé");
  } else {
    checks.push({ name: "source-authority", passed: true, blocking: false, detail: "source officielle" });
  }

  const blockingFailed = checks.some((c) => !c.passed && c.blocking);
  const status: QualificationStatus = blockingFailed
    ? "not_usable"
    : hasReserve
      ? "usable_with_reserves"
      : "usable";

  return { status, checks, reasons };
}
