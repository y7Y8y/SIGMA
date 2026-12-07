# Recoupement inter-documents — ETIT

Date : 2026-12-07 — outil : `pipeline/crosscheck.py` — **2 concordances, 8 écart(s)** sur 10 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2024 | revenue | 1 266 559 | `1 268 402` | ✗ ÉCART |
| 2024 | operating_result | 401 805 | `399 354` | ✗ ÉCART |
| 2024 | profit_before_tax | 401 850 | `399 399` | ✗ ÉCART |
| 2024 | income_tax | -99 644 | `-99 693` | ✗ ÉCART |
| 2024 | net_income_consolidated | 299 708 | `299 706` | ✗ ÉCART |
| 2024 | net_income_parent | 202 287 | `202 286` | ✗ ÉCART |
| 2024 | earnings_per_share_basic | 8 | `8.2` | ✗ ÉCART |
| 2024 | equity_parent | 681 298 | `681 301` | ✗ ÉCART |
| 2024 | equity_total | 1 133 230 | `1 133 230` | ✓ |
| 2024 | total_assets | 17 650 776 | `17 650 776` | ✓ |

## Écarts à vérifier humainement

- revenue exercice 2024 : le document FY(2025) indique 1 266 559 en comparatif  le document FY(2024) imprime 1 268 402 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- operating_result exercice 2024 : le document FY(2025) indique 401 805 en comparatif  le document FY(2024) imprime 399 354 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- profit_before_tax exercice 2024 : le document FY(2025) indique 401 850 en comparatif  le document FY(2024) imprime 399 399 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- income_tax exercice 2024 : le document FY(2025) indique -99 644 en comparatif  le document FY(2024) imprime -99 693 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- net_income_consolidated exercice 2024 : le document FY(2025) indique 299 708 en comparatif  le document FY(2024) imprime 299 706 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- net_income_parent exercice 2024 : le document FY(2025) indique 202 287 en comparatif  le document FY(2024) imprime 202 286 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- earnings_per_share_basic exercice 2024 : le document FY(2025) indique 8 en comparatif  le document FY(2024) imprime 8.2 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- equity_parent exercice 2024 : le document FY(2025) indique 681 298 en comparatif  le document FY(2024) imprime 681 301 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
