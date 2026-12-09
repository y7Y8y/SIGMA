# Rapport d'extraction géométrique — SNTS-FY2023-FR

Date : 2026-12-08 — outil : `pipeline/geometry.py` — **taux : 80% (8/10)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `1620700.751` | M XOF | — | p.17 | high (1.0) | label-unique:✓ |
| operating_result | `515708.6` | M XOF | — | p.17 | high (1.0) | label-unique:✓ |
| net_income_consolidated | `331748.328` | M XOF | — | p.18 | high (0.99) | label-unique:✓ |
| net_income_parent | `279448.007` | M XOF | — | p.17 | high (1.0) | label-unique:✓ |
| equity_total | `1065723.946` | M XOF | — | p.20 | high (0.99) | label-unique:✓ |
| equity_parent | `879511.303` | M XOF | — | p.20 | high (1.0) | label-unique:✓ |
| total_assets | `2573857.947` | M XOF | — | p.20 | high (0.97) | label-unique:✓ |
| share_capital | `50000` | M XOF | — | p.20 | high (0.99) | label-unique:✓ |

## Non évalués (jamais devinés)

- earnings_per_share_basic — libellé 'earnings_per_share_basic' absent des états du document
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (SNTS-FY2023-FR, empreinte dans `data/documents/SNTS-FY2023-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
