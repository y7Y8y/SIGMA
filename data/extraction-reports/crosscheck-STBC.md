# Recoupement inter-documents — STBC

Date : 2026-12-09 — outil : `pipeline/crosscheck.py` — **9 concordances, 5 écart(s)** sur 14 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2023 | revenue | 169 386 596 154 | `169 386 596 154` | ✓ |
| 2023 | operating_result | 16 258 209 527 | `16 258 209 527` | ✓ |
| 2023 | income_tax | -4 401 664 957 | `-4 401 664 957` | ✓ |
| 2023 | net_income | 12 399 004 223 | `12 399 004 223` | ✓ |
| 2023 | total_assets | 35 417 065 559 | `35 417 065 559` | ✓ |
| 2023 | total_liabilities | 35 417 065 559 | `35 417 065 559` | ✓ |
| 2023 | share_capital | 4 488 750 000 | `4 488 750 000` | ✓ |
| 2024 | revenue | 213 794 216 965 | `213 794 216 965` | ✓ |
| 2024 | operating_result | 57 068 888 519 | `55 005 589 361` | ✗ ÉCART |
| 2024 | income_tax | -14 466 495 513 | `-11 807 409 820` | ✗ ÉCART |
| 2024 | net_income | 44 173 762 491 | `44 730 358 142` | ✗ ÉCART |
| 2024 | total_assets | 94 925 572 191 | `94 359 747 890` | ✗ ÉCART |
| 2024 | total_liabilities | 94 925 572 191 | `94 359 747 890` | ✗ ÉCART |
| 2024 | share_capital | 4 488 750 000 | `4 488 750 000` | ✓ |

## Écarts à vérifier humainement

- operating_result exercice 2024 : le document FY(2025) indique 57 068 888 519 en comparatif  le document FY(2024) imprime 55 005 589 361 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- income_tax exercice 2024 : le document FY(2025) indique -14 466 495 513 en comparatif  le document FY(2024) imprime -11 807 409 820 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- net_income exercice 2024 : le document FY(2025) indique 44 173 762 491 en comparatif  le document FY(2024) imprime 44 730 358 142 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_assets exercice 2024 : le document FY(2025) indique 94 925 572 191 en comparatif  le document FY(2024) imprime 94 359 747 890 — reformulation  arrondi ou coquille à trancher sur le PDF original.
- total_liabilities exercice 2024 : le document FY(2025) indique 94 925 572 191 en comparatif  le document FY(2024) imprime 94 359 747 890 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
