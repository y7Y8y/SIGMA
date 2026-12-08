import { type DataRecord, type Qualification, qualify } from "./d1/qualify.js";

export interface StatementCheck {
  id: string;
  pass: boolean;
  detail: string;
}

export interface StatementConfidence {
  score: number;
  level: string;
  reasons: string[];
}

export interface StatementValue {
  id: string;
  concept: string;
  value: number;
  priorYear?: number;
  unit: string;
  valueUsd?: number;
  unitUsd?: string;
  sourceRef?: { page: number };
  confidence?: StatementConfidence | null;
  checks?: StatementCheck[] | null;
}

export interface NotEvaluated {
  id: string;
  concept: string;
  status: string;
  reason: string;
}

export interface DocumentProvenance {
  url?: string;
  sha256?: string;
  publishedAt?: string;
  acquiredAt?: string;
}

export interface StatementRecord {
  year: number;
  periodEnd: string;
  document: string;
  provenance: DocumentProvenance;
  extraction: { found: number; total: number; rate: string; date: string };
  verification: unknown;
  values: StatementValue[];
  notEvaluated: NotEvaluated[];
}

export interface ShareDerivation {
  year: number;
  periodEnd: string;
  derivedShares?: number | null;
  splitFactorApplied?: number | null;
  adjustedShares?: number | null;
  ratioVsReferential?: number | null;
  status: string;
  reasons: string[];
}

export interface ShareVerification {
  referentialShares: number | null;
  status: string;
  reasons: string[];
  derivations: ShareDerivation[];
}

export interface CompanyMarket {
  lastClose: number;
  lastDate: string;
  prevClose?: number | null;
  changePct?: number | null;
  windowHigh: number;
  windowLow: number;
  windowSessions: number;
}

export interface CompanyValuation {
  epsYear: number | null;
  epsPublished: number | null;
  epsAdjusted: number | null;
  indicativePER: number | null;
  reason: string | null;
}

export interface MarketIndexPoint {
  indice: string;
  fermeture: number;
  variationPct: number | null;
  date: string;
}

export interface MarketMeta {
  window: { first: string; last: string };
  indices: MarketIndexPoint[];
  source: { name: string; url: string; authority: string };
  rights: string;
}

export interface DatasetCompany {
  ticker: string;
  tier: "core" | "watch" | "inactive";
  name: string | null;
  medianDailyTradedValueXOF: number | null;
  records: StatementRecord[];
  market?: CompanyMarket | null;
  shares?: ShareVerification | null;
  valuation?: CompanyValuation | null;
}

export interface Dataset {
  generatedAt: string;
  companies: DatasetCompany[];
  marketMeta?: MarketMeta | null;
}

export function indicativePer(
  close: number | null | undefined,
  epsAdjusted: number | null | undefined,
): number | null {
  if (
    close === null || close === undefined || !Number.isFinite(close) || close <= 0 ||
    epsAdjusted === null || epsAdjusted === undefined || !Number.isFinite(epsAdjusted) || epsAdjusted <= 0
  ) {
    return null;
  }
  return close / epsAdjusted;
}

export function isHumanVerified(verification: unknown): boolean {
  return (
    typeof verification === "object" &&
    verification !== null &&
    (verification as { status?: string }).status === "human_verified"
  );
}

function currencyOf(unit: string): string {
  return unit.includes("USD") ? "USD" : "XOF";
}

export function toDataRecord(company: DatasetCompany, record: StatementRecord, value: StatementValue): DataRecord {
  return {
    id: value.id,
    concept: value.concept,
    period: { end: record.periodEnd, type: "FY" },
    value: value.value,
    unit: value.unit,
    currency: currencyOf(value.unit),
    source: {
      name: record.document,
      authority: "official",
      ...(record.provenance.url === undefined ? {} : { url: record.provenance.url }),
      ...(record.provenance.publishedAt === undefined
        ? {}
        : { publishedAt: record.provenance.publishedAt }),
      acquiredAt: record.provenance.acquiredAt ?? record.extraction.date,
    },
  };
}

export function qualifyStatement(
  company: DatasetCompany,
  record: StatementRecord,
  value: StatementValue,
  options: { now?: string; maxAgeDays?: number } = {},
): Qualification {
  return qualify(toDataRecord(company, record, value), {
    allowedCurrencies: ["XOF", "USD"],
    ...options,
  });
}

export interface Coverage {
  companies: number;
  companiesExtracted: number;
  records: number;
  values: number;
  nonEvaluated: number;
  highConfidence: number;
  humanVerified: number;
  extractionRate: number;
}

export function coverage(dataset: Dataset): Coverage {
  let records = 0;
  let values = 0;
  let nonEvaluated = 0;
  let highConfidence = 0;
  let humanVerified = 0;
  let found = 0;
  let total = 0;
  for (const company of dataset.companies) {
    for (const record of company.records) {
      records += 1;
      found += record.extraction.found;
      total += record.extraction.total;
      values += record.values.length;
      nonEvaluated += record.notEvaluated.length;
      highConfidence += record.values.filter((v) => v.confidence?.level === "high").length;
      if (isHumanVerified(record.verification)) humanVerified += 1;
    }
  }
  const companiesExtracted = dataset.companies.filter((c) => c.records.length > 0).length;
  return {
    companies: dataset.companies.length,
    companiesExtracted,
    records,
    values,
    nonEvaluated,
    highConfidence,
    humanVerified,
    extractionRate: total > 0 ? found / total : 0,
  };
}
