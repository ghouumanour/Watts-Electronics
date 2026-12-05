# Watts AI Copilot

> **Intelligent Data Analytics & Predictive Maintenance Platform** (Version Demo autonome sur données 100 % synthétiques)

Watts AI Copilot est une plateforme complète d'analyse industrielle et de maintenance prédictive assistée par Intelligence Artificielle.  
Ce dépôt contient **exclusivement** le code source, la génération de données synthétiques, le modèle Machine Learning de démonstration, un corpus RAG générique/expurgé, les tests automatisés et la configuration Docker/déploiement.

> [!CAUTION]
> **Confidentialité & Séparation stricte** : Ce projet ne contient **aucune donnée réelle**, **aucune base de production**, **aucun secret** et **aucun document confidentiel** de Watts Electronics. Toutes les données utilisées en local, sur GitHub et dans la démonstration hébergée sont générées de façon synthétique (`seed=42`).

---

## Architecture générale

- **Frontend** : React + Vite + TypeScript + Recharts + Tailwind CSS (Dashboard KPI, Filtres, Chatbot IA, Dashboard Copilot, Alertes, Simulateur What-if, Rapports PDF, AI Evaluation)
- **Backend** : FastAPI + Python 3.12 + Pydantic v2 + JWT/RBAC + Rate Limiting (`slowapi`) + Journalisation expurgée
- **Base de données** : PostgreSQL 16 + `pgvector` (avec séparation stricte entre compte applicatif et compte **`READ-ONLY`** dédié à Text-to-SQL & Analytics)
- **Moteur IA (`ai_engine/`)** :
  - **ML** : Scikit-learn `Pipeline` + `XGBoost` (prédiction de défaillance unitaire et par lot)
  - **Explainable AI** : `SHAP` (`TreeExplainer` global & local, contributions réelles)
  - **Text-to-SQL** : Validation AST stricte via `sqlglot` (`SELECT` uniquement, allowlist tables/colonnes, `LIMIT` forcé, timeout, compte `READ-ONLY`)
  - **RAG** : Embeddings + recherche vectorielle (`pgvector` / store vectoriel abstrait) sur corpus expurgé avec citations sourcées
  - **LLM** : Interface `LLMProvider` interchangeable (`Gemini API` si clé configurée, `Ollama` local, ou mode `local_demo` déterministe clairement identifié)
  - **AI Orchestrator** : Classification sur 10 intentions + détection `OUT_OF_SCOPE` + validation backend stricte
  - **Smart Alerts**, **What-if Simulation** (sans écriture DB), **Report Generator** (PDF via `ReportLab` + `matplotlib`), **AI Evaluation** (métriques réelles)

---

## Prérequis

- Windows 10/11 (ou Linux/macOS)
- Python 3.12+
- Node.js 20+ et npm
- Docker Desktop (recommandé pour PostgreSQL 16 + `pgvector` et lancement unifié)

---

## Démarrage rapide (après installation complète)

1. **Copier la configuration d'environnement** (ne jamais commiter `.env`) :
   ```bat
   copy .env.example .env
   ```
2. **Lancer avec Docker Compose** :
   ```bat
   docker-compose up --build
   ```
3. **Ou en développement local sous Windows CMD** :
   - Backend :
     ```bat
     cd backend
     .venv\Scripts\activate
     uvicorn app.main:app --reload --port 8000
     ```
   - Frontend :
     ```bat
     cd frontend
     npm run dev
     ```

Les guides complets d'architecture, de sécurité, de tests et de démonstration se trouvent dans [`docs/`](./docs).
