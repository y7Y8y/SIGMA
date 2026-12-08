import { useMemo, useState } from "react";
import {
  coverage,
  isHumanVerified,
  qualifyStatement,
  type Dataset,
  type DatasetCompany,
  type StatementRecord,
  type StatementValue,
} from "@sigma/engines";
import { timeWeightedReturn } from "@sigma/engines";

function fmtDec(n: number | null | undefined, digits = 2): string {
  if (n === null || n === undefined) return "—";
  return n.toLocaleString("fr-FR", { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function changeBadge(changePct: number | null | undefined) {
  if (changePct === null || changePct === undefined) return null;
  const cls = changePct > 0 ? "chg-up" : changePct < 0 ? "chg-down" : "chg-flat";
  const sign = changePct > 0 ? "+" : "";
  return (
    <span className={`chg ${cls}`}>
      {sign}
      {fmtDec(changePct)} %
    </span>
  );
}

function sharesBadge(company: DatasetCompany) {
  const shares = company.shares;
  if (!shares) return null;
  const label =
    {
      consistent: "actions : recoupées",
      reserve: "actions : réserve",
      mismatch: "actions : écart référentiel",
      not_derivable: "actions : non recoupées",
    }[shares.status] ?? "actions : non recoupées";
  const cls =
    {
      consistent: "badge-verified",
      reserve: "badge-reserve",
      mismatch: "badge-mismatch",
      not_derivable: "badge-reserve",
    }[shares.status] ?? "badge-reserve";
  return (
    <span
      className={`badge ${cls}`}
      title={shares.reasons.join(" ; ") || "dérivation BPA ÷ résultat, recoupée au référentiel"}
    >
      {label}
    </span>
  );
}
import datasetJson from "./data/dataset.json";

const dataset = datasetJson as unknown as Dataset;

const TIER_LABEL: Record<DatasetCompany["tier"], string> = {
  core: "cœur",
  watch: "surveillance",
  inactive: "inactif",
};

function fmt(n: number | null | undefined): string {
  if (n === null || n === undefined) return "—";
  return n.toLocaleString("fr-FR");
}

function verificationBadge(record: StatementRecord) {
  if (isHumanVerified(record.verification)) {
    return <span className="badge badge-verified">vérifié humain</span>;
  }
  return <span className="badge badge-reserve">réserve agent</span>;
}

function d1Badge(company: DatasetCompany, record: StatementRecord, value: StatementValue) {
  const q = qualifyStatement(company, record, value);
  const label = { usable: "D1 : utilisable", usable_with_reserves: "D1 : réserve", not_usable: "D1 : non utilisable" }[
    q.status
  ];
  return (
    <span className={`badge d1-${q.status}`} title={q.reasons.join(" ; ") || "aucune réserve"}>
      {label}
    </span>
  );
}

function EngineStatus() {
  const smoke = timeWeightedReturn([{ startValue: 100, endValue: 110, externalFlow: 0 }]);
  const engines = [
    { name: "Formules financières (croissance, BPA, ratios, TWR/MWR)", status: "Opérationnel", tested: true },
    { name: "D1 — qualification des données (appliquée aux extractions réelles)", status: "Opérationnel", tested: true },
    { name: "D2 — qualité de l'entreprise", status: "À venir (Phase 5)", tested: false },
    { name: "D3 — valorisation", status: "À venir (Phase 5)", tested: false },
    { name: "D4 — risques", status: "À venir (Phase 5)", tested: false },
    { name: "D5 — adéquation portefeuille", status: "À venir (Phase 5)", tested: false },
    { name: "Decision Engine", status: "À venir (Phase 6)", tested: false },
  ];
  return (
    <section className="space" aria-labelledby="engines-title">
      <h2 id="engines-title">État du système</h2>
      <p className="mission">
        Socle v0.1 — moteur TWR vérifié au chargement :{" "}
        {smoke.ok ? `+${(smoke.value * 100).toFixed(0)} % sur le cas de test interne` : "échec du test interne"}
      </p>
      <ul className="engines">
        {engines.map((e) => (
          <li key={e.name}>
            <span className={e.tested ? "ok" : "todo"}>{e.status}</span>
            {e.name}
          </li>
        ))}
      </ul>
    </section>
  );
}

function Overview() {
  const cov = useMemo(() => coverage(dataset), []);
  const kpis = [
    { label: "Émetteurs extraits", value: `${cov.companiesExtracted} / ${cov.companies}` },
    { label: "Exercices extraits", value: fmt(cov.records) },
    { label: "Concepts évalués", value: fmt(cov.values) },
    { label: "Taux d'extraction", value: `${(cov.extractionRate * 100).toFixed(0)} %` },
    { label: "Confiance haute", value: fmt(cov.highConfidence) },
    { label: "Vérifiés humains", value: fmt(cov.humanVerified) },
    { label: "Non évalués", value: fmt(cov.nonEvaluated) },
  ];
  return (
    <section className="space" aria-labelledby="overview-title">
      <h2 id="overview-title">Couverture des données</h2>
      <p className="mission">
        Extractions des états financiers publiés sur brvm.org — jeu de données du {dataset.generatedAt}. Toute valeur
        porte sa confiance, ses contrôles et sa qualification D1 ; les concepts absents des documents restent « non
        évalué », jamais devinés.
      </p>
      <div className="kpis">
        {kpis.map((k) => (
          <div className="kpi" key={k.label}>
            <span className="kpi-value">{k.value}</span>
            <span className="kpi-label">{k.label}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

function Companies() {
  const [selected, setSelected] = useState<string | null>(null);
  const extracted = dataset.companies.filter((c) => c.records.length > 0);
  const tiers = useMemo(() => {
    const t = { core: 0, watch: 0, inactive: 0 } as Record<DatasetCompany["tier"], number>;
    for (const c of dataset.companies) t[c.tier] += 1;
    return t;
  }, []);
  const selectedCompany = extracted.find((c) => c.ticker === selected);

  return (
    <section className="space" aria-labelledby="companies-title">
      <h2 id="companies-title">Émetteurs extraits</h2>
      <p className="mission">
        Univers classé par la règle de couverture de liquidité : {tiers.core} cœur / {tiers.watch} surveillance /{" "}
        {tiers.inactive} inactif. Cliquez sur un émetteur pour voir ses exercices, valeurs, confiance et écarts.
      </p>
      <ul className="company-list">
        {extracted.map((c) => {
          const latest = c.records.reduce((a, b) => (a.year > b.year ? a : b));
          return (
            <li key={c.ticker}>
              <button type="button" className="company-row" onClick={() => setSelected(selected === c.ticker ? null : c.ticker)}>
                <span className="company-ticker">{c.ticker}</span>
                {c.name ? <span className="company-name">{c.name}</span> : null}
                <span className={`tier tier-${c.tier}`}>{TIER_LABEL[c.tier]}</span>
                <span className="company-meta">
                  {c.records.length} exercice{c.records.length > 1 ? "s" : ""} — {latest.extraction.rate} (FY
                  {latest.year})
                </span>
                {c.market ? (
                  <span className="company-price">
                    {fmtDec(c.market.lastClose, 0)} XOF <small>({c.market.lastDate})</small> {changeBadge(c.market.changePct)}
                  </span>
                ) : (
                  <span className="company-price">cours : non acquis</span>
                )}
              </button>
              {selected === c.ticker ? <CompanyDetail company={c} /> : null}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function CompanyDetail({ company }: { company: DatasetCompany }) {
  const records = [...company.records].sort((a, b) => b.year - a.year);
  return (
    <div className="company-detail">
      {records.map((record) => (
        <div className="record" key={record.year}>
          <h3>
            Exercice {record.year} — {record.extraction.rate} ({record.extraction.found}/{record.extraction.total}){" "}
            {verificationBadge(record)}
          </h3>
          <p className="record-doc">
            {record.document}
            {record.provenance.url ? (
              <>
                {" — "}
                <a href={record.provenance.url} target="_blank" rel="noreferrer">
                  document officiel
                </a>
              </>
            ) : null}
            {record.provenance.publishedAt ? `, publié le ${record.provenance.publishedAt}` : ""}
          </p>
          {company.market ? (
            <p className="record-doc">
              Cours officiel ({company.market.lastDate}) : <strong>{fmtDec(company.market.lastClose, 0)} XOF</strong>{" "}
              {changeBadge(company.market.changePct)} — fenêtre de {company.market.windowSessions} séances :{" "}
              {fmtDec(company.market.windowLow, 0)} → {fmtDec(company.market.windowHigh, 0)} XOF (base d'actions
              actuelle, fractionnements appliqués explicitement).
            </p>
          ) : (
            <p className="record-doc">Cours officiel : non acquis — non évalué.</p>
          )}
          {company.valuation ? (
            <p className="record-doc">
              {company.valuation.indicativePER !== null && company.valuation.indicativePER !== undefined ? (
                <>
                  P/E indicatif : <strong>{fmtDec(company.valuation.indicativePER, 1)}×</strong> — dernier cours officiel
                  ÷ BPA publié FY{company.valuation.epsYear}
                  {company.valuation.epsAdjusted !== null &&
                  company.valuation.epsPublished !== null &&
                  company.valuation.epsAdjusted !== company.valuation.epsPublished
                    ? ` (ajusté du fractionnement : ${fmtDec(company.valuation.epsPublished, 0)} → ${fmtDec(company.valuation.epsAdjusted, 0)} XOF/action)`
                    : ""}
                  . Dérivation arithmétique traçable, pas une recommandation.
                </>
              ) : (
                <>P/E indicatif : non évalué — {company.valuation.reason}</>
              )}
            </p>
          ) : null}
          {company.shares ? sharesBadge(company) : null}
          <table>
            <thead>
              <tr>
                <th>Concept</th>
                <th>Valeur</th>
                <th>N-1</th>
                <th>Unité</th>
                <th>Confiance</th>
                <th>Qualification</th>
                <th>Page</th>
              </tr>
            </thead>
            <tbody>
              {record.values.map((v) => {
                const failed = v.checks?.filter((c) => !c.pass) ?? [];
                return (
                  <tr key={v.id}>
                    <td>{v.concept}</td>
                    <td className="num">{fmt(v.value)}</td>
                    <td className="num">{v.priorYear !== undefined ? fmt(v.priorYear) : "—"}</td>
                    <td>{v.unit}</td>
                    <td>
                      {v.confidence ? `${v.confidence.level} (${v.confidence.score})` : "—"}
                      {failed.length > 0 ? (
                        <span className="checks-failed" title={failed.map((c) => `${c.id} : ${c.detail}`).join(" ; ")}>
                          {" "}
                          — {failed.length} contrôle{failed.length > 1 ? "s" : ""} en échec
                        </span>
                      ) : null}
                    </td>
                    <td>{d1Badge(company, record, v)}</td>
                    <td>{v.sourceRef ? `p.${v.sourceRef.page}` : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {record.notEvaluated.length > 0 ? (
            <div className="not-evaluated">
              <h4>Non évalué — jamais deviné</h4>
              <ul>
                {record.notEvaluated.map((m) => (
                  <li key={m.id}>
                    <strong>{m.concept}</strong> — {m.reason}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>
      ))}
    </div>
  );
}

function Market() {
  const tiers = useMemo(() => {
    const t = { core: 0, watch: 0, inactive: 0 } as Record<DatasetCompany["tier"], number>;
    for (const c of dataset.companies) t[c.tier] += 1;
    return t;
  }, []);
  const meta = dataset.marketMeta;
  return (
    <section className="space" aria-labelledby="market-title">
      <h2 id="market-title">Marché</h2>
      <p className="mission">
        Référentiel des {dataset.companies.length} tickers BRVM mesuré sur données officielles : {tiers.core} cœur /{" "}
        {tiers.watch} surveillance / {tiers.inactive} inactif.
        {meta ? (
          <>
            {" "}
            Cours officiels acquis du {meta.window.first} au {meta.window.last} sur{" "}
            <a href={meta.source.url} target="_blank" rel="noreferrer">
              {meta.source.name}
            </a>
            .
          </>
        ) : null}
      </p>
      {meta && meta.indices.length > 0 ? (
        <div className="kpis">
          {meta.indices.map((i) => (
            <div className="kpi" key={i.indice}>
              <span className="kpi-value">
                {fmtDec(i.fermeture)} {changeBadge(i.variationPct)}
              </span>
              <span className="kpi-label">
                {i.indice} — {i.date}
              </span>
            </div>
          ))}
          <div className="kpi">
            <span className="kpi-value">
              {fmt(dataset.companies.filter((c) => c.market).length)} / {dataset.companies.length}
            </span>
            <span className="kpi-label">Émetteurs avec cours officiel</span>
          </div>
        </div>
      ) : null}
      {meta ? <p className="phase">{meta.rights}</p> : null}
    </section>
  );
}

export function App() {
  return (
    <main className="container">
      <header>
        <h1>SIGMA BRVM</h1>
        <p className="tagline">
          Aide à la décision d'investissement — Bourse Régionale des Valeurs Mobilières. Conclusions explicables,
          sources traçables, incertitude affichée.
        </p>
      </header>

      <EngineStatus />
      <Overview />
      <Companies />
      <Market />

      <Space
        title="Décisions"
        mission="Examiner ce qui mérite une action ou une surveillance."
        emptyMessage="Aucune décision à examiner : les moteurs D2–D5 et la synthèse explicable arrivent en Phases 5 et 6."
        phase="Phase 6"
      />
      <Space
        title="Portefeuille"
        mission="Suivre le patrimoine et les investissements."
        emptyMessage="Aucune position enregistrée. Vos données patrimoniales resteront locales à votre navigateur, jamais publiées."
        phase="Phase 7"
      />

      <footer>
        <p>
          Outil d'aide à la décision personnel — ne constitue pas un conseil en investissement et ne promet aucun
          rendement. Les valeurs affichées sont extraites automatiquement des publications officielles BRVM : elles
          portent leur réserve de vérification et restent à confronter au document source avant toute décision.
        </p>
      </footer>
    </main>
  );
}

interface SpaceProps {
  title: string;
  mission: string;
  emptyMessage: string;
  phase: string;
}

function Space({ title, mission, emptyMessage, phase }: SpaceProps) {
  return (
    <section className="space" aria-labelledby={`space-${title}`}>
      <h2 id={`space-${title}`}>{title}</h2>
      <p className="mission">{mission}</p>
      <div className="empty-state" role="status">
        <span className="dot" aria-hidden="true" />
        <div>
          <p className="empty-title">Non évalué — état vide</p>
          <p>{emptyMessage}</p>
        </div>
      </div>
      <p className="phase">{phase}</p>
    </section>
  );
}
