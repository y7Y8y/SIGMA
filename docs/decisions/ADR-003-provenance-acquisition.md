# ADR-003 — Schéma de provenance et stratégie d'acquisition

Statut : **Décidé**. Contexte : inventaire des sources de [docs/sources-inventaire.md](../sources-inventaire.md).

## Stratégie d'acquisition

| Type de donnée | Source de travail | Source de recoupement | Autorité enregistrée |
|---|---|---|---|
| Cours OHLCV | CSV du dépôt `brvm-data` (agrégateur) | `bfin.brvm.org` (officielle) | `aggregator` + réserve de recoupement |
| États financiers | PDF du site officiel de l'émetteur | Page BRVM.org « Rapports sociétés cotées » | `official` |
| Référentiel émetteurs | Pages officielles BRVM | — | `official` |

Règle D1 : tant que le recoupement n'est pas effectué pour une séance, la donnée de cours reste `usable_with_reserves` (source secondaire) — le contrat D1 l'applique déjà.

## Schéma de provenance documentaire (`data/documents/`)

Chaque document acquis produit un fichier `<DOC_ID>.json` :

```json
{
  "id": "SNTS-FY2025-FR",
  "type": "financial_statements",
  "company": "SNTS",
  "period": { "start": "2025-01-01", "end": "2025-12-31", "type": "FY" },
  "language": "fr",
  "format": "pdf",
  "url": "https://sonatel.sn/wp-content/uploads/2026/03/BRVM-FY-2025-FR-VF.pdf",
  "sha256": "<empreinte du fichier acquis>",
  "publishedAt": "2026-02-16",
  "acquiredAt": "<date d'acquisition>",
  "rights": "usage privé d'analyse — redistribuer uniquement l'empreinte et l'URL, pas le contenu",
  "source": { "name": "sonatel.sn", "authority": "official" }
}
```

## Chaînage des valeurs extraites

Chaque valeur dans `data/statements/` référence son document :

```json
{
  "id": "SNTS-net-income-2025",
  "concept": "net_income_consolidated",
  "value": 262000000000,
  "unit": "XOF",
  "currency": "XOF",
  "period": { "start": "2025-01-01", "end": "2025-12-31", "type": "FY" },
  "sourceRef": { "document": "SNTS-FY2025-FR", "page": 4, "table": "état de résultat consolidé" },
  "source": { "name": "sonatel.sn", "authority": "official", "publishedAt": "2026-02-16", "acquiredAt": "<date>" }
}
```

## Conséquences

- Les PDF originaux ne sont **pas commités** dans le dépôt public (droits + poids) : on conserve l'empreinte, l'URL et la date ; l'original reste en local. Réversible : qui a l'URL peut retélécharger et vérifier le `sha256`.
- La valeur publiée (`value`) est toujours recopiée **telle quelle**, sans recalcul : la transformation vers des unités normalisées se fait en couche C avec sa propre traçabilité.
- Les droits de redistribution sont précautionneux par défaut : empreinte + URL plutôt que contenu.
- L'extraction elle-même (PDF → valeurs) est pilotée par l'agent données avec **vérification humaine au scan écran** avant validation : chaque valeur extraite porte `verifiedBy: "human_review"` ou reste `usable_with_reserves`.
