import { timeWeightedReturn } from "@sigma/engines";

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

function EngineStatus() {
  const smoke = timeWeightedReturn([{ startValue: 100, endValue: 110, externalFlow: 0 }]);
  const engines = [
    { name: "Formules financières (croissance, BPA, ratios, TWR/MWR)", status: "Opérationnel", tested: true },
    { name: "D1 — qualification des données", status: "Opérationnel", tested: true },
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

      <Space
        title="Décisions"
        mission="Examiner ce qui mérite une action ou une surveillance."
        emptyMessage="Aucune décision à examiner : les données et publications BRVM ne sont pas encore intégrées."
        phase="Phase 6"
      />
      <Space
        title="Portefeuille"
        mission="Suivre le patrimoine et les investissements."
        emptyMessage="Aucune position enregistrée. Vos données patrimoniales resteront locales à votre navigateur, jamais publiées."
        phase="Phase 7"
      />
      <Space
        title="Marché"
        mission="Comprendre et surveiller l'univers BRVM."
        emptyMessage="Référentiel des sociétés cotées non chargé. La collecte documentaire démarre en Phase 3."
        phase="Phase 3"
      />

      <footer>
        <p>
          Outil d'aide à la décision personnel — ne constitue pas un conseil en investissement et ne promet aucun
          rendement. Aucune métrique affichée sur cette page n'est une donnée de marché réelle.
        </p>
      </footer>
    </main>
  );
}
