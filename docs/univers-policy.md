# Politique d'univers — surveillance, priorisation, promotion

Statut : **Spécifié** (implémentation : `engines/src/universe/prioritize.ts`, testée). Dérive assumée du CDC : le CDC définit trois univers (§1.5) sans chiffre. Le cœur est défini par **couverture de liquidité** : plus petit ensemble de titres actifs couvrant ≥ 80 % des volumes du marché (DEC-008) — le nombre de titres est un résultat mesuré, pas une entrée ; le ratio est inscrit au registre des seuils (REQ-FIN-002). Le cœur borne le travail d'analyse profonde, **c'est une priorisation, pas une exclusion**.

## Les trois tiers

| Tier | Contenu | Traitement |
|---|---|---|
| `core` (cœur, couverture ≥ 80 % des volumes) | Plus petit ensemble de titres actifs couvrant ≥ 80 % des volumes du marché (médiane de valeur échangée) | Analyse D2–D5 en profondeur, précalculée |
| `watch` (surveillance active) | Titres actifs hors cœur | Surveillance complète : cours, mouvements, publications, dividendes |
| `inactive` (dormants) | Décotés, suspendus, historiques trop courts, données insuffisantes | Surveillance minimale ; raison affichée ; réactivation automatique possible |

## Critères de déclassement en `inactive` (mesurés, jamais devinés)

1. Médiane de valeur échangée absente → données insuffisantes, jamais inventées.
2. Historique < 40 séances sur la fenêtre de 63.
3. Plus de 10 % de séances sans transaction sur la fenêtre.
4. Dernière séance > 30 jours (titre décoté ou suspendu).

## Règles de promotion (du watch vers le cœur) et de réactivation

- Un titre `watch` entre en analyse temporaire complète dès qu'une sonnette sonne : mouvement anormal, nouvelle publication, dividende annoncé.
- Deux signaux en un trimestre → proposition de promotion permanente, arbitrée au registre R2.
- Un titre `inactive` redevient `watch` automatiquement dès que ses critères redeviennent sains (nouvelle séance, nouvelle publication) — la réactivation n'est jamais manuelle.

## Règles de rétrogradation

- Un titre du cœur qui ne fait plus partie du plus petit ensemble couvrant ≥ 80 % des volumes, ou qui déclenche un critère d'inactivité, est rétrogradé à la prochaine mesure, avec la raison enregistrée.

## Mesure

- Source de liquidité : `data/market/liquidity.json` — **portail officiel bfin.brvm.org** (`pipeline/market.py`, fenêtre 63 séances fraîches, valeur échangée telle que publiée par la cote, non recalculée). La source agrégée `brvm-data` n'est plus la référence de mesure ; elle est conservée pour l'historique profond OHLCV (depuis 1998) avec réserve de recoupement — le recoupement officiel a été effectué (R3 : TEST-LIQ-001 ; 40 écarts tous expliqués par le fractionnement SNTS 1→10).
- Recalcul à chaque mise à jour du référentiel ; l'historique des classifications est conservé (aucun effacement).
