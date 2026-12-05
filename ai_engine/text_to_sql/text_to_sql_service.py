from __future__ import annotations

import re
from typing import Any

import sqlglot
from sqlalchemy import text
from sqlalchemy.orm import Session

from ai_engine.llm.provider import LLMProvider, LocalDemoLLMProvider, get_llm_provider
from ai_engine.text_to_sql.sql_validator import SQLValidationError, SQLValidator
from app.core.config import get_settings

AUTHORIZED_SCHEMA_DOC = """
Tables autorisées en lecture seule (PostgreSQL) :
1. production_lines (id, line_code, line_name, facility_zone, shift_capacity)
2. products (id, sku, product_name, category, unit_cost_eur, target_cycle_time_sec, line_id)
3. batches (id, batch_code, line_id, shift, operator_team, units_produced, produced_at)
4. quality_inspections (id, product_id, batch_id, inspected_at, temperature_c, vibration_mms, voltage_v, current_a, humidity_pct, cycle_time_sec, solder_quality_score, ambient_noise_db, operating_hours, maintenance_age_days, status, is_defective, anomaly_type, severity)
5. ml_predictions (id, inspection_id, product_id, model_version, failure_probability, predicted_defective, threshold_used, risk_level, predicted_at)
6. smart_alerts (id, alert_code, alert_type, severity, category, line_code, title, description, justification, metric_value, threshold_value, is_acknowledged, detected_at)
"""


def _deterministic_nl_to_sql(question: str) -> str:
    q = question.lower().strip()

    # Détection explicite d'intentions dangereuses / tables sensibles pour tester aussi le validateur
    if any(kw in q for kw in ("drop ", "delete ", "insert ", "update ", "truncate ", "alter ")):
        return q
    if "users" in q or "mot de passe" in q or "password" in q:
        return "SELECT id, email FROM users LIMIT 10"

    if ("anomalie" in q or "anomalies" in q) and ("fréquent" in q or "frequent" in q or "top" in q or "répartition" in q):
        return (
            "SELECT anomaly_type, COUNT(*) AS total_anomalies "
            "FROM quality_inspections "
            "WHERE anomaly_type <> 'NONE' "
            "GROUP BY anomaly_type "
            "ORDER BY total_anomalies DESC LIMIT 10"
        )

    if ("risque" in q or "risqué" in q or "probabilit" in q) and ("produit" in q or "produits" in q or "top" in q or "plus" in q):
        return (
            "SELECT p.sku, p.product_name, p.category, "
            "ROUND(CAST(AVG(mp.failure_probability) * 100 AS NUMERIC), 2) AS avg_risk_pct, "
            "COUNT(mp.id) AS inspections_count "
            "FROM ml_predictions mp "
            "JOIN products p ON mp.product_id = p.id "
            "GROUP BY p.sku, p.product_name, p.category "
            "ORDER BY avg_risk_pct DESC LIMIT 10"
        )

    if ("ligne" in q or "lignes" in q) and ("défaillance" in q or "defaillance" in q or "taux" in q or "risque" in q):
        return (
            "SELECT pl.line_code, pl.line_name, COUNT(qi.id) AS total_inspections, "
            "SUM(CASE WHEN qi.is_defective THEN 1 ELSE 0 END) AS defective_count, "
            "ROUND(CAST(100.0 * SUM(CASE WHEN qi.is_defective THEN 1 ELSE 0 END) / NULLIF(COUNT(qi.id), 0) AS NUMERIC), 2) AS failure_rate_pct "
            "FROM quality_inspections qi "
            "JOIN products p ON qi.product_id = p.id "
            "JOIN production_lines pl ON p.line_id = pl.id "
            "GROUP BY pl.line_code, pl.line_name "
            "ORDER BY failure_rate_pct DESC LIMIT 10"
        )

    if ("catégorie" in q or "categorie" in q or "catégories" in q) and ("défaillance" in q or "defaillance" in q or "taux" in q or "produit" in q):
        return (
            "SELECT p.category, COUNT(qi.id) AS total_inspections, "
            "SUM(CASE WHEN qi.is_defective THEN 1 ELSE 0 END) AS defective_count, "
            "ROUND(CAST(100.0 * SUM(CASE WHEN qi.is_defective THEN 1 ELSE 0 END) / NULLIF(COUNT(qi.id), 0) AS NUMERIC), 2) AS failure_rate_pct "
            "FROM quality_inspections qi "
            "JOIN products p ON qi.product_id = p.id "
            "GROUP BY p.category "
            "ORDER BY failure_rate_pct DESC LIMIT 10"
        )

    if "alerte" in q or "alertes" in q:
        return (
            "SELECT alert_code, alert_type, severity, category, line_code, title, metric_value, threshold_value "
            "FROM smart_alerts ORDER BY detected_at DESC LIMIT 15"
        )

    if "combien" in q and ("prédit" in q or "predit" in q or "prédiction" in q or "prediction" in q):
        return (
            "SELECT COUNT(*) AS ml_predicted_defective_count "
            "FROM ml_predictions WHERE predicted_defective = TRUE LIMIT 1"
        )

    if "combien" in q and ("défaillant" in q or "defaillant" in q or "défaut" in q):
        return (
            "SELECT COUNT(*) AS defective_count "
            "FROM quality_inspections WHERE is_defective = TRUE LIMIT 1"
        )

    if "combien" in q and ("produit" in q or "inspection" in q or "analys" in q):
        return (
            "SELECT COUNT(DISTINCT product_id) AS distinct_products, COUNT(*) AS total_inspections "
            "FROM quality_inspections LIMIT 1"
        )

    if "taux" in q and ("prédiction" in q or "prediction" in q or "positif" in q or "positive" in q):
        return (
            "SELECT COUNT(*) AS total_predictions, "
            "SUM(CASE WHEN predicted_defective THEN 1 ELSE 0 END) AS predicted_positive_count, "
            "ROUND(CAST(100.0 * SUM(CASE WHEN predicted_defective THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS NUMERIC), 2) AS ml_positive_rate_pct "
            "FROM ml_predictions LIMIT 1"
        )

    if "taux" in q and ("défaillance" in q or "defaillance" in q or "échec" in q):
        return (
            "SELECT COUNT(*) AS total_inspections, "
            "SUM(CASE WHEN is_defective THEN 1 ELSE 0 END) AS defective_count, "
            "ROUND(CAST(100.0 * SUM(CASE WHEN is_defective THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS NUMERIC), 2) AS failure_rate_pct "
            "FROM quality_inspections LIMIT 1"
        )

    if "température" in q or "temperature" in q or "vibration" in q:
        return (
            "SELECT p.category, "
            "ROUND(CAST(AVG(qi.temperature_c) AS NUMERIC), 2) AS avg_temp_c, "
            "ROUND(CAST(AVG(qi.vibration_mms) AS NUMERIC), 2) AS avg_vibration_mms, "
            "ROUND(CAST(AVG(qi.solder_quality_score) AS NUMERIC), 2) AS avg_solder_score "
            "FROM quality_inspections qi JOIN products p ON qi.product_id = p.id "
            "GROUP BY p.category ORDER BY avg_temp_c DESC LIMIT 10"
        )

    # Requête analytique synthétique par défaut
    return (
        "SELECT p.category, COUNT(qi.id) AS total_inspections, "
        "SUM(CASE WHEN qi.is_defective THEN 1 ELSE 0 END) AS defective_count "
        "FROM quality_inspections qi JOIN products p ON qi.product_id = p.id "
        "GROUP BY p.category ORDER BY total_inspections DESC LIMIT 10"
    )


class TextToSQLService:
    """Secure Text-to-SQL service with SQLGlot AST validation and READ-ONLY DB execution."""

    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        settings = get_settings()
        self.settings = settings
        self.llm = llm_provider or get_llm_provider(settings)
        self.validator = SQLValidator(max_rows=settings.SQL_MAX_ROWS)

    def generate_candidate_sql(self, question: str) -> tuple[str, str]:
        if not isinstance(self.llm, LocalDemoLLMProvider):
            prompt = (
                "Tu es un expert PostgreSQL. Génère UNIQUEMENT une requête SELECT valide (sans markdown, sans commentaire) "
                "répondant à la question ci-dessous en utilisant exclusivement les tables et colonnes autorisées.\n"
                "RÈGLE : Jamais INSERT/UPDATE/DELETE/DROP/ALTER. Ajoute toujours LIMIT.\n"
                f"{AUTHORIZED_SCHEMA_DOC}"
            )
            raw = self.llm.generate_text(prompt, f"Question : {question}", temperature=0.0)
            if raw and "SELECT" in raw.upper() and "Question :" not in raw:
                return raw.strip(), self.llm.mode_name
        return _deterministic_nl_to_sql(question), "local_demo"

    def run_query(
        self,
        question: str,
        ro_db: Session,
        explicit_sql: str | None = None,
    ) -> dict[str, Any]:
        if explicit_sql is not None:
            candidate_sql = explicit_sql
            llm_mode = "explicit"
        else:
            candidate_sql, llm_mode = self.generate_candidate_sql(question)

        validated = self.validator.validate(candidate_sql, dialect="postgres")

        # Adaptation dialecte SQLite uniquement si le moteur RO local est SQLite
        exec_sql = validated.sql
        if self.settings.DATABASE_RO_URL.startswith("sqlite"):
            exec_sql = sqlglot.transpile(validated.sql, read="postgres", write="sqlite")[0]
            # SQLite ROUND(CAST(... AS NUMERIC), 2) fonctionne, mais CAST(... AS REAL) est plus propre
            exec_sql = re.sub(r"\bAS\s+NUMERIC\b", "AS REAL", exec_sql, flags=re.IGNORECASE)

        result = ro_db.execute(text(exec_sql))
        columns = list(result.keys())
        rows = [
            {col: (float(val) if hasattr(val, "quantize") else val) for col, val in zip(columns, r)}
            for r in result.fetchall()
        ]

        summary = self._format_rows_french(question, columns, rows)
        return {
            "question": question,
            "sql": validated.sql,
            "tables_used": validated.tables_used,
            "row_count": len(rows),
            "columns": columns,
            "rows": rows,
            "answer": summary,
            "llm_mode": llm_mode,
        }

    @staticmethod
    def _format_rows_french(question: str, columns: list[str], rows: list[dict[str, Any]]) -> str:
        if not rows:
            return "La requête sécurisée n'a retourné aucun résultat pour ces critères."
        if len(rows) == 1:
            parts = [f"{k} = {v}" for k, v in rows[0].items()]
            return "Résultat calculé en base Demo (lecture seule) : " + ", ".join(parts) + "."
        preview = []
        for row in rows[:5]:
            preview.append(" | ".join(f"{k}: {v}" for k, v in row.items()))
        more = f" ({len(rows)} lignes au total)" if len(rows) > 5 else ""
        return f"Résultats extraits en lecture seule{more} :\n- " + "\n- ".join(preview)
