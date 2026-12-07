# Rapport d'extraction géométrique — ETIT-FY2024-FR

Date : 2026-12-07 — outil : `pipeline/geometry.py` — **taux : 91% (10/11)**

| Concept | Valeur | Unité | USD | Page | Confiance | Checks |
|---|---|---|---|---|---|---|
| revenue | `1268402` | M XOF | `2089118` | p.4 | high (0.99) | label-unique:✓, cross-currency-rate:✓, pnb-identity:✓ |
| operating_result | `399354` | M XOF | `657755` | p.4 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| profit_before_tax | `399399` | M XOF | `657829` | p.4 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| income_tax | `-99693` | M XOF | `-164199` | p.4 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| net_income_consolidated | `299706` | M XOF | `493630` | p.4 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| net_income_parent | `202286` | M XOF | `333175` | p.4 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| earnings_per_share_basic | `8.2` | XOF/share | `1.355` | p.4 | high (0.98) | label-unique:✓ |
| equity_parent | `681301` | M XOF | `1079040` | p.5 | high (1.0) | label-unique:✓, cross-currency-rate:✓ |
| equity_total | `1133230` | M XOF | `1794802` | p.5 | high (0.99) | label-unique:✓, cross-currency-rate:✓ |
| total_assets | `17650776` | M XOF | `27955172` | p.5 | high (0.99) | label-unique:✓, cross-currency-rate:✓, balance-identity:✓ |

## Non évalués (jamais devinés)

- dividend_per_share_gross_proposed — libellé 'dividend_per_share_gross_proposed' absent des états du document

## Vérification humaine

Ouvrir le PDF original (ETIT-FY2024-FR, empreinte dans `data/documents/ETIT-FY2024-FR.json`) et vérifier les valeurs ci-dessus. Toute valeur vérifiée peut être requalifiée en enlevant la réserve.

Convention : « Page » = position dans la visionneuse PDF (base 1) ; le numéro imprimé du document peut différer (couverture non numérotée).

> Vérification humaine effectuée par propriétaire le 2026-12-07 : revue des 10 valeurs contre le PDF original (brvm.org), pages 4-5 — toutes conformes, réserve `agent_extracted` levée (`human_verified`).
