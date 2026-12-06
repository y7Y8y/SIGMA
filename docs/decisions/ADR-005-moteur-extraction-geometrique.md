# ADR-005 — Moteur d'extraction géométrique

Statut : Décidé — 2026-12-06

## Contexte

Le parseur de la Phase 3 (`pipeline/parse.py`) repose sur des expressions régulières
sur le texte brut du PDF. Il a atteint 100 % sur Sonatel mais reste fragile :
l'ordre des mots extraits varie selon les générateurs de PDF (colonnes mélangées,
nombres coupés, filigranes insérés au milieu des lignes — cas Ecobank « Jere my »).

Le propriétaire n'a pas de temps pour la saisie manuelle : le parseur doit
généraliser sans coder chaque émetteur à la main.

## Décision

Nouveau moteur `pipeline/geometry.py` basé sur la **géométrie** (pdfplumber) :

1. Les mots sont extraits avec leurs coordonnées ; les lignes sont reconstruites
   par proximité verticale.
2. Les **colonnes** sont détectées par clustering des positions des nombres des
   lignes d'états (≥ 2 nombres), pas par des expressions régulières.
3. Les devises/échelles de colonnes sont identifiées par plus proche voisin sur
   les mots d'en-tête (« milliers $EU », « millions FCFA »…).
4. Chaque valeur porte un **score de confiance** (checks passés + marge
   d'alignement) et les **checks de cohérence R1** (ADR-004) :
   - identité bilan : Total Actif = Total Passif ;
   - identité résultat : avant impôts + impôts + activités arrêtées = net consolidé ;
   - identité PNB : marge nette d'intérêts + revenus hors intérêts = produit net bancaire ;
   - taux de change implicite FCFA/$EU dans une bande plausible ;
   - unicité du libellé sur la page retenue.
5. Les concepts par action ne peuvent matcher que des lignes « par action »
   (garde-fou contre la confusion total distribué / par action).
6. Toute absence est sortie « non évalué » avec sa raison — jamais devinée.

## Conséquences

- Pilote pire cas validé : Ecobank ETIT (4 colonnes bimonnaies, document condensé
  BRVM) — 10/11 concepts, 10 valeurs confiance « high », dividende absent déclaré
  « non évalué ».
- Régression Sonatel : 5/5 valeurs identiques aux valeurs vérifiées par le
  propriétaire (y compris milliers à espaces et année précédente).
- `pipeline/extract.py` reste valable pour les concepts en prose ; le moteur
  géométrique devient la voie principale pour les états tabulaires.
- La vérification humaine (ADR-003) reste requise avant de lever la réserve
  `agent_extracted` ; les checks R1 automatisent le doute mais ne remplacent
  pas l'acceptation.

## Mise à jour backend (2026-12-06, DEC-006)

PyMuPDF devient le moteur de mots principal (pdfplumber en repli, `--backend`) :
valeurs strictement identiques sur les deux backends (ETIT 10/11, Sonatel 5/5),
~11× plus rapide, tokens plus propres. Docling et MinerU évalués et différés :
dépendances lourdes injustifiées pour des PDF natifs texte ; à réévaluer si PDF
scanné ou taux géométrique < 70 % sur un nouveau document.

Camelot (2.2.0) également évalué empiriquement : stream = clustering similaire au
nôtre mais sans couche sémantique ni checks ; lattice inopérant sur états sans
lignes tracées. Non retenu (DEC-006), réévaluation ciblée si tableaux réglés.

## Mise à jour exercices et specs (2026-12-06, pilote Solibra)

- **Détection des exercices** : chaque colonne hérite de l'année du token
  d'année le plus proche en x (rayon 150 pt) ; l'exercice courant est l'année
  max, le précédent l'année immédiatement inférieure détectée. L'ordre inversé
  des colonnes (Solibra : 2024 | 2025) est ainsi géré sans configuration.
  Repli sur l'heuristique de position (halves) si aucun token détecté.
- **Registre SPECS par société** (`--company`) : les libellés réels diffèrent
  par émetteur et référentiel comptable (IFRS vs SYSCOHADA) ; les specs
  déclaratives restent par société, la mécanique géométrique reste générique.
- **Pilote Solibra SLBC validé** : page unique de synthèse, deux tableaux côte
  à côte sur les mêmes lignes, ordre inversé — 6/6 valeurs cibles confiance
  « high », identité bilan vérifiée ; BPA et dividende par action déclarés
  « non évalués » (le bloc d'affectation en FCFA unitaires est exclu par
  construction : garde « par action » et absence de spec dividende total).
- **Limite backend documentée** : pdfplumber éclate les PDF à caractères
  espacés (SLBC : 0/8 en repli) — PyMuPDF requis pour cette famille ; le repli
  dégrade en « non évalués » sans inventer de valeurs. La fusion des nombres
  coupés concatène désormais sans espace (cas « 1 » + « 0.00 » → « 10.00 »),
  corrigeant un crash du repli pdfplumber présent depuis DEC-006.
