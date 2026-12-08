# Rapport d'extraction géométrique — BOAC-FY2024-FR

Date : 2026-12-07 — outil : `pipeline/geometry.py` — **taux : 100% (8/8)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `72724` | M XOF | — | p.2 | high (0.99) | label-unique:✓ |
| operating_result | `39222` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |
| profit_before_tax | `39261` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |
| income_tax | `-7217` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |
| net_income | `32044` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |
| equity_total | `112644` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| total_assets | `1075479` | M XOF | — | p.1 | high (0.99) | label-unique:✓, balance-identity:✓ |
| share_capital | `40000` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |

## Non évalués (jamais devinés)

- aucun

## Vérification humaine

Ouvrir le PDF original (BOAC-FY2024-FR, empreinte dans `data/documents/BOAC-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
