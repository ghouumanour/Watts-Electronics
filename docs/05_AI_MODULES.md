# 05 — Documentation des Modules IA — Watts AI Copilot

## 1. AI Orchestrator (`ai_engine/orchestrator/orchestrator.py`)
Moteur central routant chaque question en langage naturel vers l'une des **10 intentions** :
1. `STATISTICS` -> `analytics_service.get_kpis` & `get_anomalies_breakdown`
2. `DATA_QUERY` -> `TextToSQLService`
3. `PREDICTION` -> `MLService.predict_one`
4. `EXPLANATION` -> `ShapService.explain_local`
5. `DOCUMENT_SEARCH` -> `RagService.answer_question`
6. `DASHBOARD_ACTION` -> validation liste blanche `ALLOWED_COPILOT_ACTIONS`
7. `ALERT_ANALYSIS` -> `alerts_service`
8. `WHAT_IF` -> `WhatIfSimulator` (en mémoire uniquement)
9. `REPORT_GENERATION` -> `report_service.generate_quality_report_pdf`
10. `OUT_OF_SCOPE` -> refus poli hors périmètre

Le contexte conversationnel récent (`last_sku`, `last_inspection_id`) est conservé pour comprendre les questions de suivi.

## 2. Architecture `LLMProvider` interchangeable (`ai_engine/llm/provider.py`)
- `GeminiLLMProvider` : activé automatiquement lorsque `GEMINI_API_KEY` est renseignée dans `.env` (hors Git).
- `OllamaLLMProvider` : activé si `LLM_PROVIDER=ollama` pour inférence locale.
- `LocalDemoLLMProvider` (`mode="local_demo"`) : mode déterministe ancré sur les faits calculés en base, utilisé par défaut si aucune clé externe n'est fournie.

## 3. Text-to-SQL (`ai_engine/text_to_sql/`)
- `SQLValidator` (`sqlglot`) : 1 seule instruction `SELECT`, blocage DDL/DML/fonctions système, liste blanche des 6 tables analytiques, `LIMIT <= 100`.
- Exécution stricte sur `DATABASE_RO_URL` (rôle PostgreSQL `watts_demo_ro` / SQLite `mode=ro`).

## 4. RAG (`ai_engine/rag/`)
- Corpus générique Demo dans `demo/docs_rag/`.
- Embeddings L2-normalisés de dimension `256` (`LocalHashingEmbeddingProvider`), stockés dans `rag_chunks.embedding` (`pgvector VECTOR(256)`).
- Seuil de pertinence (`RAG_SIMILARITY_THRESHOLD`) : retourne explicitement l'absence de source fiable plutôt que d'halluciner.

## 5. Smart Alerts, What-if, PDF & AI Evaluation
- **Smart Alerts** (`backend/app/services/alerts_service.py`) : distingue `CONFIRMED_FAILURE_SPIKE`/`CATEGORY_RISK` des `STATISTICAL_ANOMALY`/`SENSOR_DRIFT`.
- **What-if** (`ai_engine/what_if/simulator.py`) : simulation 100 % en mémoire, bornes physiques validées, zéro écriture base.
- **PDF** (`backend/app/services/report_service.py`) : génération `ReportLab` + graphiques `matplotlib`.
- **AI Evaluation** (`ai_engine/evaluation/evaluator.py`) : benchmark réel sur 18 requêtes couvrant les 10 intentions, SQL, RAG, Copilot et Out-of-Scope.
