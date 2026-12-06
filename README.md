# SIGMA BRVM

Système d'aide à la décision d'investissement et de suivi patrimonial, centré sur les sociétés cotées à la **BRVM** (Bourse Régionale des Valeurs Mobilières, UMOA).

> Référentiel de cadrage : `SIGMA_BRVM_CDC_MAITRE_INTEGRAL_CONSOLIDE.pdf` (document maître v0.9, 03/12/2026).

## Vision

Aider un investisseur particulier à comprendre les entreprises, apprécier leur qualité, examiner leur valorisation, identifier leurs risques, mesurer l'adéquation à son portefeuille et suivre la progression réelle de son patrimoine — avec des conclusions **explicables**, traçables, et la capacité de dire **« attendre »**, **« ne pas investir »** ou **« non évalué »** quand les données ne suffisent pas.

Principes non négociables (extraits du CDC) : fiabilité avant automatisation, preuve avant affirmation, incertitude explicite, historisation, indépendance vis-à-vis des agents IA pour les calculs déterministes, sobriété.

## Architecture (décision ADR-001 — static-first)

Objectif économique : **0 € de coût récurrent**. Tout ce qui peut être statique l'est ; l'historisation et la traçabilité reposent sur Git.

```
SIGMA/
├── site/       Application web (Vite + React + TypeScript) — déployée sur GitHub Pages
├── engines/    Moteurs d'analyse purs (TypeScript) : formules financières, D1 qualité de données,
│               puis D2 qualité d'entreprise, D3 valorisation, D4 risques, D5 adéquation portefeuille
├── pipeline/   Outils Python locaux (extraction PDF → JSON) — ne sont jamais hébergés
├── data/       Données curées, versionnées dans Git (JSON/CSV), avec provenance
├── docs/       Gouvernance : audit, ADRs, registres R1–R6, roadmap, conventions
└── .github/    CI (tests, build) et déploiement Pages
```

Les moteurs sont des fonctions pures : mêmes entrées → même sortie, sans dépendance à un service IA. Le site consomme `data/` (import statique) et les moteurs.

## Équipe (agents)

Voir [`AGENTS.md`](AGENTS.md) : chaque agent a un rôle, un périmètre d'écriture et des règles de sortie. Le lead dev arbitre.

## Démarrage

```bash
npm install        # à la racine (workspaces npm : engines + site)
npm run test -w engines
npm run dev -w site
```

## Statut

- [x] Phase 0 — Audit du dépôt ([docs/audit/phase0-audit.md](docs/audit/phase0-audit.md))
- [x] Phase 1 — Consolidation : ADRs, registres, roadmap
- [x] Phase 2 — Socle : monorepo, moteurs testés, site, CI, Pages
- [x] Phase 3 (1/2) — Inventaire des sources vérifié ([docs/sources-inventaire.md](docs/sources-inventaire.md), ADR-003 provenance)
- [x] Phase 3 (2/2) — Pipeline d'extraction pilote : Sonatel FY2025, 100 % (11/11 concepts, [rapport](data/extraction-reports/SNTS-FY2025-FR.md))
- [ ] Phase 4 — Référentiel financier et D1 sur données réelles 🔵 En cours : liquidité 49/49 titres mesurée ([data/market/liquidity.json](data/market/liquidity.json)), classification d'univers testée, [politique d'univers](docs/univers-policy.md), ADR-004 (échelle de résolution), parseur géométrique validé sur 3 familles de documents (Sonatel 11/11, Ecobank 10/11, Solibra 6/6)
- Voir [docs/roadmap.md](docs/roadmap.md) pour la suite.

## Avertissement

SIGMA est un outil d'aide à la décision personnel. Il ne constitue pas un conseil en investissement et ne promet aucun rendement. Les seuils et méthodes sont calibrés progressivement et restent explicitement marqués comme non validés tant qu'ils n'ont pas été testés.
