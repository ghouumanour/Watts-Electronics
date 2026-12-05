# 09 — Plan de Tests — Watts AI Copilot

## 1. Stratégie de test
Tous les tests sont exécutés automatiquement via `pytest` (backend + modules IA + sécurité) et `npm run build` / tests unitaires (frontend).

## 2. Catégories de tests obligatoires
1. **Tests de sécurité & Fail-Closed (`test_security.py`)** :
   - Refus de démarrage en `APP_MODE=demo` si `DATABASE_URL` ou `ML_MODEL_DIR` contient un motif Production (`watts-prod`, `prod-db`).
   - Accès refusé sans JWT sur les endpoints protégés (`401`) et contrôle RBAC (`403`).
   - Vérification qu'aucun secret/mot de passe n'apparaît dans les réponses API ou logs.
2. **Tests Text-to-SQL (`test_text_to_sql.py`)** :
   - Validation réussie des `SELECT` légitimes sur tables autorisées.
   - Rejet systématique de `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, requêtes multiples (`;`), `SELECT * FROM users`, `pg_sleep`.
   - Application forcée de `LIMIT <= 100`.
3. **Tests Base synthétique & Analytics (`test_analytics.py`)** :
   - Reproductibilité du générateur (`seed=42`).
   - Exactitude mathématique des KPI (`total == conformes + défaillants`, cohérence taux de défaillance).
4. **Tests ML & SHAP (`test_ml_xai.py`)** :
   - Prédiction unitaire et batch cohérente (`0 <= proba <= 1`).
   - Seuil configurable modifiant la classe prédite quand attendu.
   - Somme des contributions SHAP cohérente avec l'écart à la valeur de base (`TreeExplainer`).
   - Simulation What-if ne modifiant aucune ligne en base de données.
5. **Tests RAG & Orchestrator (`test_rag_orchestrator.py`)** :
   - Retrieval pertinent sur requêtes métier et fallback honnête sur questions hors corpus.
   - Classification correcte des 10 intentions + `OUT_OF_SCOPE`.
   - Validation stricte des actions Dashboard Copilot (rejet d'actions hors liste blanche).
6. **Tests Rapports PDF & AI Evaluation (`test_reports_eval.py`)** :
   - Génération d'un PDF non vide avec en-tête valide `%PDF-`.
   - Exécution réelle du benchmark d'évaluation et calcul non nul des métriques.
