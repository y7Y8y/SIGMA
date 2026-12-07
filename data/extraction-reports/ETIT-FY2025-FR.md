# Rapport d'extraction géométrique — ETIT-FY2025-FR

Date : 2026-12-07 — outil : `pipeline/geometry.py` — **taux : 91% (10/11)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `1424261` | M XOF | `2448994` | p.3 | high (0.99) | label-unique:✓, cross-currency-rate:✓, pnb-identity:✓ |
| operating_result | `465618` | M XOF | `800623` | p.3 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| profit_before_tax | `465782` | M XOF | `800905` | p.3 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| income_tax | `-116677` | M XOF | `-200624` | p.3 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| net_income_consolidated | `345523` | M XOF | `594122` | p.3 | high (1.0) | label-unique:✓, cross-currency-rate:✓, pbt-to-net-identity:✓ |
| net_income_parent | `236781` | M XOF | `407141` | p.3 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| earnings_per_share_basic | `10` | XOF/share | `1.68` | p.3 | high (0.99) | label-unique:✓ |
| equity_parent | `1077652` | M XOF | `1931276` | p.4 | high (0.99) | label-unique:✓, cross-currency-rate:✓ |
| equity_total | `1597846` | M XOF | `2863523` | p.4 | high (0.99) | label-unique:✓, cross-currency-rate:✓ |
| total_assets | `19243865` | M XOF | `34487211` | p.4 | high (0.99) | label-unique:✓, cross-currency-rate:✓, balance-identity:✓ |

## Non évalués (jamais devinés)

- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (ETIT-FY2025-FR, empreinte dans `data/documents/ETIT-FY2025-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).

> Vérification humaine effectuée par propriétaire le 2026-12-06 : revue des 10 valeurs contre le PDF original (brvm.org), pages 3-4 — toutes conformes, réserve `agent_extracted` levée (`human_verified`).
