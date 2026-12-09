# Rapport d'extraction géométrique — ORAC-FY2023-FR

Date : 2026-12-08 — outil : `pipeline/geometry.py` — **taux : 73% (8/11)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `1016.532` | Md XOF | — | p.8 | high (0.99) | label-unique:✓ |
| operating_result | `257.96` | Md XOF | — | p.8 | high (1.0) | label-unique:✓ |
| income_tax | `-83.744` | Md XOF | — | p.12 | high (0.99) | label-unique:✓ |
| net_income_consolidated | `154.89` | Md XOF | — | p.12 | high (0.99) | label-unique:✓ |
| net_income_parent | `110.452` | Md XOF | — | p.8 | high (1.0) | label-unique:✓ |
| equity_parent | `627.178` | Md XOF | — | p.10 | high (0.99) | label-unique:✓ |
| total_assets | `2074.719` | Md XOF | — | p.9 | high (0.97) | label-unique:✓ |
| share_capital | `6.026` | Md XOF | — | p.10 | high (0.99) | label-unique:✓ |

## Non évalués (jamais devinés)

- equity_total — libellé 'equity_total' absent des états du document
- earnings_per_share_basic — libellé 'earnings_per_share_basic' absent des états du document
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (ORAC-FY2023-FR, empreinte dans `data/documents/ORAC-FY2023-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
