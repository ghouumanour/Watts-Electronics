# Journal des Décisions d'Architecture (ADR) — Watts AI Copilot

Ce document trace chaque décision technique structurante, les alternatives évaluées, les justifications et les compromis retenus.

---

## ADR-001 — Frontend : React + Vite + TypeScript
- **Statut** : Acceptée (Sprint 0)
- **Contexte** : Besoin d'un dashboard interactif moderne, d'un panneau Chatbot intégré, d'un contrôle Dashboard Copilot par liste blanche d'actions, de graphiques SHAP/KPI et d'un déploiement statique gratuit.
- **Alternatives évaluées** : Angular, Streamlit.
- **Décision** : **React 18/19 + Vite + TypeScript + Tailwind CSS + Recharts**.
- **Justification** : Compilation rapide sous Node 24, contrôle total sur le DOM/état sans exécution de JS arbitraire, déploiement statique gratuit (Vercel/Netlify/Nginx), séparation nette avec l'API FastAPI.

## ADR-002 — Backend : FastAPI + Python 3.12 (Monolithe modulaire)
- **Statut** : Acceptée (Sprint 0)
- **Contexte** : Le backend doit exposer des API REST sécurisées tout en intégrant Scikit-learn, XGBoost, SHAP, SQLGlot, RAG et ReportLab.
- **Alternatives évaluées** : Flask, NestJS + microservice Python séparé.
- **Décision** : **FastAPI** dans un environnement virtuel isolé `backend\.venv`.
- **Justification** : Même langage que la Data Science (zéro surcoût de sérialisation inter-services), validation stricte Pydantic v2, documentation OpenAPI automatique, async natif.

## ADR-003 — Base de données et RAG : PostgreSQL 16 + `pgvector`
- **Statut** : Acceptée (Sprint 0) — avec mécanisme de compatibilité locale documenté si Docker indisponible
- **Contexte** : Besoin de données relationnelles fiables, d'un **vrai compte SQL `READ-ONLY`** pour Text-to-SQL, et d'un stockage vectoriel pour le RAG.
- **Alternatives évaluées** : MySQL + ChromaDB, SQLite + ChromaDB.
- **Décision** : **PostgreSQL 16 + extension `pgvector`** via l'image Docker `pgvector/pgvector:pg16` en priorité.
- **Justification** : Un seul moteur à héberger (crucial pour les offres gratuites étudiantes), permissions SQL granulaires (`GRANT SELECT`), transactions fiables et recherche vectorielle SQL native.

## ADR-004 — Machine Learning & Explainable AI : Scikit-learn + XGBoost + SHAP
- **Statut** : Acceptée (Sprint 0)
- **Décision** : `Pipeline` Scikit-learn (`ColumnTransformer` + `SimpleImputer` + `OneHotEncoder`/`StandardScaler`) couplé à `XGBClassifier` et `shap.TreeExplainer`.
- **Justification** : Modèle performant sur données industrielles tabulaires, rapide sur CPU, reproductible avec seed fixe, et explications SHAP exactes et rapides via `TreeExplainer`.

## ADR-005 — Sécurité Text-to-SQL : `sqlglot` AST + Allowlist + Rôle `READ-ONLY`
- **Statut** : Acceptée (Sprint 0)
- **Décision** : Double barrière : validation syntaxique/AST via `sqlglot` + exécution sur connexion PostgreSQL `READ-ONLY` dédiée avec `statement_timeout` et `LIMIT` forcé.
- **Justification** : La sécurité ne repose jamais sur le prompt du LLM ; même si le LLM hallucinait une instruction destructive, l'AST et le SGBD la bloquent.

## ADR-006 — Authentification & Hachage Python 3.12 : `bcrypt` + `PyJWT`
- **Statut** : Acceptée (Sprint 0)
- **Décision** : Utilisation directe de `bcrypt` (et `PyJWT`) au lieu de `passlib`.
- **Justification** : `passlib` n'est plus maintenu et présente des incompatibilités connues avec `bcrypt >= 4.1` sous Python 3.12.

## ADR-007 — Architecture `LLMProvider` interchangeable
- **Statut** : Acceptée (Sprint 0)
- **Décision** : Interface abstraite `LLMProvider` avec 3 implémentations : `GeminiLLMProvider` (si `GEMINI_API_KEY` est fournie), `OllamaLLMProvider` (option locale), et `LocalDemoLLMProvider` (moteur déterministe/ancré clairement identifié si aucune clé externe n'est configurée).
- **Justification** : Garantit un fonctionnement 100 % testable hors ligne ou sans clé API tout en activant Gemini API dès qu'une clé valide est renseignée dans `.env`, sans jamais inventer de chiffres.

## ADR-008 — Génération PDF : `ReportLab` + `matplotlib`
- **Statut** : Acceptée (Sprint 0)
- **Décision** : `ReportLab` pour la composition PDF et `matplotlib` pour les graphiques PNG embarqués.
- **Justification** : Pur Python sans dépendances système GTK/Cairo complexes sous Windows (contrairement à WeasyPrint) tout en fonctionnant à l'identique dans Docker Linux.

## ADR-009 — Garde-fou Fail-Closed `APP_MODE`
- **Statut** : Acceptée (Sprint 0)
- **Décision** : Contrôle bloquant au démarrage du backend lorsque `APP_MODE=demo` : refus immédiat de démarrer si la chaîne de connexion DB, les chemins modèles ou les chemins corpus contiennent des motifs réservés Production ou si les secrets critiques manquent.

## ADR-010 — Compatibilité locale sans Docker démarré (SQLite RO + Vecteurs JSON)
- **Statut** : Acceptée (Sprint 2 / Sprint 15)
- **Contexte** : Sur le poste Windows local, le daemon Docker Desktop était arrêté au moment de l'exécution (`dockerDesktopLinuxEngine` absent).
- **Décision** : Conserver **PostgreSQL 16 + `pgvector`** (`docker-compose.yml`, `demo/schema.sql`, `watts_demo_ro`) comme cible principale de conteneurisation et d'hébergement Demo, tout en supportant un mode local SQLite avec URI physique **`?mode=ro` + `PRAGMA query_only = ON`** pour Text-to-SQL et un stockage vectoriel portable `VectorColumn(256)`.
- **Justification** : Permet d'exécuter, tester et démontrer 100 % des modules localement sans bloquer le développement lorsque Docker Desktop est arrêté, tout en restant prêt pour PostgreSQL + `pgvector` dès le démarrage de Docker ou en hébergement.
