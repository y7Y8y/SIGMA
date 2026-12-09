# Rapport d'extraction géométrique — SDSC-FY2023-FR

Date : 2026-12-09 — outil : `pipeline/geometry.py` — **taux : 86% (6/7)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `82623385` | k XOF | — | p.1 | high (0.99) | label-unique:✓ |
| operating_result | `547366` | k XOF | — | p.1 | high (0.97) | label-unique:✓ |
| income_tax | `-1488257` | k XOF | — | p.1 | high (0.99) | label-unique:✓ |
| net_income | `17138527` | k XOF | — | p.1 | high (0.99) | label-unique:✓ |
| equity_total | `61034257` | k XOF | — | p.1 | high (0.98) | label-unique:✓ |
| total_assets | `157732884` | k XOF | — | p.1 | high (0.97) | label-unique:✓, balance-identity:✓ |

## Non évalués (jamais devinés)

- share_capital — libellé 'share_capital' absent des états du document

## Vérification humaine

Ouvrir le PDF original (SDSC-FY2023-FR, empreinte dans `data/documents/SDSC-FY2023-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
