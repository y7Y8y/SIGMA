# Phase 3 — Inventaire des sources BRVM (vérifié le 06/12/2026)

Niveaux de preuve : E1 (accès vérifié directement), E2 (attesté par source documentaire, accès à confirmer), E3 (absent), E4 (invérifiable).

## 1. Cours de bourse (OHLCV quotidien)

| Source | Autorité | Contenu vérifié | Preuve | Statut |
|---|---|---|---|---|
| `bfin.brvm.org` | **officielle** (BRVM) | Portail de données financières par journée de cotation, historique de séances quotidien | E1 — accès direct | ✅ Retenue (référence) |
| `github.com/balletyanick/brvm-data` | agrégateur | 49 tickers + 18 indices, CSV quotidiens `Date,Open,High,Low,Close,Volume`, mis à jour par Actions GitHub depuis richbourse.com ; qualité contrôlée et limites documentées (extrêmes approximatifs avant 2013, clôtures fiables) | E1 — README intégral lu | ✅ Retenue (agrégateur de travail) |
| `brvmdata.com` | agrégateur | CSV/JSON de la dernière séance, 48 sociétés | E2 — aperçu via recherche | ⚠️ Alternative |
| `sikafinance.com/marches/download/BRVMPA` | agrégateur | Téléchargement gratuit d'historiques de cotations | E2 — aperçu via recherche | ⚠️ Alternative |
| `richbourse.com` (endpoint OHLCV) | agrégateur | Source amont de brvm-data ; endpoint documenté, UA navigateur + `X-Requested-With` requis | E2 — documenté par brvm-data | ⚠️ Amont indirect |
| `www.brvm.org/fr/donnees-historiques` | officielle | Historique complet **sur demande** (contact) — pas d'accès programmatique public | E1 — page lue | ❌ Non retenue pour l'automatisation |

**Note de fiabilité (source brvm-data, contrôles transverses)** : clôtures/ouvertures/volumes fiables ; extrêmes intra-séance approximatifs sur les données anciennes. Règle SIGMA : tout calcul de valorisation ou performance s'appuie sur les **clôtures** ; les fenêtres High/Low longues restent des approximations signalées.

## 2. Publications des émetteurs (états financiers, rapports)

| Source | Autorité | Contenu vérifié | Preuve | Statut |
|---|---|---|---|---|
| `www.brvm.org/fr/rapports-societes-cotees` | **officielle** | Annuaire des émetteurs (codes, secteurs) pointant vers leurs publications ; pagination sur ~3 pages | E1 — page lue | ✅ Référence d'inventaire |
| `sonatel.sn` (SNTS) | officielle (émetteur) | Rapport annuel 2025 (PDF `R.A_SONATEL-25_WEB_VF.pdf`) et Résultats financiers FY2025 avec **états financiers consolidés IFRS** (`BRVM-FY-2025-FR-VF.pdf`, publié 16/02/2026) — PDFs publics | E1 — URLs confirmées via recherche indexée | ✅ Pilote n°1 |
| `ecobank.com` (ETIT) | officielle (émetteur) | Relations investisseurs attendues (rapports annuels/intermédiaires) | E4 — non vérifié à ce stade | 🔍 À vérifier |
| Émetteurs ivoiriens (PALC, SLBC, SIVC…) via leurs sites ou la page BRVM | mixte | Publications accessibles émetteur par émetteur, qualité hétérogène | E2 — structure BRVM.org vue | 🔍 À vérifier émetteur par émetteur |
| `poulsbrvm.com/rapports` | agrégateur | Agrège les rapports officiels publiés sur la BRVM | E2 — via recherche | ⚠️ Point d'entrée de commodité |

## 3. Référentiel des émetteurs

- Source primaire : pages officielles BRVM (liste des sociétés cotées, fiches émetteurs, Bulletin Officiel de la Cote). E1 sur la page des rapports ; le décompte actuel est **49 tickers** (référence brvm-data, à recouper avec BRVM.org — le CDC cite 48, périmètre historique).
- Points connus à intégrer au référentiel : fractionnement Sonatel 1 action → 10 annoncé au 26/10/2026 (impact BPA et historique de cours — à traiter explicitement en Phase 4) ; titres suspendus/décotés (SVOC, SEMC, SICC) à conserver en historique avec statut.

## 4. Ce qui n'existe PAS (constat)

- **Aucune API publique officielle** de la BRVM pour les cours (historique complet sur demande payante/contact).
- **Aucun dépôt central officiel** de tous les états financiers en données structurées : les émetteurs publient en PDF, référencés depuis BRVM.org.

## 5. Stratégie retenue pour SIGMA (à arbitrer — ADR-003)

1. **Cours** : acquérir les CSV de `brvm-data` (agrégateur, licence à vérifier à l'acquisition) comme flux de travail, avec recoupement périodique contre `bfin.brvm.org` (officielle). Autorité enregistrée : `aggregator` avec réserve tant que le recoupement n'est pas fait.
2. **États financiers** : acquisition par émetteur depuis leur site officiel (PDF originaux conservés avec empreinte), points d'entrée indexés via la page « Rapports sociétés cotées » de BRVM.org. Autorité : `official`.
3. **Pilote** : Sonatel (SNTS) seul d'abord — meilleure qualité documentaire (IFRS consolidées, PDF propres), tickers très liquide — pour mesurer le taux d'extraction, puis étendre à Ecobank (ETIT, secteur bancaire, référentiel UMOA) et un industriel ivoirien.

## 6. Risques mis à jour

- RISQ-002 (disponibilité/formats) : **en partie levé** — sources officielles et agrégateurs vérifiées ; reste à mesurer le taux d'extraction PDF réelle (pilote Sonatel) et la licence du flux brvm-data.
- Nouveau risque : **dépendance à un agrégateur communautaire** (brvm-data) — mitigation : recoupement officiel bfin.brvm.org + conservation des originaux.
