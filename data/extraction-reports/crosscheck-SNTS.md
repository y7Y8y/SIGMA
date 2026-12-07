# Recoupement inter-documents — SNTS

Date : 2026-12-07 — outil : `pipeline/crosscheck.py` — **7 concordances, 1 écart(s)** sur 9 comparaisons.

| Exercice | Concept | Comparatif FY(N+1) | Valeur FY(N) | Statut |
|---|---|---|---|---|
| 2024 | revenue | 1 776 443 | `1 776 443` | ✓ |
| 2024 | operating_result | 619 523 | `619 524` | ✗ ÉCART |
| 2024 | net_income_consolidated | 393 662 | `393 662` | ✓ |
| 2024 | net_income_parent | 328 750 | `328 750` | ✓ |
| 2024 | earnings_per_share_basic | 3 288 | — | — absent |
| 2024 | equity_total | 1 274 638 | `1 274 638` | ✓ |
| 2024 | equity_parent | 1 050 347 | `1 050 347` | ✓ |
| 2024 | total_assets | 3 105 287 | `3 105 287` | ✓ |
| 2024 | share_capital | 50 000 | `50 000` | ✓ |

## Écarts à vérifier humainement

- operating_result exercice 2024 : le document FY(2025) indique 619 523 en comparatif  le document FY(2024) imprime 619 524 — reformulation  arrondi ou coquille à trancher sur le PDF original.

Convention : un écart n'invalide pas les documents — chaque JSON enregistre ce que
son document imprime ; c'est la décision d'usage (quel document retenir) qui doit
être explicite et tracée.
