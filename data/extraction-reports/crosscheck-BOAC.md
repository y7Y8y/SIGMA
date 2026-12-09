# Recoupement inter-documents — BOAC

Date : 2026-12-08 — outil : `pipeline/crosscheck.py` — **6 concordances, 2 écart(s)** sur 8 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2023 | revenue | 60 811 | `60 811` | ✓ |
| 2023 | operating_result | 31 018 | `31 018` | ✓ |
| 2023 | profit_before_tax | 30 675 | `30 675` | ✓ |
| 2023 | income_tax | -4 600 | `-4 600` | ✓ |
| 2023 | net_income | 26 075 | `26 075` | ✓ |
| 2023 | equity_total | 95 800 | `95 801` | ✗ ÉCART |
| 2023 | total_assets | 938 738 | `938 739` | ✗ ÉCART |
| 2023 | share_capital | 20 000 | `20 000` | ✓ |

## Écarts à vérifier humainement

- equity_total exercice 2023 : le document FY(2024) indique 95 800 en comparatif  le document FY(2023) imprime 95 801 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_assets exercice 2023 : le document FY(2024) indique 938 738 en comparatif  le document FY(2023) imprime 938 739 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
