# Phase 0 — Audit du dépôt (lecture seule)

Date : audit réalisé avant tout écriture dans le dépôt. Niveaux de preuve : E1 (vérifié), E2 (partiel), E3 (absent), E4 (invérifiable).

## Environnement

| Élément | Observation | Preuve |
|---|---|---|
| Dépôt | `y7Y8y/SIGMA`, branche `main`, remote GitHub OK | E1 |
| Commits | 2 commits : `Initial commit`, `Add files via upload` | E1 |
| Contenu | `README.md` (titre seul, 7 octets) + `SIGMA_BRVM_CDC_MAITRE_INTEGRAL_CONSOLIDE.pdf` (109 Ko, 29 pages) | E1 |
| Code source | Aucun (frontend, backend, tests, CI : absents) | E3 |
| Données | Aucune donnée BRVM dans le dépôt | E3 |
| Sécurité | Aucun secret dans le dépôt ; rien à purger | E1 |
| Déploiement | GitHub Pages non activé (aucun workflow) | E3 |
| Coûts | Aucun service payant référencé | E1 |

## Risques identifiés (R4)

- **RISQ-001 (S3)** : le CDC décrit des méthodes et seuils conceptuels, non calibrés — tout chiffre produit sans calibration serait une conclusion forcée.
- **RISQ-002 (S3)** : la disponibilité et les formats réels des publications BRVM (PDF, sites émetteurs, BRVM.org) sont invérifiés → risque sur la Phase 3.
- **RISQ-003 (S2)** : périmètre V1 trop large pour une équipe d'agents → arbitrage strict par phases et registres.
- **RISQ-004 (S2)** : données patrimoniales personnelles — jamais de données de portefeuille réelles committées dans le dépôt public ; le portefeuille reste local ou dans un dépôt privé.

## Décision

Passer à Phase 1 (consolidation) et Phase 2 (socle) sans attendre : le dépôt étant vide, il n'y a rien à refactorer. L'arbitrage d'architecture est posé dans `ADR-001`.
