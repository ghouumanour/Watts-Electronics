# 03 — Schéma de Base de Données Synthétique — Watts AI Copilot

> **Important** : Ce schéma est 100 % synthétique et conçu exclusivement pour l'environnement Demo. Il ne reproduit aucune base interne de Watts Electronics.

## 1. Tables autorisées en lecture seule (Analytics & Text-to-SQL)

### `production_lines`
- `id` (SERIAL PK)
- `line_code` (VARCHAR(32), UNIQUE, NOT NULL)
- `line_name` (VARCHAR(120), NOT NULL)
- `facility_zone` (VARCHAR(64), NOT NULL)
- `shift_capacity` (INTEGER, CHECK > 0)
- `created_at` (TIMESTAMP)

### `products`
- `id` (SERIAL PK)
- `sku` (VARCHAR(40), UNIQUE, NOT NULL)
- `product_name` (VARCHAR(150), NOT NULL)
- `category` (VARCHAR(64), NOT NULL, INDEX)
- `unit_cost_eur` (NUMERIC(10,2), CHECK >= 0)
- `target_cycle_time_sec` (FLOAT, CHECK > 0)
- `line_id` (INTEGER FK -> `production_lines.id`)
- `created_at` (TIMESTAMP)

### `batches`
- `id` (SERIAL PK)
- `batch_code` (VARCHAR(40), UNIQUE, NOT NULL)
- `line_id` (INTEGER FK -> `production_lines.id`)
- `shift` (VARCHAR(20), CHECK IN `('Morning', 'Afternoon', 'Night')`)
- `operator_team` (VARCHAR(40), NOT NULL)
- `units_produced` (INTEGER, CHECK > 0)
- `produced_at` (TIMESTAMP, INDEX)

### `quality_inspections`
- `id` (SERIAL PK)
- `product_id` (INTEGER FK -> `products.id`, INDEX)
- `batch_id` (INTEGER FK -> `batches.id`, INDEX)
- `inspected_at` (TIMESTAMP, INDEX)
- Variables capteurs / procédés :
  - `temperature_c` (FLOAT)
  - `vibration_mms` (FLOAT)
  - `voltage_v` (FLOAT)
  - `current_a` (FLOAT)
  - `humidity_pct` (FLOAT)
  - `cycle_time_sec` (FLOAT)
  - `solder_quality_score` (FLOAT)
  - `ambient_noise_db` (FLOAT)
  - `operating_hours` (FLOAT)
  - `maintenance_age_days` (INTEGER)
- Résultat qualité :
  - `status` (VARCHAR(20), CHECK IN `('CONFORME', 'DEFAILLANT')`)
  - `is_defective` (BOOLEAN, INDEX)
  - `anomaly_type` (VARCHAR(40))
  - `severity` (VARCHAR(20))

### `ml_predictions`
- `id` (SERIAL PK)
- `inspection_id` (INTEGER FK -> `quality_inspections.id`, UNIQUE)
- `product_id` (INTEGER FK -> `products.id`, INDEX)
- `model_version` (VARCHAR(40))
- `failure_probability` (FLOAT, CHECK 0..1)
- `predicted_defective` (BOOLEAN, INDEX)
- `threshold_used` (FLOAT)
- `risk_level` (VARCHAR(20))
- `predicted_at` (TIMESTAMP)

### `smart_alerts`
- `id` (SERIAL PK)
- `alert_code` (VARCHAR(40), UNIQUE)
- `alert_type` (VARCHAR(40)) — distingue `STATISTICAL_ANOMALY` d'une `CONFIRMED_FAILURE_SPIKE`
- `severity` (VARCHAR(20))
- `category` (VARCHAR(64))
- `line_code` (VARCHAR(32))
- `title` (VARCHAR(200))
- `description` (TEXT)
- `justification` (TEXT)
- `metric_value` (FLOAT)
- `threshold_value` (FLOAT)
- `is_acknowledged` (BOOLEAN)
- `detected_at` (TIMESTAMP, INDEX)

## 2. Tables techniques interdites au module Text-to-SQL
- `users` (authentification RBAC, hash bcrypt)
- `chat_sessions` / `chat_messages` (historique conversationnel)
- `rag_documents` / `rag_chunks` (corpus et embeddings `pgvector`)
- `ai_evaluations` (rapports de benchmark IA)

## 3. Formules KPI de référence (calculées côté SQL/Python uniquement)
- **Nombre de produits / inspections analysés** : `COUNT(quality_inspections.id)`
- **Nombre de produits conformes** : `COUNT(*) FILTER (WHERE is_defective = FALSE)`
- **Nombre de produits défaillants** : `COUNT(*) FILTER (WHERE is_defective = TRUE)`
- **Taux de défaillance (%)** : `100.0 * COUNT(défaillants) / NULLIF(COUNT(*), 0)`
- **Taux de prédiction positive (%)** : `100.0 * COUNT(predicted_defective = TRUE) / NULLIF(COUNT(ml_predictions.id), 0)`
