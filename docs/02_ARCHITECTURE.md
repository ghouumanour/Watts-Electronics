# 02 — Architecture Technique — Watts AI Copilot

## 1. Vue d'ensemble
Watts AI Copilot suit une architecture **monolithique modulaire** à deux couches principales (Frontend SPA + Backend FastAPI intégrant `ai_engine/`) appuyée sur **PostgreSQL 16 + pgvector**.

```text
+-------------------------------------------------------------------------+
|                        FRONTEND SPA (React + Vite + TS)                 |
|  - Dashboard KPI & Graphiques    - Chatbot & Dashboard Copilot          |
|  - Prédictions ML & SHAP UI      - Smart Alerts & Simulateur What-if    |
|  - Générateur PDF                - AI Evaluation Dashboard              |
+------------------------------------+------------------------------------+
                                     | HTTPS / JSON (JWT + CORS strict)
                                     v
+-------------------------------------------------------------------------+
|                    BACKEND API (FastAPI + Pydantic v2)                  |
|  Core : Fail-Closed APP_MODE | Auth JWT/RBAC | Rate Limit | Redact Logs |
|  Services : Analytics | ML | XAI | Alerts | Reports | Evaluation        |
+------------------+-----------------------------------+------------------+
                   |                                   |
                   v                                   v
+----------------------------------+  +-----------------------------------+
|      AI ENGINE (ai_engine/)      |  |    POSTGRESQL 16 + PGVECTOR       |
|  - AI Orchestrator (10 intents)  |  |  - Compte App (sessions, alerts)  |
|  - Text-to-SQL (sqlglot AST)     |  |  - Compte READ-ONLY (Text-to-SQL) |
|  - RAG (Chunking + Embeddings)   |  |  - Vecteurs RAG (rag_chunks)      |
|  - LLMProvider (Gemini/Ollama/   |  +-----------------------------------+
|    LocalDemo clairement marqué)  |
|  - ML (Scikit-learn + XGBoost)   |
|  - SHAP (TreeExplainer)          |
|  - What-if Simulator (in-memory) |
+----------------------------------+
```

## 2. Séparation des 3 environnements
1. **Environnement A — Développement Local** (`C:\Users\DELL\Downloads\watts`) : base Demo locale, modèle Demo entraîné localement, `.env` ignoré par Git.
2. **Environnement B — GitHub** : code source, scripts synthétiques, corpus RAG générique, tests, Docker, documentation, `.env.example`. Zéro donnée réelle, zéro `.env`, zéro secret.
3. **Environnement C — Démonstration Professeur** : déploiement autonome hébergeant son propre frontend, backend, base Demo synthétique, modèle ML Demo et secrets hébergeur.

## 3. Flux principaux
- **Question utilisateur -> Chatbot** :
  `POST /api/v1/chat/ask` -> Authentification JWT -> Rate Limit -> Validation Pydantic -> `AI Orchestrator` (classification d'intention + confiance) -> Exécution du service validé (`Analytics` / `Text-to-SQL` / `ML` / `SHAP` / `RAG` / `Copilot` / `Alerts` / `What-if` / `Report`) -> Réponse structurée avec sources, mode LLM et actions frontend autorisées.
- **Sécurité Text-to-SQL** :
  Question -> Génération SQL -> `SQLValidator` (`sqlglot` AST : `SELECT` unique, liste blanche tables/colonnes, blocage DDL/DML, `LIMIT <= 100`) -> Connexion PostgreSQL **READ-ONLY** avec `statement_timeout = 5s` -> Résultat -> Synthèse chiffrée fidèle.
