# Recoupement inter-documents — BICB

Date : 2026-12-09 — outil : `pipeline/crosscheck.py` — **1 concordances, 8 écart(s)** sur 10 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2024 | revenue | 45 330 | `45 207` | ✗ ÉCART |
| 2024 | operating_result | 30 662 | `32 660` | ✗ ÉCART |
| 2024 | profit_before_tax | 30 733 | `32 739` | ✗ ÉCART |
| 2024 | income_tax | -1 675 | `-2 398` | ✗ ÉCART |
| 2024 | net_income | 29 058 | `30 341` | ✗ ÉCART |
| 2024 | eps | 503 | — | — absent |
| 2024 | total_assets | 1 516 850 | `1 520 447` | ✗ ÉCART |
| 2024 | total_liabilities | 1 402 230 | `1 520 447` | ✗ ÉCART |
| 2024 | equity_total | 114 620 | `125 910` | ✗ ÉCART |
| 2024 | share_capital | 82 514 | `82 514` | ✓ |

## Écarts à vérifier humainement

- revenue exercice 2024 : le document FY(2025) indique 45 330 en comparatif  le document FY(2024) imprime 45 207 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- operating_result exercice 2024 : le document FY(2025) indique 30 662 en comparatif  le document FY(2024) imprime 32 660 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- profit_before_tax exercice 2024 : le document FY(2025) indique 30 733 en comparatif  le document FY(2024) imprime 32 739 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- income_tax exercice 2024 : le document FY(2025) indique -1 675 en comparatif  le document FY(2024) imprime -2 398 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- net_income exercice 2024 : le document FY(2025) indique 29 058 en comparatif  le document FY(2024) imprime 30 341 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_assets exercice 2024 : le document FY(2025) indique 1 516 850 en comparatif  le document FY(2024) imprime 1 520 447 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_liabilities exercice 2024 : le document FY(2025) indique 1 402 230 en comparatif  le document FY(2024) imprime 1 520 447 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- equity_total exercice 2024 : le document FY(2025) indique 114 620 en comparatif  le document FY(2024) imprime 125 910 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
