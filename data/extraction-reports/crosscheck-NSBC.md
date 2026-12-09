# Recoupement inter-documents — NSBC

Date : 2026-12-08 — outil : `pipeline/crosscheck.py` — **14 concordances, 2 écart(s)** sur 16 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2023 | revenue | 91 002 | `91 002` | ✓ |
| 2023 | operating_result | 34 546 | `34 546` | ✓ |
| 2023 | profit_before_tax | 36 312 | `36 312` | ✓ |
| 2023 | income_tax | -1 499 | `-1 499` | ✓ |
| 2023 | net_income | 34 813 | `34 813` | ✓ |
| 2023 | equity_total | 189 719 | `189 719` | ✓ |
| 2023 | total_assets | 2 037 064 | `2 037 064` | ✓ |
| 2023 | share_capital | 24 735 | `24 735` | ✓ |
| 2024 | revenue | 97 819 | `97 819` | ✓ |
| 2024 | operating_result | 39 937 | `39 937` | ✓ |
| 2024 | profit_before_tax | 40 219 | `40 219` | ✓ |
| 2024 | income_tax | -2 107 | `-2 107` | ✓ |
| 2024 | net_income | 38 112 | `38 112` | ✓ |
| 2024 | equity_total | 211 371 | `215 330` | ✗ ÉCART |
| 2024 | total_assets | 2 510 429 | `2 514 388` | ✗ ÉCART |
| 2024 | share_capital | 24 735 | `24 735` | ✓ |

## Écarts à vérifier humainement

- equity_total exercice 2024 : le document FY(2025) indique 211 371 en comparatif  le document FY(2024) imprime 215 330 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_assets exercice 2024 : le document FY(2025) indique 2 510 429 en comparatif  le document FY(2024) imprime 2 514 388 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
