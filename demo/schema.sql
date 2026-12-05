-- =============================================================================
-- WATTS AI COPILOT — Schéma PostgreSQL + pgvector (100% DEMO / SYNTHÉTIQUE)
-- Aucun lien avec une base de production Watts Electronics.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS vector;

-- 1. Utilisateurs Demo (STRICTEMENT INTERDIT au module Text-to-SQL)
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(150) UNIQUE NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL CHECK (role IN ('admin', 'analyst', 'demo_viewer')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Lignes de production synthétiques (Autorisé READ-ONLY)
CREATE TABLE IF NOT EXISTS production_lines (
    id SERIAL PRIMARY KEY,
    line_code VARCHAR(32) UNIQUE NOT NULL,
    line_name VARCHAR(120) NOT NULL,
    facility_zone VARCHAR(64) NOT NULL,
    shift_capacity INTEGER NOT NULL CHECK (shift_capacity > 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. Produits électroniques fictifs (Autorisé READ-ONLY)
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(40) UNIQUE NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    category VARCHAR(64) NOT NULL,
    unit_cost_eur NUMERIC(10, 2) NOT NULL CHECK (unit_cost_eur >= 0),
    target_cycle_time_sec DOUBLE PRECISION NOT NULL CHECK (target_cycle_time_sec > 0),
    line_id INTEGER NOT NULL REFERENCES production_lines(id) ON DELETE RESTRICT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_products_line_id ON products(line_id);

-- 4. Lots de production (Autorisé READ-ONLY)
CREATE TABLE IF NOT EXISTS batches (
    id SERIAL PRIMARY KEY,
    batch_code VARCHAR(40) UNIQUE NOT NULL,
    line_id INTEGER NOT NULL REFERENCES production_lines(id) ON DELETE RESTRICT,
    shift VARCHAR(20) NOT NULL CHECK (shift IN ('Morning', 'Afternoon', 'Night')),
    operator_team VARCHAR(40) NOT NULL,
    units_produced INTEGER NOT NULL CHECK (units_produced > 0),
    produced_at TIMESTAMP NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_batches_produced_at ON batches(produced_at);
CREATE INDEX IF NOT EXISTS idx_batches_line_id ON batches(line_id);

-- 5. Inspections qualité et variables capteurs (Autorisé READ-ONLY)
CREATE TABLE IF NOT EXISTS quality_inspections (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE RESTRICT,
    inspected_at TIMESTAMP NOT NULL,
    temperature_c DOUBLE PRECISION NOT NULL,
    vibration_mms DOUBLE PRECISION NOT NULL,
    voltage_v DOUBLE PRECISION NOT NULL,
    current_a DOUBLE PRECISION NOT NULL,
    humidity_pct DOUBLE PRECISION NOT NULL,
    cycle_time_sec DOUBLE PRECISION NOT NULL,
    solder_quality_score DOUBLE PRECISION NOT NULL CHECK (solder_quality_score >= 0 AND solder_quality_score <= 100),
    ambient_noise_db DOUBLE PRECISION NOT NULL,
    operating_hours DOUBLE PRECISION NOT NULL CHECK (operating_hours >= 0),
    maintenance_age_days INTEGER NOT NULL CHECK (maintenance_age_days >= 0),
    status VARCHAR(20) NOT NULL CHECK (status IN ('CONFORME', 'DEFAILLANT')),
    is_defective BOOLEAN NOT NULL,
    anomaly_type VARCHAR(40) NOT NULL,
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('NONE', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'))
);
CREATE INDEX IF NOT EXISTS idx_inspections_product_id ON quality_inspections(product_id);
CREATE INDEX IF NOT EXISTS idx_inspections_batch_id ON quality_inspections(batch_id);
CREATE INDEX IF NOT EXISTS idx_inspections_inspected_at ON quality_inspections(inspected_at);
CREATE INDEX IF NOT EXISTS idx_inspections_is_defective ON quality_inspections(is_defective);
CREATE INDEX IF NOT EXISTS idx_inspections_anomaly_type ON quality_inspections(anomaly_type);

-- 6. Prédictions ML (Autorisé READ-ONLY)
CREATE TABLE IF NOT EXISTS ml_predictions (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER UNIQUE NOT NULL REFERENCES quality_inspections(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    model_version VARCHAR(40) NOT NULL,
    failure_probability DOUBLE PRECISION NOT NULL CHECK (failure_probability >= 0 AND failure_probability <= 1),
    predicted_defective BOOLEAN NOT NULL,
    threshold_used DOUBLE PRECISION NOT NULL CHECK (threshold_used >= 0 AND threshold_used <= 1),
    risk_level VARCHAR(20) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    predicted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_predictions_product_id ON ml_predictions(product_id);
CREATE INDEX IF NOT EXISTS idx_predictions_predicted_defective ON ml_predictions(predicted_defective);
CREATE INDEX IF NOT EXISTS idx_predictions_probability ON ml_predictions(failure_probability);

-- 7. Alertes intelligentes (Autorisé READ-ONLY)
CREATE TABLE IF NOT EXISTS smart_alerts (
    id SERIAL PRIMARY KEY,
    alert_code VARCHAR(40) UNIQUE NOT NULL,
    alert_type VARCHAR(40) NOT NULL CHECK (alert_type IN ('STATISTICAL_ANOMALY', 'CONFIRMED_FAILURE_SPIKE', 'CATEGORY_RISK', 'SENSOR_DRIFT')),
    severity VARCHAR(20) NOT NULL CHECK (severity IN ('INFO', 'WARNING', 'HIGH', 'CRITICAL')),
    category VARCHAR(64),
    line_code VARCHAR(32),
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    justification TEXT NOT NULL,
    metric_value DOUBLE PRECISION NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,
    is_acknowledged BOOLEAN NOT NULL DEFAULT FALSE,
    detected_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_alerts_detected_at ON smart_alerts(detected_at);
CREATE INDEX IF NOT EXISTS idx_alerts_severity ON smart_alerts(severity);

-- 8. Sessions et historique Chatbot (INTERDIT au Text-to-SQL)
CREATE TABLE IF NOT EXISTS chat_sessions (
    id SERIAL PRIMARY KEY,
    session_uuid VARCHAR(64) UNIQUE NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL DEFAULT 'Nouvelle conversation',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id SERIAL PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
    sender VARCHAR(16) NOT NULL CHECK (sender IN ('user', 'assistant')),
    message_text TEXT NOT NULL,
    intent VARCHAR(40),
    confidence DOUBLE PRECISION,
    llm_mode VARCHAR(32),
    generated_sql TEXT,
    sources_json TEXT,
    copilot_actions_json TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);

-- 9. Corpus et vecteurs RAG (INTERDIT au Text-to-SQL)
CREATE TABLE IF NOT EXISTS rag_documents (
    id SERIAL PRIMARY KEY,
    doc_key VARCHAR(120) UNIQUE NOT NULL,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(64) NOT NULL,
    source_path VARCHAR(255) NOT NULL,
    is_sanitized_demo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rag_chunks (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES rag_documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding vector(256) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_rag_chunks_doc_id ON rag_chunks(document_id);

-- 10. Historique des évaluations IA réelles (INTERDIT au Text-to-SQL)
CREATE TABLE IF NOT EXISTS ai_evaluations (
    id SERIAL PRIMARY KEY,
    run_name VARCHAR(120) NOT NULL,
    llm_mode VARCHAR(32) NOT NULL,
    total_questions INTEGER NOT NULL,
    intent_accuracy DOUBLE PRECISION NOT NULL,
    answer_accuracy DOUBLE PRECISION NOT NULL,
    sql_execution_accuracy DOUBLE PRECISION NOT NULL,
    rag_retrieval_quality DOUBLE PRECISION NOT NULL,
    out_of_scope_accuracy DOUBLE PRECISION NOT NULL,
    unjustified_response_rate DOUBLE PRECISION NOT NULL,
    avg_response_time_ms DOUBLE PRECISION NOT NULL,
    details_json TEXT NOT NULL,
    executed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- Rôle PostgreSQL STRICTEMENT READ-ONLY pour Text-to-SQL
-- (Exécuté par script d'init Docker / Postgres)
-- =============================================================================
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'watts_demo_ro') THEN
        CREATE ROLE watts_demo_ro WITH LOGIN PASSWORD 'watts_ro_demo_pass';
    END IF;
END
$$;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM watts_demo_ro;
GRANT USAGE ON SCHEMA public TO watts_demo_ro;
GRANT SELECT ON production_lines, products, batches, quality_inspections, ml_predictions, smart_alerts TO watts_demo_ro;
