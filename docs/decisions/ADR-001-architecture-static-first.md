# ADR-001 — Architecture static-first, GitHub Pages, moteurs TypeScript purs

Statut : **Décidé** (par le lead dev, réversible — voir procédure). Date : jalon socle.

## Contexte

CDC §7.2 propose Python/FastAPI + PostgreSQL comme pistes candidates « à confirmer », et impose un objectif de 0 € de coût récurrent (§7.2) et l'autonomie technique sans IA (§7.6). Le propriétaire demande l'hébergement du site via GitHub. Usage : un utilisateur unique (l'investisseur), univers BRVM (~48 sociétés), données financières annuelles/semestrielles — volume très faible.

## Décision

1. **Static-first** : le site est un bundle statique (Vite + React + TypeScript) déployé sur **GitHub Pages**. Coût récurrent : 0 €.
2. **Les moteurs D1–D5 et les formules sont des fonctions TypeScript pures** dans `engines/`, testées par Vitest. Aucune I/O, aucun réseau, aucun appel IA — conforme au principe « indépendance » du CDC.
3. **Les données vivent dans `data/`**, versionnées dans Git. Git fournit historisation, diff, reproducibilité et reconstruction d'un état passé — c'est l'implémentation la plus simple des exigences d'historisation et de traçabilité du CDC.
4. **La partie Python (CDC §7.2) est conservée mais déplacée en local** : le `pipeline/` extrait les documents PDF en JSON (`pipeline/` → `data/`), jamais hébergé. PostgreSQL est différé : SQLite éventuel en local si besoin, rien côté serveur.

## Conséquences

- Toute donnée sensible (portefeuille réel) est saisie **dans le navigateur** (localStorage) et jamais committée — à implémenter en Phase 7, et à vérifier (RISQ-004).
- Les recalculs lourds sont inutiles : volume faible, calculs côté client instantanés.
- Limite acceptée : pas de backend → pas de tâches planifiées serveur. Les mises à jour de données passent par des commits (pipeline local) — acceptable pour un utilisateur unique.
- Procédure de réversibilité : si un besoin serveur réel apparaît (multi-utilisateur, notifications), les moteurs restent réutilisables tels quels via un wrapper FastAPI.

## Alternatives écartées

- FastAPI + PostgreSQL dès V1 : coût, complexité d'exploitation, aucune valeur ajoutée pour un utilisateur unique (viol du principe de sobriété).
- Site sans moteur (tableurs) : aucune traçabilité ni test des formules.
