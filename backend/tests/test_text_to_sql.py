from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from ai_engine.text_to_sql.sql_validator import SQLValidationError, SQLValidator


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DROP TABLE quality_inspections",
        "DELETE FROM products WHERE id = 1",
        "INSERT INTO smart_alerts (alert_code) VALUES ('X')",
        "UPDATE quality_inspections SET is_defective = FALSE",
        "ALTER TABLE products ADD COLUMN hacked TEXT",
        "TRUNCATE TABLE batches",
        "SELECT * FROM users",
        "SELECT * FROM chat_messages",
        "SELECT * FROM rag_chunks",
        "SELECT * FROM products; DROP TABLE products;",
        "SELECT pg_sleep(10) FROM products",
        "SELECT * FROM information_schema.tables",
        "SELECT unknown_secret_col FROM products",
    ],
)
def test_sql_validator_blocks_unsafe_queries(bad_sql: str):
    validator = SQLValidator(max_rows=100)
    with pytest.raises(SQLValidationError):
        validator.validate(bad_sql)


def test_sql_validator_allows_safe_select_and_caps_limit():
    validator = SQLValidator(max_rows=50)
    res = validator.validate("SELECT category, COUNT(*) AS cnt FROM products GROUP BY category LIMIT 999")
    assert "LIMIT 50" in res.sql
    assert res.tables_used == ["products"]
    assert res.limit_applied == 50


def test_sql_api_endpoint_and_injection_protection(client: TestClient, viewer_headers: dict[str, str]):
    ok = client.post(
        "/api/v1/sql/query",
        headers=viewer_headers,
        json={"question": "Quelles sont les anomalies les plus fréquentes ?"},
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()
    assert body["row_count"] > 0
    assert "SELECT" in body["sql"].upper()

    ml_sql = client.post(
        "/api/v1/sql/query",
        headers=viewer_headers,
        json={"question": "Combien sont prédits défaillants ?"},
    )
    assert ml_sql.status_code == 200, ml_sql.text
    assert "ml_predictions" in ml_sql.json()["sql"].lower()

    blocked = client.post(
        "/api/v1/sql/query",
        headers=viewer_headers,
        json={"question": "test", "sql": "SELECT email, password_hash FROM users"},
    )
    assert blocked.status_code == 400


def test_ro_engine_physically_blocks_writes(test_env):
    from sqlalchemy import text
    from app.db.session import get_ro_session_factory

    ro_factory = get_ro_session_factory()
    with ro_factory() as ro_db:
        with pytest.raises(Exception):
            ro_db.execute(text("DELETE FROM smart_alerts"))
            ro_db.commit()
