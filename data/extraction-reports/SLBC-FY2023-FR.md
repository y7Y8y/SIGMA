# Rapport d'extraction géométrique — SLBC-FY2023-FR

Date : 2026-12-09 — outil : `pipeline/geometry.py` — **taux : 75% (6/8)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `311395` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| operating_result | `16807` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| income_tax | `3750` | M XOF | — | p.1 | high (0.99) | label-unique:✓ |
| net_income | `15078` | M XOF | — | p.1 | high (0.99) | label-unique:✓ |
| equity_total | `152909` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| total_assets | `327698` | M XOF | — | p.1 | high (0.98) | label-unique:✓, balance-identity:✓ |

## Non évalués (jamais devinés)

- earnings_per_share_basic — libellé 'earnings_per_share_basic' absent des états du document
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (SLBC-FY2023-FR, empreinte dans `data/documents/SLBC-FY2023-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
