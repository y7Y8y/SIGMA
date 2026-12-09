# Rapport d'extraction géométrique — BOAS-FY2024-FR

Date : 2026-12-08 — outil : `pipeline/geometry.py` — **taux : 100% (8/8)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `49666` | M XOF | — | p.4 | high (1.0) | label-unique:✓ |
| operating_result | `22673` | M XOF | — | p.4 | high (1.0) | label-unique:✓ |
| profit_before_tax | `22888` | M XOF | — | p.4 | high (1.0) | label-unique:✓ |
| income_tax | `-2904` | M XOF | — | p.4 | low (0.0) | label-unique:✗ |
| net_income | `19984` | M XOF | — | p.4 | high (1.0) | label-unique:✓ |
| equity_total | `88621` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |
| total_assets | `783173` | M XOF | — | p.1 | high (0.99) | label-unique:✓, balance-identity:✓ |
| share_capital | `36000` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |

## Non évalués (jamais devinés)

- aucun

## Vérification humaine

Ouvrir le PDF original (BOAS-FY2024-FR, empreinte dans `data/documents/BOAS-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
