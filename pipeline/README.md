# pipeline/ — Outils Python locaux

Chaîne documentaire locale (Phase 3 du roadmap) : acquisition des publications BRVM → extraction (PyMuPDF, pdfplumber, OCR si besoin) → normalisation → JSON versionné dans `data/`.

Ces outils tournent **en local uniquement** : rien de ce répertoire n'est hébergé ni déployé.

## Règles

1. Conserver les originaux (couche A du Data Engine) et leurs empreintes.
2. Ne jamais confondre extraction brute et donnée validée (couches A→B→C→D du CDC §3.2).
3. Mesurer le taux d'extraction sur 2–3 émetteurs pilotes avant généralisation (RISQ-002).
4. Aucune donnée personnelle ne transite ici.

Statut : à construire — voir `docs/roadmap.md`.
