# Rapport d'extraction géométrique — ETIT-FY2023-FR

Date : 2026-12-08 — outil : `pipeline/geometry.py` — **taux : 82% (9/11)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `2063666` | k USD | — | p.3 | high (0.99) | label-unique:✓ |
| operating_result | `621172` | k USD | — | p.3 | high (1.0) | label-unique:✓ |
| profit_before_tax | `581362` | k USD | — | p.3 | high (1.0) | label-unique:✓ |
| income_tax | `-174439` | k USD | — | p.3 | high (1.0) | label-unique:✓ |
| net_income_consolidated | `406923` | k USD | — | p.3 | high (1.0) | label-unique:✓ |
| net_income_parent | `287824` | k USD | — | p.3 | high (1.0) | label-unique:✓ |
| earnings_per_share_basic | `1.17` | cents USD/share | — | p.3 | high (0.99) | label-unique:✓ |
| equity_total | `1734455` | k USD | — | p.4 | high (1.0) | label-unique:✓ |
| total_assets | `27230165` | k USD | — | p.4 | high (1.0) | label-unique:✓, balance-identity:✓ |

## Non évalués (jamais devinés)

- equity_parent — libellé 'equity_parent' absent des états du document
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (ETIT-FY2023-FR, empreinte dans `data/documents/ETIT-FY2023-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
