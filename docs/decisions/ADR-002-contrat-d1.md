# ADR-002 — Qualification des données : le contrat D1

Statut : **Spécifié** (implémentation partielle — socle uniquement). 

## Contexte

Le CDC (Partie IV, §7.3) impose qu'« aucun composant ne contourne D1 lorsque la qualification est requise » et qu'« aucun composant ne doit inventer les métadonnées manquantes ». D1 = moteur de fiabilité et d'admissibilité des données.

## Décision

Le contrat D1 est défini dès le socle, avant toute donnée réelle :

```ts
interface Qualification {
  status: "usable" | "usable_with_reserves" | "not_usable";
  checks: Check[];          // chaque contrôle : nom, résultat, détail
  reasons: string[];        // pourquoi ce statut, en langage clair
}
```

Contrôles implémentés au socle (voir `engines/src/d1/`) :

| Contrôle | Règle |
|---|---|
| `completeness` | Champs requis présents et non nuls |
| `freshness` | Âge de la donnée vs période attendue |
| `unit-consistency` | Unité/devise cohérentes avec le dictionnaire |
| `source-authority` | Niveau d'autorité de la source (officielle > agrégateur > non sourcée) |
| `numeric-plausibility` | Valeurs numériques finies, non négatives quand interdit |

Règle d'usage : un moteur D2–D5 **refuse** une donnée `not_usable` et dégrade sa conclusion en « non évalué » plutôt que de calculer sur une donnée douteuse.

## Conséquences

- Les seuils de fraîcheur et de plausibilité restent « À calibrer » tant qu'ils n'ont pas été confrontés aux données réelles (registre R1).
- Les corrections ne réécrivent pas : nouvelle version + raison (historisation Git).
