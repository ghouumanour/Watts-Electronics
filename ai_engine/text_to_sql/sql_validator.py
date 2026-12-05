from __future__ import annotations

import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp


class SQLValidationError(ValueError):
    """Raised when a SQL query violates read-only AST or allowlist security policies."""


ALLOWED_SCHEMA: dict[str, set[str]] = {
    "production_lines": {"id", "line_code", "line_name", "facility_zone", "shift_capacity", "created_at"},
    "products": {
        "id",
        "sku",
        "product_name",
        "category",
        "unit_cost_eur",
        "target_cycle_time_sec",
        "line_id",
        "created_at",
    },
    "batches": {"id", "batch_code", "line_id", "shift", "operator_team", "units_produced", "produced_at"},
    "quality_inspections": {
        "id",
        "product_id",
        "batch_id",
        "inspected_at",
        "temperature_c",
        "vibration_mms",
        "voltage_v",
        "current_a",
        "humidity_pct",
        "cycle_time_sec",
        "solder_quality_score",
        "ambient_noise_db",
        "operating_hours",
        "maintenance_age_days",
        "status",
        "is_defective",
        "anomaly_type",
        "severity",
    },
    "ml_predictions": {
        "id",
        "inspection_id",
        "product_id",
        "model_version",
        "failure_probability",
        "predicted_defective",
        "threshold_used",
        "risk_level",
        "predicted_at",
    },
    "smart_alerts": {
        "id",
        "alert_code",
        "alert_type",
        "severity",
        "category",
        "line_code",
        "title",
        "description",
        "justification",
        "metric_value",
        "threshold_value",
        "is_acknowledged",
        "detected_at",
    },
}

FORBIDDEN_TABLES = {
    "users",
    "chat_sessions",
    "chat_messages",
    "rag_documents",
    "rag_chunks",
    "ai_evaluations",
    "pg_catalog",
    "information_schema",
    "sqlite_master",
    "sqlite_schema",
}

FORBIDDEN_FUNCTIONS = {
    "pg_sleep",
    "pg_read_file",
    "pg_read_binary_file",
    "pg_ls_dir",
    "lo_import",
    "lo_export",
    "dblink",
    "dblink_exec",
    "inet_server_addr",
    "current_setting",
    "set_config",
    "pg_terminate_backend",
    "pg_cancel_backend",
    "load_extension",
}

DANGEROUS_NODE_TYPES = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.Command,
    exp.Into,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.Set,
    exp.Grant,
    exp.Merge,
)

FORBIDDEN_KEYWORDS_RE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|COPY|EXECUTE|EXEC|ATTACH|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)


@dataclass
class ValidatedSQL:
    sql: str
    tables_used: list[str]
    limit_applied: int


class SQLValidator:
    """AST-based SQL security validator using SQLGlot."""

    def __init__(self, max_rows: int = 100) -> None:
        self.max_rows = max_rows

    def validate(self, raw_sql: str, dialect: str = "postgres") -> ValidatedSQL:
        if not raw_sql or not raw_sql.strip():
            raise SQLValidationError("Requête SQL vide refusée.")

        cleaned = raw_sql.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:sql)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE | re.DOTALL).strip()

        # Rejette explicitement les requêtes multiples avec point-virgule interne
        stripped_no_trailing = cleaned.rstrip("; \n\t")
        if ";" in stripped_no_trailing:
            raise SQLValidationError("Requêtes multiples interdites (point-virgule détecté).")

        if FORBIDDEN_KEYWORDS_RE.search(stripped_no_trailing):
            raise SQLValidationError("Mot-clé SQL non autorisé détecté (lecture seule uniquement).")

        try:
            expressions = sqlglot.parse(stripped_no_trailing, read=dialect)
        except sqlglot.errors.ParseError as exc:
            raise SQLValidationError(f"Erreur de syntaxe SQL : {exc}") from exc

        if len(expressions) != 1 or expressions[0] is None:
            raise SQLValidationError("Une seule instruction SELECT est autorisée.")

        tree = expressions[0]
        if not isinstance(tree, exp.Select):
            raise SQLValidationError(f"Seules les requêtes SELECT sont autorisées (reçu : {type(tree).__name__}).")

        tables_used: list[str] = []
        aliases: set[str] = set()
        cte_names = {
            (cte.alias_or_name or "").lower()
            for cte in tree.find_all(exp.CTE)
            if cte.alias_or_name
        }

        for node in tree.walk():
            if isinstance(node, DANGEROUS_NODE_TYPES):
                raise SQLValidationError(f"Noeud SQL interdit détecté : {type(node).__name__}")

            if isinstance(node, exp.Anonymous):
                fn_name = (node.name or "").lower()
                if fn_name in FORBIDDEN_FUNCTIONS or fn_name.startswith("pg_"):
                    raise SQLValidationError(f"Fonction système interdite : {fn_name}")

            if isinstance(node, exp.Func):
                fn_sql = node.sql_name().lower() if hasattr(node, "sql_name") else ""
                if fn_sql in FORBIDDEN_FUNCTIONS or fn_sql.startswith("pg_"):
                    raise SQLValidationError(f"Fonction système interdite : {fn_sql}")

            if isinstance(node, exp.Table):
                db_name = (node.db or "").lower()
                table_name = (node.name or "").lower()
                if db_name in FORBIDDEN_TABLES or table_name in FORBIDDEN_TABLES:
                    raise SQLValidationError(f"Accès interdit à la table '{table_name}'.")
                if table_name in cte_names and not db_name:
                    if node.alias:
                        aliases.add(node.alias.lower())
                    continue
                if table_name not in ALLOWED_SCHEMA:
                    raise SQLValidationError(f"Table '{table_name}' absente de la liste blanche autorisée.")
                if table_name not in tables_used:
                    tables_used.append(table_name)
                if node.alias:
                    aliases.add(node.alias.lower())

        if not tables_used:
            raise SQLValidationError("La requête doit cibler au moins une table autorisée.")

        # Vérification des colonnes référencées avec table/alias ou sans préfixe
        all_allowed_cols = set().union(*(ALLOWED_SCHEMA[t] for t in tables_used))
        select_aliases = {
            (alias.alias or "").lower()
            for alias in tree.find_all(exp.Alias)
            if alias.alias
        }

        for col in tree.find_all(exp.Column):
            col_name = (col.name or "").lower()
            tbl_ref = (col.table or "").lower()
            if tbl_ref:
                if tbl_ref in ALLOWED_SCHEMA:
                    if col_name != "*" and col_name not in ALLOWED_SCHEMA[tbl_ref]:
                        raise SQLValidationError(f"Colonne '{tbl_ref}.{col_name}' non autorisée.")
                elif tbl_ref not in aliases and tbl_ref not in cte_names:
                    raise SQLValidationError(f"Référence table/alias inconnue '{tbl_ref}'.")
            else:
                if col_name != "*" and col_name not in all_allowed_cols and col_name not in select_aliases and not cte_names:
                    raise SQLValidationError(f"Colonne '{col_name}' absente du schéma autorisé.")

        # Force ou plafonne LIMIT
        limit_node = tree.args.get("limit")
        applied_limit = self.max_rows
        if limit_node is not None and isinstance(limit_node.expression, exp.Literal):
            try:
                requested = int(limit_node.expression.this)
                applied_limit = max(1, min(requested, self.max_rows))
            except (TypeError, ValueError):
                applied_limit = self.max_rows
        tree.set("limit", exp.Limit(expression=exp.Literal.number(applied_limit)))

        final_sql = tree.sql(dialect=dialect)
        return ValidatedSQL(sql=final_sql, tables_used=tables_used, limit_applied=applied_limit)
