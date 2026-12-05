# 06 — Sécurité et Confidentialité — Watts AI Copilot

## 1. Principes non négociables
1. **Données synthétiques uniquement** : aucune donnée industrielle réelle dans le dépôt ou la démonstration.
2. **Zéro secret dans le code et Git** : variables chargées depuis l'environnement, `.env` dans `.gitignore`, `.env.example` neutre.
3. **Isolation des environnements** : bases, modèles, corpus RAG et identifiants indépendants entre Local, GitHub et Demo Professeur.

## 2. Mécanisme Fail-Closed (`APP_MODE`)
Au démarrage (`app/core/security_guard.py`), lorsque `APP_MODE=demo` :
- Vérifie que `JWT_SECRET_KEY` n'est pas la valeur placeholder par défaut (en dehors des tests unitaires marqués) et fait au moins 32 caractères.
- Inspecte `DATABASE_URL`, `DATABASE_RO_URL`, `ML_MODEL_DIR` et les chemins RAG contre `FORBIDDEN_PROD_PATTERNS` (`watts-prod`, `prod-db`, `production.watts`, `internal.watts`, `watts_real`, etc.).
- Refuse immédiatement de démarrer (`RuntimeError` critique) si un motif Production est détecté ou si le compte `DATABASE_RO_URL` est identique au compte applicatif en PostgreSQL.

## 3. Authentification & Autorisation (RBAC)
- Hachage des mots de passe via **`bcrypt`** (compatible Python 3.12).
- Jetons JWT signés (`HS256`, expiration configurable).
- Rôles :
  - `demo_viewer` : consultation dashboard, chat, XAI, What-if, PDF, évaluation (lecture/simulation).
  - `analyst` : + acquittement d'alertes, lancement évaluation IA, prédictions batch.
  - `admin` : + ré-indexation RAG Demo, gestion utilisateurs Demo.

## 4. Sécurité Text-to-SQL (Défense en profondeur)
1. **Validation AST via `sqlglot`** :
   - Parse strict en AST PostgreSQL.
   - Autorise uniquement **1 instruction unique** de type `Select`.
   - Rejette toute opération `Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Create`, `Command`, `Union` suspect, `Copy`, `Call`, `Execute`.
   - Bloque les fonctions système dangereuses (`pg_sleep`, `pg_read_file`, `lo_import`, `dblink`, etc.).
   - Vérifie chaque table et alias contre la **liste blanche autorisée** (`production_lines`, `products`, `batches`, `quality_inspections`, `ml_predictions`, `smart_alerts`).
   - Refuse explicitement les tables sensibles (`users`, `chat_sessions`, `chat_messages`, `rag_documents`, `rag_chunks`).
   - Impose automatiquement `LIMIT <= SQL_MAX_ROWS` (100 par défaut).
2. **Isolation SQL physique** :
   - Exécution via `DATABASE_RO_URL` sur le rôle PostgreSQL `watts_demo_ro` ne disposant **que** du droit `SELECT` sur les 6 tables analytiques autorisées.
   - `SET LOCAL statement_timeout = '5000ms'` sur chaque requête.

## 5. Sécurité Dashboard Copilot, Rate Limiting & Logs
- **Dashboard Copilot** : le LLM ou l'orchestrateur retourne un objet JSON validé contre une **liste blanche stricte d'actions** (`FILTER_STATUS`, `FILTER_CATEGORY`, `FILTER_MIN_RISK`, `FILTER_DATE_RANGE`, `SHOW_ANOMALIES`, `RESET_FILTERS`, `OPEN_TAB`). Aucune exécution `eval()` ou JavaScript dynamique.
- **Rate Limiting** : `slowapi` sur login (`10/min`), endpoints IA (`30/min`) et API générale (`120/min`).
- **Logs expurgés** : filtre de journalisation masquant `Authorization`, `password`, `token`, `GEMINI_API_KEY` et chaînes de connexion DB.
- **CORS** : liste explicite d'origines autorisées (`ALLOWED_ORIGINS`), jamais `*` avec credentials.
