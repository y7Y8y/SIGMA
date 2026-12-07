# ADR-004 — Échelle de résolution automatique des doutes

Statut : **Décidé** (critères d'acceptation à valider par le propriétaire une fois, puis révisables).

## Problème

Les valeurs douteuses ne doivent ni entrer sans contrôle, ni créer une file de vérification manuelle permanente (le propriétaire n'a pas le temps), ni produire un système saturé de « non évalué » inutilisable.

## Décision : échelle à 4 niveaux, appliquée automatiquement

| Niveau | Méthode | Condition de levée du doute |
|---|---|---|
| R1 | **Contrôles de cohérence internes** : bilan actif = passif + capitaux propres ; RN groupe + minoritaires = RN consolidé ; BPA × titres ≈ RN groupe ; colonnes d'années symétriques ; unités | Toute valeur passant tous les contrôles applicables → utilisable |
| R2 | **Double extraction indépendante** : deux méthodes différentes (géométrie du tableau, regex, lecture LLM) sur le même document | Accord des deux méthodes + R1 → utilisable |
| R3 | **Triangulation multi-sources** : même concept depuis une seconde source indépendante (communiqué BRVM.org, site émetteur, agrégateur) | Accord + R1 → utilisable, les deux provenances enregistrées |
| R4 | **Lecture LLM encadrée** (documents tordus, notes de bas de page) | Proposition IA acceptée **uniquement si elle repasse R1**, marquée `ai_assisted` + réserve de recoupement |

## Sortie de l'échelle

Si aucun niveau ne lève le doute : **« non évalué » avec la raison**, et la raison porte le plan de complétion (source alternative identifiée, OCR, attente de publication). Rien n'est bloqué : seule l'analyse dépendant du concept attend.

## Ce qui reste humain — et pourquoi c'est peu

- **Une fois** : valider les critères ci-dessus (notamment le seuil R3 « deux sources indépendantes »). C'est une décision de politique, révisable via R2.
- **En continu, asynchrone** : un journal des résolutions automatiques (quoi, quel niveau, quelles preuves) — consultable à tout moment, ne bloque rien. Son rôle est de détecter une dérive, pas de vérifier des valeurs.

## Garde-fous

1. Aucun niveau ne peut inventer : une valeur absente de toutes les sources reste absente.
2. Une résolution R3/R4 marque la donnée avec sa réserve (contrat D1 `usable_with_reserves`) tant que le recoupement n'est pas double.
3. Le taux de résolution par niveau est mesuré et publié dans le rapport de couverture — si R4 (IA) résout trop de valeurs, c'est un signal d'alerte qualité, pas une victoire.

## Mise à jour : recoupement inter-documents (2026-12-07)

Nouveau check R1 automatisé (`pipeline/crosscheck.py`) : la valeur de l'exercice N
imprimée dans le document FY(N) doit égaler le comparatif publié dans le document
FY(N+1). Deux documents officiels indépendants qui concordent constituent la
meilleure preuve disponible sans humain — premier backfill Sonatel FY2024 :
7 concordances exactes sur 9 comparaisons contre les valeurs human_verified du FY2025.

Conséquence sur le protocole de vérification (**validé par le propriétaire le
2026-12-07**) : la revue humaine exhaustive par document est remplacée par
(1) la vérification ciblée des écarts signalés par le recoupement et (2) un
échantillon aléatoire par document. Le statut `human_verified` (ADR-003) reste
réservé à l'acceptation humaine ; une valeur corroborée par deux documents mais
non relue garde sa réserve `agent_extracted` avec la preuve de concordance jointe.
Un document sans document ultérieur à recouper (dernier exercice publié) conserve
la revue exhaustive comme aujourd'hui.
