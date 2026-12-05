# 07 — Documentation des API REST — Watts AI Copilot

Préfixe global : `/api/v1` — Documentation interactive générée automatiquement par FastAPI sur `/docs` (OpenAPI 3.1).

## 1. Santé & Système
- `GET /api/v1/health` : état du service, `app_mode`, statut base de données, statut modèle ML, mode LLM actif (`gemini` | `ollama` | `local_demo`).

## 2. Authentification (`/api/v1/auth`)
- `POST /api/v1/auth/login` : connexion par email + mot de passe -> retourne `access_token` (JWT Bearer) + profil utilisateur (`role`).
- `GET /api/v1/auth/me` : retourne l'utilisateur connecté.

## 3. Dashboard & Analytics (`/api/v1/analytics`)
- `GET /api/v1/analytics/kpis` : KPI calculés en base (total analysés, conformes, défaillants, taux de défaillance, taux de risque ML, alertes actives) filtrables par `start_date`, `end_date`, `category`, `status`, `min_risk`.
- `GET /api/v1/analytics/trends` : évolution temporelle des inspections et défaillances.
- `GET /api/v1/analytics/anomalies` : répartition par type d'anomalie et gravité.
- `GET /api/v1/analytics/products` : liste paginée, filtrée et recherchée des produits avec dernière inspection et prédiction ML associée.

## 4. Machine Learning & Explainable AI (`/api/v1/ml`, `/api/v1/xai`)
- `POST /api/v1/ml/predict` : prédiction unitaire (variables capteurs + seuil optionnel) -> `failure_probability`, `predicted_defective`, `risk_level`, `threshold_used`, `model_version`.
- `POST /api/v1/ml/predict-batch` : prédiction sur liste de produits.
- `GET /api/v1/ml/metrics` : métriques réelles d'évaluation du modèle Demo (Accuracy, Precision, Recall, F1, ROC-AUC).
- `GET /api/v1/xai/global` : importance globale SHAP des variables.
- `POST /api/v1/xai/local` : explication SHAP locale d'une inspection ou d'un vecteur de features (valeur de base, contributions positives/négatives, texte explicatif non causal).

## 5. Chatbot, Orchestrateur, Text-to-SQL & RAG (`/api/v1/chat`, `/api/v1/sql`, `/api/v1/rag`)
- `GET /api/v1/chat/sessions` : liste des sessions de l'utilisateur.
- `GET /api/v1/chat/sessions/{session_id}` : historique des messages.
- `POST /api/v1/chat/ask` : envoie un message en français -> passe par `AI Orchestrator` (10 intentions + `OUT_OF_SCOPE`) -> retourne réponse, intention, confiance, données vérifiées, sources RAG, requête SQL éventuelle, actions Dashboard Copilot validées et `llm_mode`.
- `POST /api/v1/sql/query` : exécution directe contrôlée d'une question Text-to-SQL (avec validation `sqlglot` + compte RO).
- `POST /api/v1/rag/search` : recherche sémantique sourcée dans `demo/docs_rag/`.

## 6. Smart Alerts, What-if, PDF & AI Evaluation
- `GET /api/v1/alerts` : liste et historique des alertes intelligentes.
- `POST /api/v1/alerts/refresh` : recalcule les alertes statistiques et de dépassement de seuils.
- `POST /api/v1/alerts/{alert_id}/ack` : acquittement d'une alerte (`analyst`/`admin`).
- `POST /api/v1/what-if/simulate` : simulation virtuelle avant/après sans écriture DB.
- `POST /api/v1/reports/generate` : génère et télécharge un rapport PDF complet (`ReportLab`).
- `GET /api/v1/evaluation/latest` et `POST /api/v1/evaluation/run` : exécute et retourne les métriques réelles d'évaluation IA sur le dataset de référence.
