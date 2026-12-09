# Phase 4 — Audit bout en bout : objectif CDC vs état réel

Date : 2026-12-07 — périmètre : projet entier, sans modification de code (lecture seule + registres).
Méthode : niveaux de preuve E1 (vérifié), E2 (partiel), E3 (absent), E4 (invérifiable) — convention `phase0-audit.md`.
Déclencheur : constat de session — aucune boucle systématique de détection de failles ni de mesure de distance au but ; détection jusque-là accidentelle.

## Définition du « fini » (cible mesurable)

Le projet a atteint son but quand, **un jour de séance donné, sans intervention manuelle cette semaine-là** :

1. les données du jour sont acquises avec provenance et fraîcheur vérifiées ;
2. chaque titre du cœur porte une qualification D1 par concept (évalué / non évalué, jamais deviné) ;
3. les émetteurs du cœur sont classés de « opportunité à étudier » à « à éviter », chaque conclusion traçable jusqu'au PDF source et assortie de ses raisons et limites ;
4. les écarts et incidents sont documentés, pas cachés ;
5. l'historique permet de juger une tendance, pas une seule année.

Tant que ce n'est pas vrai, le projet n'a pas atteint son objectif — indépendamment du nombre de pilotes d'extraction.

## Matrice d'écarts : objectif CDC → état réel

| # | Objectif CDC | Capability existante | État | Preuve |
|---|---|---|---|---|
| 1 | Collecter les données des sociétés cotées | Catalogue 1005 publications / 294 états financiers (14 émetteurs), 272 documents FY acquis avec empreinte, liquidité 49/49 sur source officielle bfin.brvm.org | **Solide mais non automatisé** — chaque acquisition et mesure est lancée à la main ; aucune programmation | E1 (données), E3 (orchestration) |
| 2 | Exploiter les documents financiers | Moteur géométrique (ADR-005) : 17 extractions / 14 émetteurs (13 core + SLBC), 162/171 concepts confiance « high », zéro deviné, 15 régressions zéro diff | **Moteur solide, historique mince** : 3 émetteurs seulement avec FY2023–2025 complet ; 10 émetteurs du cœur à FY2025 seul | E1 (extraction), E2 (historique) |
| 3 | Analyser la qualité des entreprises (D2) | Rien | **Absent** | E3 |
| 4 | Évaluer leur rentabilité | Formules testées (croissance, BPA, payout, TWR/MWR) — 47 tests TS | **Moteur prêt, jamais appliqué aux données réelles** : aucun flux statements → D1 → ratios | E1 (moteur), E3 (application) |
| 5 | Déterminer la valorisation (D3) | P/E, P/B, P/S, dette nette testés au niveau formule | **Bloqué** : pas de cours quotidiens automatisés (dernière mesure manuelle), nombres d'actions non vérifiés (RISQ-008 ouvert) | E3 |
| 6 | Évaluer les risques (D4) | Rien | **Absent** | E3 |
| 7 | Analyser les opportunités (Decision Engine) | Rien | **Absent** | E3 |
| 8 | Suivre et optimiser le portefeuille | TWR/MWR testés ; espace « Portefeuille » squelette | **Moteur prêt, produit absent** (Phase 7) | E2 (moteur), E3 (produit) |
| 9 | Accompagner les décisions (affichage) | Site déployé, états vides conformes (REQ-UX-001) | **Écart le plus visible : l'app n'affiche aucune donnée réelle** — le site est resté au squelette Phase 2 (statut moteurs + espaces vides) alors que 272 documents et 17 extractions existent dans `data/` | E3 |

## Faiblesses systémiques confirmées (étaient soupçonnées en session)

| Faiblesse | Ampleur | Liens |
|---|---|---|
| Boucle de vérification humaine non bouclée | 13/17 extractions sur réserve `agent_extracted` ; 4 vérifiées (ETIT ×2, SLBC ×2, SNTS FY2025) ; le score de confiance est auto-évalué par le moteur qui extrait | ADR-003, RISQ-002 (mitigated-partially) |
| Données de marché figées | Liquidité et cours mesurés manuellement ; rien ne rafraîchit quotidiennement ; RISQ-007 (fractionnement SNTS) ouvert | RISQ-006/007, RISQ-008 |
| Historique insuffisant pour juger une tendance | ~~17 extractions dont 14 sur FY2025~~ **Résolu par P3 (2026-12-08)** : 33 exercices FY2023–FY2025 sur 14 émetteurs (281 valeurs) — profondeur 3 ans sur 10 émetteurs core ; 3 émetteurs core restent à FY2025 seul (SGBC, SIBC, ECOC : pas de FY2023–2024 publié/acquis) | Phase 4 en cours |
| Périmètre conceptuel réduit | 7–11 concepts/émetteur : pas de dette nette détaillée, pas de notes ; D2/D4 impossibles en l'état | RISQ-005 (mapping SYSCOHADA/UMOA ouvert) |
| Seuils non validés empiriquement | SEUIL-UNIV-001 (80 %) est une convention arbitrée ; 002/003/004 « provisional » ; aucune étude de capacité de placement | REQ-FIN-002 |
| Dépendance source unique | brvm.org + bfin.brvm.org ; anomalies du site déjà documentées ; aucune redondance | RISQ-002/010 |
| Bus factor 1 | Aucune relecture humaine du code ; compensé par CI, tests, registres, régressions | — |

## Ce qui est solide (à ne pas casser)

Provenance totale (empreinte + URL + date par document), convention « jamais deviné » (absent = non évalué), traçabilité registres R1–R4 + seuils + 5 ADR, CI bloquante + déploiement Pages, régressions zéro diff exigées à chaque évolution moteur.

## Goulots et ordre de bataille (priorisation par impact sur le « fini »)

| Rang | Action | Débloque | Effort estimé |
|---|---|---|---|
| P1 | Brancher les données réelles dans le site : transform `data/statements` + `data/market` → D1 réel → vues données (émetteur, exercice, confiance, écarts) | Objectif 9 ; rend visible tout le travail 1–2 | Sessions 2–3 |
| P2 | ~~Cours quotidiens automatisés (bfin) + vérification des nombres d'actions~~ **LIVRÉ 2026-12-08 (E2)** : 71 séances B-FIN, recoupement brvm-data 1940/1980 (40 écarts = fractionnement SNTS ×10, référentiel d'événements créé) ; actions recoupées CIEC/ORAC/SNTS, ETIT en écart 30,9 % signalé ; P/E indicatif 5 émetteurs | D3 valorisation amorcée ; RISQ-007 alimenté, RISQ-008 mitigated-partially | Faits (TEST-MKT-001, TEST-SHR-001, TEST-VAL-001) |
| P3 | ~~Backfills FY2023–2025 des 10 émetteurs du cœur restants~~ **LIVRÉ 2026-12-08 (E2)** : 33 exercices FY2023–FY2025 sur les 14 émetteurs extraits (13 core + SLBC) — 281 valeurs, 21 non évaluées, jamais devinées ; moteur étendu (filtre d'années plausibles, nombres orphelins, zonage demi-plan pour tableaux juxtaposés SDSC, garde BPA 0 en milliards, normalisation -abs des charges) ; régression 16/16 zéro diff ; recoupement inter-documents étendu avec statut « rounded » — écarts inter-documents documentés, à trancher en P5 | Tendances ; D2/D5 (objectifs 3, 6) | Faits (TEST-GEO-014…018, TEST-XDOC-002) |
| P4 | ~~Orchestration GitHub Actions programmée (acquisition → extraction → recoupement → publication) + file « à vérifier »~~ **LIVRÉ 2026-12-09 (E2)** : workflow update.yml (jours de bourse, commit conditionnel → Pages), pipeline update.py (catalogues → acquisition idempotente → extraction à la demande sous garde-fou de qualité → recoupements → file → dataset), file « à vérifier » affichée dans un onglet du site en langage humain ; aucun commit de bruit (réécriture seulement si changement réel) ; premier run réel : SLBC FY2023 extrait et publié automatiquement | Suivi passif ; « fini » condition 1 | Faits (TEST-OPS-002) |
| P5 | Vérification humaine échantillonnée (~30 valeurs bien choisies, 1 h) | Calibre la confiance du moteur ; RISQ-002 | 1 h propriétaire |
| P6 | Étude de capacité de placement (k jours de volume médian vs portefeuille) | Valide ou remplace SEUIL-UNIV-001 par un chiffre dérivé | Session 1 |

Lecture : P1 transforme le projet en produit ; P2 débloque la valorisation (cœur de l'objectif) ; P3–P6 enlèvent les limites restantes. L'ordre extraction-par-liquidité est abandonné comme critère principal : il est remplacé par cette matrice, rechargée à chaque fin de phase.

## Conclusion

Les fondations (provenance, « jamais deviné », traçabilité, régressions) sont au niveau visé par le CDC ; la chaîne d'analyse (D1 réel → D2–D5 → décisions) et la boucle d'exploitation (automatisation, vérification, fraîcheur) ne le sont pas. Prochaine étape : P1.
