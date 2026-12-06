# pipeline/ — Outils Python locaux

Chaîne documentaire : acquisition des publications émetteurs → extraction des concepts clés → JSON versionnés dans `data/`. Ces outils tournent **en local uniquement** (rien n'est hébergé ni déployé).

## Installation

```bash
pip install -r pipeline/requirements.txt   # pypdf
```

## 1. Acquisition (téléchargement + empreinte + provenance)

```bash
python3 pipeline/acquire.py \
  --url "https://sonatel.sn/wp-content/uploads/2026/03/BRVM-FY-2025-FR-VF.pdf" \
  --doc-id SNTS-FY2025-FR --type financial_statements --company SNTS \
  --period-start 2025-01-01 --period-end 2025-12-31 --published-at 2026-02-16
```

- Télécharge le PDF dans `pipeline/originals/` (non commité, voir `.gitignore`).
- Écrit `data/documents/<DOC_ID>.json` : URL, `sha256`, taille, dates, droits, autorité de source.

## 2. Extraction (concepts clés + taux mesuré)

```bash
python3 pipeline/extract.py \
  --pdf pipeline/originals/SNTS-FY2025-FR.pdf \
  --doc-id SNTS-FY2025-FR --company SNTS --year 2025 \
  --source-name sonatel.sn --published-at 2026-02-16
```

- Écrit `data/statements/<COMPANY>/<YEAR>.json` : chaque valeur avec `concept`, valeur **publiée telle quelle**, unité, page source, et la colonne de l'année précédente quand disponible.
- Écrit `data/extraction-reports/<DOC_ID>.md` : tableau concept par concept, **taux d'extraction mesuré**, et liste de vérification humaine.

## Résultat pilote Sonatel FY2025 (06/12/2026)

- **Taux d'extraction : 100 % (11/11 concepts)** sur les états financiers consolidés IFRS (31 pages) : CA, résultat d'exploitation, résultat net (consolidé + part du groupe), BPA, capitaux propres (total + part du groupe), total actif, capital social, dividendes proposés (brut + net).
- Recoupement interne : CA 1 923 122 M XOF et résultat net 413 588 M XOF concordent avec la synthèse du rapport (1 923,1 Mds, marge 21,5 %).
- **Les valeurs restent en réserve** (`agent_extracted`) tant que le propriétaire n'a pas vérifié contre le PDF (ADR-003).

## Règles (ADR-003)

1. Original conservé en local avec empreinte ; jamais commité.
2. Valeur publiée recopiée telle quelle — la normalisation est une couche séparée et traçable.
3. Fréquence minimale, pas de contournement d'authentification, respect des sites émetteurs.
4. Toute nouvelle extension (nouvel émetteur) = nouvelles définitions de concepts dans `extract.py` + vérification humaine.
