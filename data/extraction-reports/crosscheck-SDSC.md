# Recoupement inter-documents — SDSC

Date : 2026-12-09 — outil : `pipeline/crosscheck.py` — **8 concordances, 4 écart(s)** sur 13 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2023 | revenue | 82 623 385 | `82 623 385` | ✓ |
| 2023 | operating_result | 547 366 | `547 366` | ✓ |
| 2023 | income_tax | -1 488 257 | `-1 488 257` | ✓ |
| 2023 | net_income | 17 138 527 | `17 138 527` | ✓ |
| 2023 | equity_total | 61 034 257 | `61 034 257` | ✓ |
| 2023 | total_assets | 157 733 319 | `157 732 884` | ✗ ÉCART |
| 2024 | revenue | 85 643 038 | `85 643 038` | ✓ |
| 2024 | operating_result | 941 675 | `941 676` | ✗ ÉCART |
| 2024 | income_tax | -677 946 | `-677 946` | ✓ |
| 2024 | net_income | 21 068 973 | `21 068 974` | ✗ ÉCART |
| 2024 | equity_total | 77 095 183 | `77 095 183` | ✓ |
| 2024 | total_assets | 188 126 015 | `188 126 016` | ✗ ÉCART |
| 2024 | share_capital | 10 887 060 | — | — absent |

## Écarts à vérifier humainement

- total_assets exercice 2023 : le document FY(2024) indique 157 733 319 en comparatif  le document FY(2023) imprime 157 732 884 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- operating_result exercice 2024 : le document FY(2025) indique 941 675 en comparatif  le document FY(2024) imprime 941 676 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- net_income exercice 2024 : le document FY(2025) indique 21 068 973 en comparatif  le document FY(2024) imprime 21 068 974 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_assets exercice 2024 : le document FY(2025) indique 188 126 015 en comparatif  le document FY(2024) imprime 188 126 016 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
