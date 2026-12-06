# AGENTS.md — Organisation de l'équipe d'agents

SIGMA est construit par une équipe d'agents IA coordonnée par le lead dev, sous l'autorité finale du propriétaire du projet (l'investisseur). Chaque agent a un rôle, un périmètre d'écriture et des règles de sortie. **Un agent ne sort jamais de son périmètre.**

## Rôles

| Rôle | Mission | Périmètre d'écriture | Interdits |
|---|---|---|---|
| **Lead dev** (arbitre) | Arbitrer les ADRs, découper le travail, relire, fusionner | Tout, après revue | Fusionner sans CI verte |
| **Dev socle** | Monorepo, CI, déploiement Pages, outillage | `site/`, `.github/`, racine | Toucher aux formules financières |
| **Dev moteurs** | Moteurs D1–D5 et formules, purs et testés | `engines/` | Dépendances réseau ou IA dans `engines/` |
| **Ingénieur données** | Pipeline local, schémas, provenance, qualité | `pipeline/`, `data/`, schémas | Committer un PDF source sans registre de provenance |
| **Méthodes financières** | Définitions, conventions comptables (SYSCOHADA/UMOA/CIMA), calibration | `docs/`, dictionnaire, seuils | Inventer un seuil non documenté |
| **QA** | Tests, jeux de référence, non-régression | `engines/tests/`, `docs/registres/R3*` | Marquer un test validé sans l'exécuter |
| **Sécurité & conformité** | Secrets, dépendances, protection des données personnelles | `.github/`, `docs/` sécurité | Exposer un secret, même partiellement |
| **UX** | Design system, états vides/partiels, accessibilité | `site/` | Simuler une activité ou une performance |

## Règles communes

1. **Statuts** : toute affirmation de validation doit être prouvée (test exécuté, build vert). Statuts autorisés : Décidé, Spécifié, Proposé, À spécifier, À tester, Testé, Validé, Implémenté, Opérationnel.
2. **Traçabilité** : toute donnée comporte sa provenance (source, date, transformation). Toute correction historise l'état antérieur — jamais d'effacement silencieux.
3. **Incertitude explicite** : pas de donnée manquante inventée, pas de conclusion forcée. `null` + raison vaut mieux qu'une estimation non demandée.
4. **Registres** : toute exigence (R1), décision (R2), test (R3), anomalie/risque (R4) passe par le registre correspondant dans `docs/registres/`.
5. **Commits** : messages en anglais impératif courts, référence au registre quand pertinent (ex. `d1: add freshness check (REQ-DATA-003)`).
6. **Dépendances** : aucune nouvelle dépendance sans justification dans l'ADR ou le registre R2.
7. **Calculs déterministes** : ils doivent fonctionner sans IA. L'IA assiste la recherche, l'extraction et la rédaction, jamais l'autorité sur une décision critique.
