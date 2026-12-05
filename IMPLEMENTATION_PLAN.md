# Plan d'Implémentation — Watts AI Copilot

## 1. Principes directeurs
- **Autonomie Demo & Zéro donnée confidentielle** : 100 % des données, modèles et documents du dépôt sont synthétiques ou génériques.
- **Séparation 3 environnements** : Local (`C:\Users\DELL\Downloads\watts`), GitHub (code + seed + docs + Docker sans `.env`), Demo Professeur (hébergement autonome).
- **Développement incrémental vérifié** : chaque Sprint passe par implémentation -> tests automatisés -> validation -> mise à jour documentaire.

## 2. Ordre d'exécution des Sprints (0 à 15)

| Sprint | Objectif principal | Modules couverts | Dépendances |
|---|---|---|---|
| **Sprint 0** | Audit poste, choix stack, Git, `.gitignore`, `.env.example`, squelette | Socle | Poste Windows vérifié |
| **Sprint 1** | Architecture, schéma DB, contrats API, sécurité, User Stories | Socle & Docs | Sprint 0 |
| **Sprint 2** | Base PostgreSQL + `pgvector`, rôle `READ-ONLY`, `demo/seed.py` (seed=42) | DB Synthétique | Sprint 1 |
| **Sprint 3** | FastAPI, Fail-Closed `APP_MODE`, JWT/RBAC, Rate Limit, KPI & CRUD lecture | Backend Core | Sprint 2 |
| **Sprint 4** | React + Vite + TS, Login, Dashboard KPI, graphiques temporels, filtres | M1 Dashboard | Sprint 3 |
| **Sprint 5** | Dataset ML, preprocessing, `XGBoost`, évaluation, API `/predict`, UI prédictions | M5 ML Prediction | Sprints 2–4 |
| **Sprint 6** | Chatbot UI, sessions/historique, `LLMProvider`, détection intentions V1 | M2 Chatbot | Sprints 3–5 |
| **Sprint 7** | Text-to-SQL : schéma autorisé, génération, `sqlglot` AST, compte RO | M3 Text-to-SQL | Sprints 2, 3, 6 |
| **Sprint 8** | RAG : corpus `demo/docs_rag/`, chunking, embeddings, `pgvector`, citations | M4 RAG | Sprints 2, 6 |
| **Sprint 9** | AI Orchestrator unifié (10 intentions + `OUT_OF_SCOPE` + validation) | M7 Orchestrator | Sprints 5–8 |
| **Sprint 10** | Explainable AI (`SHAP` global/local + UI + outil `EXPLANATION`) | M6 SHAP | Sprints 5, 9 |
| **Sprint 11** | Dashboard Copilot (liste blanche d'actions UI + outil `DASHBOARD_ACTION`) | M8 Copilot | Sprints 4, 9 |
| **Sprint 12** | Smart Alerts (anomalies statistiques, seuils, gravité, historique, UI) | M9 Smart Alerts | Sprints 3, 9 |
| **Sprint 13** | What-if Simulation (en mémoire, comparaison avant/après, non-causalité) | M10 What-if | Sprints 5, 9, 10 |
| **Sprint 14** | Générateur PDF (`ReportLab`) + AI Evaluation (dataset + métriques réelles) | M11 PDF & M12 Eval | Sprints 3–13 |
| **Sprint 15** | Tests complets, audit sécurité pré-push, Docker Compose, guides déploiement | Production Demo | Sprints 0–14 |

## 3. Matrice des responsabilités P1 / P2
- **P1 (Data Science & IA)** : schéma analytique & synthétique, `seed.py`, KPI mathématiques, ML & preprocessing, SHAP, Text-to-SQL sémantique, RAG/embeddings, anomalies, What-if, évaluation IA.
- **P2 (Backend, Frontend & Intégration)** : FastAPI, sécurité/Auth/RBAC, Fail-Closed, validateur SQL, routes API, UI React complète, Dashboard Copilot, génération PDF, Docker & déploiement, gestion GitHub.
- **Commun** : architecture, contrats API, AI Orchestrator, tests d'intégration & sécurité, documentation (`docs/01` à `docs/11`), scénario de démonstration.
