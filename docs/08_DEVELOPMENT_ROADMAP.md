# 08 — Feuille de Route de Développement (Sprints 0 à 15)

Ce document décrit le découpage progressif du projet **Watts AI Copilot**, ses livrables et ses critères d'achèvement par Sprint.

| Sprint | Intitulé | Livrables principaux |
|---|---|---|
| **Sprint 0** | Audit & Préparation | Vérification poste, Git (`main`/`develop`), `.gitignore`, `.env.example`, `.venv`, docs socles |
| **Sprint 1** | Conception technique | `docs/02_ARCHITECTURE.md`, `docs/03_DATABASE_SCHEMA.md`, `docs/06_SECURITY.md`, `docs/07_API_DOCUMENTATION.md`, `docs/09_TEST_PLAN.md` |
| **Sprint 2** | Base de données & Seed synthétique | `demo/schema.sql`, `demo/seed.py` (seed=42), utilisateur `READ-ONLY`, tests intégrité |
| **Sprint 3** | Backend FastAPI & Sécurité | Core `APP_MODE` Fail-Closed, Auth JWT/RBAC, Rate Limit, Logs expurgés, Endpoints KPI/Produits |
| **Sprint 4** | Dashboard Frontend | Application React + Vite + TS, Login, KPI, Graphiques temporels, Filtres dynamiques |
| **Sprint 5** | Machine Learning Prediction | Preprocessing + `XGBoost` + évaluation + `/predict` + vue UI prédictions (`docs/04`) |
| **Sprint 6** | Chatbot IA | Interface Chat intégrée, sessions/historique, `LLMProvider` interchangeable |
| **Sprint 7** | Text-to-SQL sécurisé | Validateur AST `sqlglot`, liste blanche tables/colonnes, compte RO, exécution sécurisée |
| **Sprint 8** | RAG sourcé | Corpus générique `demo/docs_rag/`, chunking, embeddings, retrieval `pgvector`, citations |
| **Sprint 9** | AI Orchestrator | Routage des 10 intentions + détection `OUT_OF_SCOPE` + validation backend |
| **Sprint 10** | Explainable AI (SHAP) | `TreeExplainer` global & local, graphiques contributions, intégration Orchestrator |
| **Sprint 11** | Dashboard Copilot | Actions frontend sur liste blanche, pilotage des filtres depuis le chat |
| **Sprint 12** | Smart Alerts | Détection dérives/seuils, gravité, historique, UI alertes, intégration Orchestrator |
| **Sprint 13** | What-if Simulation | Simulateur virtuel sans écriture DB, comparaison avant/après, intégration Orchestrator |
| **Sprint 14** | Reports PDF & AI Evaluation | PDF `ReportLab`, dataset référence, calcul réel des 7 métriques (`docs/05`) |
| **Sprint 15** | Tests, Sécurité & Déploiement | Audit pré-push, Docker Compose, guides déploiement & démo (`docs/10`, `docs/11`) |
