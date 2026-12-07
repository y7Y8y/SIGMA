# Roadmap SIGMA BRVM

Reprise de la feuille de route du CDC (§10.1), ajustée à l'architecture ADR-001. Une phase ne démarre que si ses dépendances sont livrées.

| Phase | Objectif | Livrable / porte de sortie | Statut |
|---|---|---|---|
| 0 — Audit | Comprendre l'existant sans le modifier | [Rapport E1–E4](audit/phase0-audit.md) | ✅ |
| 1 — Consolidation | Exigences, décisions, registres | Registres R1–R4 initiaux, ADR-001/002 | ✅ |
| 2 — Socle | Monorepo, moteurs purs testés, site, CI, Pages | Fondation testée, déploiement vert | ✅ |
| 3 — Données et documents | Sources BRVM, acquisition locale, extraction traçable | Chaîne `pipeline/` → `data/` avec provenance | ✅ Pilote Sonatel : 100 % (11/11 concepts) ; généralisation à Ecobank + 1 industriel en Phase 4 |
| 4 — Référentiel et D1 | Dictionnaire financier, normalisation, contrôles réels | Jeux de référence et D1 testés sur données réelles | 🔵 En cours — référentiel 49 tickers mesuré (liquidité 49/49), moteur de classification d'univers testé (44/44), parseur géométrique (ADR-005) : pilotes Ecobank 10/11 et Solibra 6/6, régression Sonatel 5/5 ; base d'historique FY2023–FY2025 complète pour les 3 émetteurs core (backfills Sonatel 8/10, Ecobank 10/11, Solibra 6/8) ; recoupement inter-documents automatisé (SNTS 7/9, SLBC 6/6, ETIT 2/10 — retraitements entre publications officielles documentés) ; catalogue typé des publications livré pour les 3 core (282 publications officielles, anomalies BRVM signalées) ; recoupement officiel bfin.brvm.org effectué (1940/1980 clôtures identiques, 40 écarts = SNTS pré-fractionnement documenté), composition du cœur dérivée sur données officielles fraîches (13 core / 32 watch / 4 inactive) ; catalogue étendu aux 14 émetteurs du cœur (1005 publications, 294 états financiers catalogués) et 272 documents FY acquis avec provenance (0 échec) ; pilote SGBC 9/9 confiance « high » (communiqué 4 pages, moteur étendu : négatifs à signe, en-têtes déc-YY, colonnes par exercice restreintes à la ligne) ; pilote BOAC 8/8 confiance « high » (SYSCOHADA condensé 2 pages, pas de FY2025 publié — pilote FY2024 ; moteur étendu : signe « - » détaché à gauche du montant, en-têtes 31/12/AAAA, séparation de colonnes denses à 20 px) ; pilote SIBC 9/9 confiance « high » (rapport annuel 7 pages, états p.5-6 ; moteur étendu : légendes de devise empilées au même x exclues des marqueurs de colonnes) ; pilote ORAC 11/11 confiance « high » (états consolidés IFRS en milliards de FCFA à virgule décimale p.4-6 ; moteur étendu : virgule décimale détectée à partie entière longue pour tous les concepts, impôt ancré sur la note-référence imprimée contre le doublon passif/flux, use_minors pour le capital social 6,0, dividende de prose extrait des pages sans colonnes) ; pilote BOAS 8/8 confiance « high » (4 pages entièrement scannées — repli OCR automatique RapidOCR, patterns tolérants aux espaces perdues, millésimes à points, charge d'impôt positive normalisée signée) ; pilote NSBC 8/8 confiance « high » (synthèse 3 pages, 4 tables côte à côte p.1 — lignes à double étiquette résolues par région horizontale sur la table de passif) ; pilote SDSC 7/7 confiance « high » (Africa Global Logistics, synthèse SYSCOHADA certifiée 1 page hybride : en-tête vectoriel + tableaux en image — repli OCR étendu aux pages de moins de 25 mots, ordre des colonnes 2025|2024 recoupé par bilan/flux/capitaux propres, identité bilan réelle sur la ligne fusionnée « TOTAL TOTAL » avec écart d'arrondi de 1 unité du document source documenté, unité k XOF) ; pilote BICB 10/10 confiance « high » (rapport annuel IFRS 21 pages, annexes bilan à 4 colonnes FCFA+millions et compte de résultat avec colonne Note — références de notes 10.1.1 exclues des nombres, en-têtes 31.12.AAAA reconnus comme exercices, identité bilan actif = passif + capitaux propres validée, divergence des couches FCFA/millions du document source documentée) — prochaine étape : extraction des émetteurs du cœur restants par rang de liquidité (ECOC 32,8 M XOF/jour) et familles de mise en page anciennes |
| 5 — D2–D5 | Qualité d'entreprise, valorisation, risques, adéquation | Méthodes versionnées, validées étape par étape | À venir |
| 6 — Décisions | Synthèse explicable (Decision Engine) | Conclusions avec raisons, limites, « non évalué » | À venir |
| 7 — Portefeuille et marché | Positions, transactions, performance (TWR/MWR), watchlists | Suivi — données personnelles en localStorage uniquement | À venir |
| 8 — UX | Design system, états vides/partiels, accessibilité | Interface comprise et testée | À venir |
| 9 — Validation et lancement | Sécurité, régression, exploitation | Acceptation contrôlée | À venir |

## Règles de passage de phase

1. CI verte (typecheck, tests, build).
2. Registres à jour (R1 exigences, R2 décisions, R3 tests, R4 risques).
3. Aucune méthode non calibrée ne produit de conclusion chiffrée : statut « non évalué » affiché à la place.

## Prochain jalon proposé (Phase 3)

- Inventaire réel des sources : publications BRVM.org, sites émetteurs, rapports annuels (formats, périodicités, accessibilité).
- Schéma de provenance du document (source, URL, date d'acquisition, empreinte).
- Pipeline PDF → JSON sur 2–3 émetteurs pilotes, avec taux d'extraction mesuré.
