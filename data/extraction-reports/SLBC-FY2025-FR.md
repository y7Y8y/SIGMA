# Rapport d'extraction géométrique — SLBC-FY2025-FR

Date : 2026-12-07 — outil : `pipeline/geometry.py` — **taux : 75% (6/8)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `378123` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| operating_result | `65165` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| income_tax | `16188` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| net_income | `45781` | M XOF | — | p.1 | high (0.99) | label-unique:✓ |
| equity_total | `195142` | M XOF | — | p.1 | high (1.0) | label-unique:✓ |
| total_assets | `339517` | M XOF | — | p.1 | high (0.99) | label-unique:✓, balance-identity:✓ |

## Non évalués (jamais devinés)

- earnings_per_share_basic — libellé 'earnings_per_share_basic' absent des états du document
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (SLBC-FY2025-FR, empreinte dans `data/documents/SLBC-FY2025-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).

> Vérification humaine effectuée par propriétaire le 2026-12-06 : revue des 6 valeurs contre le PDF original (brvm.org), page 1 — toutes conformes, réserve `agent_extracted` levée (`human_verified`).
