# Rapport d'extraction géométrique — SNTS-FY2024-FR

Date : 2026-12-07 — outil : `pipeline/geometry.py` — **taux : 80% (8/10)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `1776443` | M XOF | — | p.25 | high (0.99) | label-unique:✓ |
| operating_result | `619524` | M XOF | — | p.25 | high (1.0) | label-unique:✓ |
| net_income_consolidated | `393662` | M XOF | — | p.26 | high (0.99) | label-unique:✓ |
| net_income_parent | `328750` | M XOF | — | p.25 | high (1.0) | label-unique:✓ |
| equity_total | `1274638` | M XOF | — | p.28 | high (0.99) | label-unique:✓ |
| equity_parent | `1050347` | M XOF | — | p.28 | high (0.99) | label-unique:✓ |
| total_assets | `3105287` | M XOF | — | p.28 | high (0.99) | label-unique:✓ |
| share_capital | `50000` | M XOF | — | p.28 | high (0.99) | label-unique:✓ |

## Non évalués (jamais devinés)

- earnings_per_share_basic — libellé 'earnings_per_share_basic' absent des états du document
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (SNTS-FY2024-FR, empreinte dans `data/documents/SNTS-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
