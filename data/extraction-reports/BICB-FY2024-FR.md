# Rapport d'extraction géométrique — BICB-FY2024-FR

Date : 2026-12-09 — outil : `pipeline/geometry.py` — **taux : 90% (9/10)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `45207` | M XOF | — | p.4 | high (0.99) | label-unique:✓ |
| operating_result | `32660` | M XOF | — | p.4 | high (1.0) | label-unique:✓ |
| profit_before_tax | `32739` | M XOF | — | p.4 | high (1.0) | label-unique:✓ |
| income_tax | `-2398` | M XOF | — | p.4 | high (0.99) | label-unique:✓ |
| net_income | `30341` | M XOF | — | p.4 | high (0.99) | label-unique:✓ |
| total_assets | `1520447` | M XOF | — | p.1 | high (0.99) | label-unique:✓, balance-identity:✓ |
| total_liabilities | `1520447` | M XOF | — | p.2 | high (0.99) | label-unique:✓ |
| equity_total | `125910` | M XOF | — | p.2 | high (0.99) | label-unique:✓ |
| share_capital | `82514` | M XOF | — | p.2 | high (1.0) | label-unique:✓ |

## Non évalués (jamais devinés)

- eps — libellé 'eps' absent des états du document

## Vérification humaine

Ouvrir le PDF original (BICB-FY2024-FR, empreinte dans `data/documents/BICB-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
