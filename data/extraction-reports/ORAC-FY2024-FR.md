# Rapport d'extraction géométrique — ORAC-FY2024-FR

Date : 2026-12-08 — outil : `pipeline/geometry.py` — **taux : 82% (9/11)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `1084.1` | Md XOF | — | p.7 | high (1.0) | label-unique:✓ |
| operating_result | `263.2` | Md XOF | — | p.7 | high (1.0) | label-unique:✓ |
| income_tax | `-84.5` | Md XOF | — | p.11 | high (1.0) | label-unique:✓ |
| net_income_consolidated | `158.2` | Md XOF | — | p.7 | high (1.0) | label-unique:✓ |
| net_income_parent | `112.8` | Md XOF | — | p.7 | high (1.0) | label-unique:✓ |
| equity_parent | `616.3` | Md XOF | — | p.9 | high (1.0) | label-unique:✓ |
| equity_total | `713.8` | Md XOF | — | p.9 | high (1.0) | label-unique:✓ |
| total_assets | `2309.1` | Md XOF | — | p.8 | high (1.0) | label-unique:✓, balance-identity:✓ |
| share_capital | `6` | Md XOF | — | p.9 | high (1.0) | label-unique:✓ |

## Non évalués (jamais devinés)

- earnings_per_share_basic — ligne 'earnings_per_share_basic' trouvée mais nombre illisible après fusion des tokens
- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (ORAC-FY2024-FR, empreinte dans `data/documents/ORAC-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).
