# Demo Environnement — Données 100 % Synthétiques

Ce répertoire contient exclusivement des artefacts de démonstration autonomes et reproductibles :
- `schema.sql` : schéma PostgreSQL + `pgvector` + création du rôle strictement `READ-ONLY` (`watts_demo_ro`).
- `seed.py` : générateur reproductible (`DEMO_SEED=42`) créant 4 lignes de production, 20 produits fictifs, 60 lots, 1 200 inspections qualité et les comptes utilisateurs Demo.
- `bootstrap.py` : initialise la base Demo, entraîne le modèle `XGBoost` Demo, indexe le corpus `docs_rag/` et calcule les Smart Alerts initiales.
- `reset_db.py` : réinitialise et repeuple proprement la base Demo.
- `docs_rag/` : documentation générique et expurgée pour le module RAG.

> **Rappel sécurité** : aucune donnée réelle ou confidentielle de Watts Electronics ne doit être placée ici.
