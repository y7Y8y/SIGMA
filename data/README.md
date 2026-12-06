# data/ — Données curées versionnées

Toute donnée here est un fait publié, normalisé ou calculé, avec **provenance complète** (exigence REQ-DATA-001). Git fournit l'historisation (REQ-DATA-002).

## Conventions

1. Format : JSON (UTF-8), un fichier par émetteur + un fichier de référentiel.
2. Chaque enregistrement suit le contrat `DataRecord` de `engines/src/d1/qualify.ts` :
   - `id` stable, `concept` du dictionnaire financier, `period` (fin + type FY/H1/…),
   - `value` (null explicite si absent — jamais inventée), `unit`, `currency`,
   - `source` : nom, autorité (`official` | `aggregator` | `unsourced`), `publishedAt`, `acquiredAt`, URL, empreinte du document d'origine.
3. Toute donnée passe par D1 avant usage dans un moteur (ADR-002). Les données `not_usable` ne sont pas consommées.
4. Corrections : nouvelle version du fichier avec `correctedFrom` + raison — jamais d'effacement silencieux.
5. **Interdit** : toute donnée patrimoniale personnelle (positions, transactions, montants investis) — voir RISQ-004 / REQ-PORT-002.

## Structure prévue (Phase 3)

```
data/
├── referential/companies.json      # émetteurs, titres, secteurs
├── statements/<ticker>/<year>.json # états financiers extraits
└── market/<ticker>/prices.json     # historique de cours (source datée)
```

Première donnée acquise : **Sonatel FY2025** (`documents/SNTS-FY2025-FR.json`, `statements/SNTS/2025.json`, [rapport d'extraction](extraction-reports/SNTS-FY2025-FR.md)) — valeurs en réserve de vérification humaine.
