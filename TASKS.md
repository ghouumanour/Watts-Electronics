# Suivi des Tâches (TASKS.md) — Watts AI Copilot

Légende des statuts : `[x]` Terminé et testé (`DONE`) | `[-]` En cours / Conditionnel (`PARTIAL`) | `[ ]` À faire (`TODO`)

## Sprint 0 — Audit et préparation locale
- [x] Vérifier dossier `C:\Users\DELL\Downloads\watts` et outils système (Git, Python 3.12, Node 24, npm 11, Docker 29) — **Commun**
- [x] Initialiser Git (`main`, `develop`) et créer `.gitignore` + `.env.example` sans secrets — **P2**
- [x] Créer environnement virtuel Python isolé `backend\.venv` et installer dépendances compatibles — **P2**
- [x] Créer documentation initiale (`README.md`, `DECISIONS.md`, `IMPLEMENTATION_PLAN.md`, `TASKS.md`, `docs/01`, `docs/08`) — **Commun**

## Sprint 1 — Conception technique
- [x] Rédiger `docs/02_ARCHITECTURE.md`, `docs/06_SECURITY.md`, `docs/09_TEST_PLAN.md` — **Commun**
- [x] Concevoir le schéma DB synthétique & formules KPI (`docs/03_DATABASE_SCHEMA.md`) — **P1**
- [x] Définir contrats API, auth JWT/RBAC et maquettes UI (`docs/07_API_DOCUMENTATION.md`) — **P2**

## Sprint 2 — Base de données et données synthétiques
- [x] Créer `demo/schema.sql` (PostgreSQL + `pgvector` + rôle `watts_demo_ro` `READ-ONLY`) — **P2**
- [x] Développer `demo/seed.py`, `demo/reset_db.py`, `demo/bootstrap.py` reproductibles (`seed=42`, 1 200 inspections) — **P1**
- [x] Tester l'intégrité des données et le blocage physique d'écriture en lecture seule — **Commun**

## Sprint 3 — Backend et API
- [x] Implémenter `app/core/` (config, Fail-Closed `APP_MODE`, bcrypt/JWT, RBAC, rate limit `slowapi`, logs expurgés) — **P2**
- [x] Implémenter services analytiques & KPI exacts + endpoints `/api/v1/analytics/*` — **P1 + P2**
- [x] Tests API & sécurité Fail-Closed avec Pytest — **Commun**

## Sprint 4 — Dashboard Frontend (Module 1)
- [x] Initialiser React + Vite + TypeScript + Tailwind + Recharts — **P2**
- [x] Écrans Login Demo, KPI principaux, graphiques temporels, répartition anomalies, filtres dynamiques — **P2**
- [x] Tests unitaires Vitest et compilation TypeScript/Vite (`npm test && npm run build`) — **Commun**

## Sprint 5 — Machine Learning Prediction (Module 5)
- [x] Pipeline preprocessing + entraînement `XGBoost` + validation croisée + métriques réelles (`docs/04`) — **P1**
- [x] Service inférence + endpoints `/ml/predict`, `/ml/predict-batch`, `/ml/metrics` + intégration UI — **P2**

## Sprint 6 — Chatbot IA (Module 2)
- [x] Interface Chatbot intégrée + sessions + historique DB (`chat_sessions`, `chat_messages`) — **P2**
- [x] Adaptateur `LLMProvider` interchangeable (`Gemini` / `Ollama` / `local_demo`) + garde-fous anti-hallucination — **P1 + P2**

## Sprint 7 — Text-to-SQL (Module 3)
- [x] Métadonnées schéma autorisé + génération SQL + tests requêtes françaises — **P1**
- [x] Validateur AST `sqlglot` (`SELECT` only, allowlist, `LIMIT`, timeout) + exécution `READ-ONLY` + tests injection — **P2**

## Sprint 8 — RAG (Module 4)
- [x] Corpus générique expurgé `demo/docs_rag/` + chunking + embeddings 256-dim + retrieval sourcé — **P1**
- [x] API RAG + citations et gestion honnête des questions hors corpus — **P2**

## Sprint 9 — AI Orchestrator (Module 7)
- [x] Classification sur 10 intentions + détection `OUT_OF_SCOPE` + contexte conversationnel — **P1**
- [x] Routeur central sécurisé avec validation backend des outils — **P2**

## Sprint 10 — Explainable AI / SHAP (Module 6)
- [x] Calcul SHAP global & local (`TreeExplainer`) + interprétation non causale — **P1**
- [x] API `/xai/*`, graphiques contributions positives/négatives + intégration Orchestrator — **P2**

## Sprint 11 — Dashboard Copilot (Module 8)
- [x] Liste blanche d'actions frontend autorisées + extraction de paramètres — **P1 + P2**
- [x] Application dynamique des filtres/onglets dans React sans exécution JS arbitraire — **P2**

## Sprint 12 — Smart Alerts (Module 9)
- [x] Moteur détection seuils/dérives statistiques vs défaillances confirmées — **P1**
- [x] API alertes, acquittement RBAC, historique, UI notifications + intégration Orchestrator — **P2**

## Sprint 13 — What-if Simulation (Module 10)
- [x] Simulateur en mémoire (zéro écriture DB, bornes variables, avertissement non-causal) — **P1**
- [x] API + interface comparative avant/après + intégration Orchestrator — **P2**

## Sprint 14 — Report Generator & AI Evaluation (Modules 11 & 12)
- [x] Dataset d'évaluation synthétique (18 requêtes) + calcul réel des 7 métriques IA — **P1**
- [x] Générateur PDF (`ReportLab` + `matplotlib`) + écran Evaluation + téléchargement sécurisé — **P2**

## Sprint 15 — Tests, Sécurité, Docker & Documentation
- [x] Suite complète Pytest (26/26), tests Vitest (3/3), build Vite, probe serveur Uvicorn live, audit sécurité Git — **Commun**
- [x] Finalisation des 14 documents obligatoires (`docs/01` à `docs/11` + `IMPLEMENTATION_PLAN.md`, `TASKS.md`, `DECISIONS.md`) — **Commun**
- [-] Validation syntaxique `docker-compose.yml` OK (`exit 0`) ; lancement effectif des conteneurs Docker à exécuter sur poste une fois Docker Desktop démarré — **P2**
