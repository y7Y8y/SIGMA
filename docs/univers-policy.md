# Politique d'univers — surveillance, priorisation, promotion

Statut : **Spécifié** (implémentation : `engines/src/universe/prioritize.ts`, testée). Dérive assumée du CDC : le CDC définit trois univers (§1.5) sans chiffre ; la « taille du cœur » (15 par défaut) est un paramètre de priorisation du travail, **pas une exclusion** — ajustable via le registre R2.

## Les trois tiers

| Tier | Contenu | Traitement |
|---|---|---|
| `core` (cœur, ~15 par défaut) | Titres actifs les plus liquides (médiane de valeur échangée) | Analyse D2–D5 en profondeur, précalculée |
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

- Un titre du cœur dont la liquidité médiane sort du top `coreSize` ou déclenche un critère d'inactivité est rétrogradé à la prochaine mesure, avec la raison enregistrée.

## Mesure

- Source de liquidité : `data/market/liquidity.json` (fenêtre 63 séances, source secondaire avec réserve de recoupement — RISQ-006).
- Recalcul à chaque mise à jour du référentiel ; l'historique des classifications est conservé (aucun effacement).
