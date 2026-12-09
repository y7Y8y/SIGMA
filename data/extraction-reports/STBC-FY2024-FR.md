# Rapport d'extraction géométrique — STBC-FY2024-FR

Date : 2026-12-09 — outil : `pipeline/geometry.py` — **taux : 88% (7/8)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `213794216965` | XOF | — | p.1 | high (0.99) | label-unique:✓ |
| operating_result | `55005589361` | XOF | — | p.1 | high (1.0) | label-unique:✓ |
| income_tax | `-11807409820` | XOF | — | p.1 | high (1.0) | label-unique:✓ |
| net_income | `44730358142` | XOF | — | p.1 | high (1.0) | label-unique:✓ |
| total_assets | `94359747890` | XOF | — | p.1 | high (0.99) | label-unique:✓, balance-identity:✓ |
| total_liabilities | `94359747890` | XOF | — | p.1 | high (0.99) | label-unique:✓ |
| share_capital | `4488750000` | XOF | — | p.1 | high (1.0) | label-unique:✓ |

## Non évalués (jamais devinés)

- dps — libellé 'dps' absent des états du document

## Vérification humaine

Ouvrir le PDF original (STBC-FY2024-FR, empreinte dans `data/documents/STBC-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
